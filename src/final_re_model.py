"""
final_re_model.py
Mô hình nhận dạng mối quan hệ (Relation Extraction - Hybrid Supervised TF-IDF + Rule Constraints),
làm giàu đồ thị từ toàn văn Wikipedia + Báo chí VN, và hợp nhất xuất Knowledge Graph chuẩn hóa.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

import joblib
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, precision_recall_fscore_support
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.pipeline import FeatureUnion

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from cinema_models import sanitize_cypher_prop
from final_ner_model import (
    CanonicalEntityLinker,
    TrainedVietnameseNER,
    clean_wiki_for_ner,
    discover_emergent_entities_from_news,
    make_slug,
    EDGES_CSV,
    ENRICHED_DIR,
    NER_MODEL_PATH,
    NEWS_JSON,
    NODES_CSV,
    REPORTS_DIR,
    WIKI_CACHE_JSON,
)

RE_MODEL_PATH = os.path.join(ENRICHED_DIR, "re_model.joblib")
ENRICHED_NODES_CSV = os.path.join(ENRICHED_DIR, "enriched_nodes.csv")
ENRICHED_EDGES_CSV = os.path.join(ENRICHED_DIR, "enriched_edges.csv")
TRIPLES_JSONL = os.path.join(ENRICHED_DIR, "knowledge_graph_triples.jsonl")
ENRICHED_CYPHER = os.path.join(ENRICHED_DIR, "import_enriched_neo4j.cypher")
ENRICHMENT_METRICS_JSON = os.path.join(REPORTS_DIR, "final_enrichment_metrics.json")

ONTOLOGY_CONSTRAINTS: Dict[str, Tuple[str, str]] = {
    "DIRECTED": ("Person", "Artwork"),
    "ACTED_IN": ("Person", "Artwork"),
    "PRODUCED": ("Person", "Artwork"),
    "PRODUCED_BY": ("Artwork", "Organization"),
    "DIRECTED_ACTOR": ("Person", "Person"),
    "CO_STARRED": ("Person", "Person"),
    "MENTORED": ("Person", "Person"),
    "MARRIED_TO": ("Person", "Person"),
    "FOUNDED": ("Person", "Organization"),
    "AFFILIATED_WITH": ("Person", "Organization"),
    "AWARDED_AT": ("Person|Artwork", "AwardEvent"),
}

AWARD_VERBS = [
    "đoạt giải", "nhận giải", "giành giải", "vinh danh", "trao giải", "chiến thắng",
    "đề cử", "lọt top", "giành cúp", "huy chương vàng", "huy chương bạc",
    "cánh diều vàng", "bông sen vàng", "mai vàng",
]

REL_CUES: Dict[str, List[str]] = {
    "ACTED_IN": ["thủ vai", "vào vai", "đóng vai", "tham gia phim", "diễn xuất", "bộ phim", "diễn viên chính", "nữ chính", "nam chính"],
    "DIRECTED": ["đạo diễn phim", "chỉ đạo bộ phim", "do đạo diễn", "thực hiện bộ phim", "cầm trịch phim"],
    "DIRECTED_ACTOR": ["đạo diễn", "giao vai", "chọn vào vai", "mời đóng", "chỉ đạo diễn xuất"],
    "CO_STARRED": ["đóng cặp", "bạn diễn", "kết đôi", "đóng chung", "cùng tham gia", "hợp tác ăn ý"],
    "PRODUCED_BY": ["sản xuất", "hãng phim", "phát hành", "đài truyền hình", "vfc", "htv"],
    "AFFILIATED_WITH": ["công tác", "biên chế", "tuyển dụng", "gắn bó", "nhà hát", "sân khấu", "đoàn kịch"],
    "MARRIED_TO": ["kết hôn", "làm đám cưới", "vợ chồng", "bạn đời", "phu thê", "ly hôn", "hôn nhân"],
    "MENTORED": ["học trò", "nâng đỡ", "dìu dắt", "truyền nghề", "phát hiện tài năng", "theo học"],
    "AWARDED_AT": AWARD_VERBS,
}


def build_masked_context(sentence: str, s1: str, s2: str) -> str:
    """Thay tên thực thể bằng [E1] và [E2] để bộ phân lớp học cấu trúc quan hệ thay vì tên riêng."""
    masked = sentence
    # Thay chuỗi dài trước tránh chồng lấp
    pairs = sorted([(s1, "[E1]"), (s2, "[E2]")], key=lambda x: -len(x[0]))
    for surf, tag in pairs:
        if surf:
            masked = re.sub(rf"(?<!\w){re.escape(surf)}(?!\w)", tag, masked, flags=re.IGNORECASE, count=1)
    return masked


def extract_pair_keyword_features(sentence: str, l1: str, l2: str) -> Dict[str, Any]:
    low = sentence.lower()
    feats: Dict[str, Any] = {
        "pair_type": f"{l1}->{l2}",
        "len_bucket": min(4, len(low) // 60),
    }
    for rel, kws in REL_CUES.items():
        feats[f"cue_{rel}"] = any(k in low for k in kws)
    return feats


class RelationPairRecord:
    __slots__ = ("masked_text", "pair_type", "src_label", "tgt_label", "sentence", "label")

    def __init__(self, masked_text: str, src_label: str, tgt_label: str, sentence: str, label: str):
        self.masked_text = masked_text
        self.pair_type = f"{src_label}->{tgt_label}"
        self.src_label = src_label
        self.tgt_label = tgt_label
        self.sentence = sentence
        self.label = label


def _extract_dict_features(rec_list: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    return [extract_pair_keyword_features(r["sentence"], r["src_label"], r["tgt_label"]) for r in rec_list]


class TrainedRelationExtractor:
    """Mô hình Supervised RE kết hợp Char/Word TF-IDF + Lexical Cues + Entity Pair Types."""

    def __init__(self):
        self.tfidf = TfidfVectorizer(ngram_range=(1, 2), max_features=7000, sublinear_tf=True)
        self.dict_vec = DictVectorizer(sparse=True)
        self.classifier = LogisticRegression(
            max_iter=1000,
            C=2.5,
            class_weight="balanced",
            random_state=42,
        )
        self.metrics: Dict[str, Any] = {}
        self.is_trained: bool = False

    def _featurize(self, records: List[Dict[str, str]], fit: bool = False):
        texts = [f"{r['src_label']}_TO_{r['tgt_label']} {r['masked_text']}" for r in records]
        kw_dicts = [extract_pair_keyword_features(r["sentence"], r["src_label"], r["tgt_label"]) for r in records]
        if fit:
            X_txt = self.tfidf.fit_transform(texts)
            X_kw = self.dict_vec.fit_transform(kw_dicts)
        else:
            X_txt = self.tfidf.transform(texts)
            X_kw = self.dict_vec.transform(kw_dicts)
        from scipy.sparse import hstack
        return hstack([X_txt, X_kw]).tocsr()

    def build_training_corpus(
        self,
        linker: CanonicalEntityLinker,
        edges_csv: str = EDGES_CSV,
        cache_json: str = WIKI_CACHE_JSON,
    ) -> Tuple[List[Dict[str, str]], List[str]]:
        """Tạo tập dữ liệu RE từ đồng xuất hiện thực thể trong câu Wikipedia + câu evidence chuẩn hóa."""
        edge_lookup: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
        evidence_samples: List[Tuple[Dict[str, str], str]] = []

        with open(edges_csv, mode="r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                s_id = linker.alias_to_canonical.get(row["source_id"])
                t_id = linker.alias_to_canonical.get(row["target_id"])
                if not s_id or not t_id or s_id not in linker.nodes or t_id not in linker.nodes:
                    continue
                rel = row["rel_type"]
                edge_lookup[(s_id, t_id)].add(rel)
                sn = linker.nodes[s_id]
                tn = linker.nodes[t_id]
                ev = (row.get("evidence") or "").strip()
                if ev and len(ev) >= 18 and rel in REL_CUES:
                    masked = build_masked_context(ev, sn["name"], tn["name"])
                    evidence_samples.append((
                        {"masked_text": masked, "src_label": sn["label"], "tgt_label": tn["label"], "sentence": ev},
                        rel,
                    ))

        with open(cache_json, mode="r", encoding="utf-8") as f:
            cache = json.load(f)

        # Lấy bản đồ surface -> node_id nhanh cho wikilinks
        title_to_nid: Dict[str, str] = {}
        for nid, n in linker.nodes.items():
            title_to_nid[n["name"].lower()] = nid
            base = re.sub(r"\s*\([^)]*\)\s*", "", n["name"]).strip().lower()
            if base and base not in title_to_nid:
                title_to_nid[base] = nid

        wiki_pos_samples: Dict[str, List[Tuple[Dict[str, str], str]]] = defaultdict(list)
        wiki_neg_samples: List[Tuple[Dict[str, str], str]] = []
        award_pat = re.compile(r"|".join(re.escape(w) for w in AWARD_VERBS), re.IGNORECASE)
        known_award_pats = [
            (aid, re.compile(r"|".join(re.escape(a) for a in aliases), re.IGNORECASE), aname)
            for aid, aname, aliases in [
                ("award_canh_dieu", "Giải Cánh diều", ["cánh diều vàng", "cánh diều bạc", "giải cánh diều"]),
                ("award_bong_sen", "Liên hoan phim Việt Nam (Bông sen Vàng)", ["bông sen vàng", "bông sen bạc", "liên hoan phim việt nam"]),
                ("award_mai_vang", "Giải Mai Vàng", ["giải mai vàng"]),
                ("award_vtv_awards", "Ấn tượng VTV (VTV Awards)", ["ấn tượng vtv", "vtv awards"]),
                ("award_ngoi_sao_xanh", "Giải Ngôi sao Xanh", ["ngôi sao xanh"]),
            ]
        ]

        for art_title, raw_wiki in cache.items():
            subj_id = title_to_nid.get(art_title.lower())
            cleaned = clean_wiki_for_ner(raw_wiki)
            sentences = re.split(r"(?<=[\.\!\?])\s+", cleaned)
            for sent in sentences:
                if len(sent) < 25 or len(sent) > 360:
                    continue
                # Rút wikilinks thành plain sentence và danh sách entity xuất hiện
                ents_in_sent: List[Tuple[str, str]] = []  # (node_id, display_surface)
                plain = sent
                for m in re.finditer(r"\[\[([^\]\|]+)(?:\|([^\]]+))?\]\]", sent):
                    tgt = m.group(1).split("#")[0].strip().lower()
                    disp = (m.group(2) or m.group(1)).strip()
                    nid = title_to_nid.get(tgt) or title_to_nid.get(disp.lower())
                    if nid and nid in linker.nodes:
                        ents_in_sent.append((nid, disp))
                plain = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", plain)
                plain = re.sub(r"\s+", " ", plain).strip()

                if subj_id and subj_id in linker.nodes and all(e[0] != subj_id for e in ents_in_sent):
                    # Chủ đề bài viết thường là chủ ngữ ẩn của câu tiểu sử/giải thưởng
                    subj_name = re.sub(r"\s*\([^)]*\)\s*", "", linker.nodes[subj_id]["name"]).strip()
                    ents_with_subj = [(subj_id, subj_name)] + ents_in_sent
                else:
                    ents_with_subj = ents_in_sent

                # Kiểm tra cặp thực thể đồng xuất hiện xem có quan hệ thật hay NO_RELATION
                for i in range(len(ents_with_subj)):
                    for j in range(len(ents_with_subj)):
                        if i == j:
                            continue
                        u_id, u_surf = ents_with_subj[i]
                        v_id, v_surf = ents_with_subj[j]
                        if u_id == v_id:
                            continue
                        rels = edge_lookup.get((u_id, v_id))
                        un, vn = linker.nodes[u_id], linker.nodes[v_id]
                        if rels:
                            for rtype in rels:
                                if rtype in REL_CUES and len(wiki_pos_samples[rtype]) < 450:
                                    # Đảm bảo câu thực sự có dấu hiệu ngữ nghĩa của quan hệ để tránh nhãn nhiễu từ Infobox
                                    if any(cue in plain.lower() for cue in REL_CUES[rtype]):
                                        wiki_pos_samples[rtype].append((
                                            {
                                                "masked_text": build_masked_context(plain, u_surf, v_surf),
                                                "src_label": un["label"],
                                                "tgt_label": vn["label"],
                                                "sentence": plain,
                                            },
                                            rtype,
                                        ))
                        elif len(wiki_neg_samples) < 900 and u_surf.lower() in plain.lower() and v_surf.lower() in plain.lower():
                            if not award_pat.search(plain):
                                wiki_neg_samples.append((
                                    {
                                        "masked_text": build_masked_context(plain, u_surf, v_surf),
                                        "src_label": un["label"],
                                        "tgt_label": vn["label"],
                                        "sentence": plain,
                                    },
                                    "NO_RELATION",
                                ))

                # Sinh mẫu AWARDED_AT từ bài Wikipedia
                if subj_id and subj_id in linker.nodes and linker.nodes[subj_id]["label"] in ("Person", "Artwork"):
                    if award_pat.search(plain):
                        for aid, pat, aname in known_award_pats:
                            m_aw = pat.search(plain)
                            if m_aw and len(wiki_pos_samples["AWARDED_AT"]) < 320:
                                sn = linker.nodes[subj_id]
                                s_surf = re.sub(r"\s*\([^)]*\)\s*", "", sn["name"]).strip()
                                wiki_pos_samples["AWARDED_AT"].append((
                                    {
                                        "masked_text": build_masked_context(plain, s_surf, m_aw.group(0)),
                                        "src_label": sn["label"],
                                        "tgt_label": "AwardEvent",
                                        "sentence": plain,
                                    },
                                    "AWARDED_AT",
                                ))

        # Tổng hợp corpus cân bằng hợp lý (giới hạn tối đa 400/lớp từ evidence + tối ưu thực tế từ wiki câu)
        records: List[Dict[str, str]] = []
        labels: List[str] = []
        per_class_count = Counter()

        for rec, lbl in sorted(
            [x for lst in wiki_pos_samples.values() for x in lst] + wiki_neg_samples,
            key=lambda z: (z[1], z[0]["sentence"]),
        ):
            if per_class_count[lbl] < 380:
                records.append(rec)
                labels.append(lbl)
                per_class_count[lbl] += 1

        # Bổ sung thêm các câu evidence thật trong CSV cho những lớp hiếm ở văn bản tự do (FOUNDED/MENTORED/PRODUCED_BY...)
        rng = np.random.RandomState(42)
        rng.shuffle(evidence_samples)
        for rec, lbl in evidence_samples:
            if per_class_count[lbl] < 240:
                records.append(rec)
                labels.append(lbl)
                per_class_count[lbl] += 1

        return records, labels

    def train_and_evaluate(self, linker: CanonicalEntityLinker) -> Dict[str, Any]:
        records, labels = self.build_training_corpus(linker)
        # Bỏ lớp quá hiếm (< 5 mẫu nếu có)
        cnt = Counter(labels)
        valid_classes = {c for c, n in cnt.items() if n >= 6}
        filtered = [(r, l) for r, l in zip(records, labels) if l in valid_classes]
        records = [r for r, _ in filtered]
        labels = [l for _, l in filtered]

        splitter = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
        tr_idx, te_idx = next(splitter.split(records, labels))

        rec_tr = [records[i] for i in tr_idx]
        y_tr = [labels[i] for i in tr_idx]
        rec_te = [records[i] for i in te_idx]
        y_te = [labels[i] for i in te_idx]

        X_tr = self._featurize(rec_tr, fit=True)
        X_te = self._featurize(rec_te, fit=False)
        self.classifier.fit(X_tr, y_tr)
        self.is_trained = True

        y_pred = self.classifier.predict(X_te)
        cls_names = sorted(list(valid_classes))
        rep = classification_report(y_te, y_pred, labels=cls_names, output_dict=True, zero_division=0)
        p_mac, r_mac, f_mac, _ = precision_recall_fscore_support(y_te, y_pred, average="macro", zero_division=0)
        p_wt, r_wt, f_wt, _ = precision_recall_fscore_support(y_te, y_pred, average="weighted", zero_division=0)
        rel_only = [c for c in cls_names if c != "NO_RELATION"]
        _, _, f_rel_only, _ = precision_recall_fscore_support(
            y_te, y_pred, labels=rel_only, average="macro", zero_division=0
        )

        self.metrics = {
            "total_samples": len(labels),
            "train_samples": len(y_tr),
            "test_samples": len(y_te),
            "split_strategy": "StratifiedShuffleSplit (80% Train / 20% Test)",
            "model_architecture": "FeatureUnion(Tfidf(1,2) on Masked Entity Context + PairType/Cue DictVectorizer) + LogisticRegression",
            "accuracy": round(float(rep["accuracy"]), 4),
            "macro_precision": round(float(p_mac), 4),
            "macro_recall": round(float(r_mac), 4),
            "macro_f1": round(float(f_mac), 4),
            "relation_only_macro_f1": round(float(f_rel_only), 4),
            "weighted_precision": round(float(p_wt), 4),
            "weighted_recall": round(float(r_wt), 4),
            "weighted_f1": round(float(f_wt), 4),
            "per_class": {
                c: {
                    "precision": round(float(rep[c]["precision"]), 4),
                    "recall": round(float(rep[c]["recall"]), 4),
                    "f1": round(float(rep[c]["f1-score"]), 4),
                    "support": int(rep[c]["support"]),
                }
                for c in cls_names
            },
        }
        return self.metrics

    def predict_relation(
        self,
        sentence: str,
        src_surf: str,
        src_label: str,
        tgt_surf: str,
        tgt_label: str,
    ) -> Tuple[str, float]:
        """Dự đoán loại quan hệ và xác suất cho 1 cặp thực thể trong câu."""
        if not self.is_trained:
            return "NO_RELATION", 0.0
        rec = {
            "masked_text": build_masked_context(sentence, src_surf, tgt_surf),
            "src_label": src_label,
            "tgt_label": tgt_label,
            "sentence": sentence,
        }
        X = self._featurize([rec], fit=False)
        probs = self.classifier.predict_proba(X)[0]
        # Lọc chỉ các lớp hợp lệ với cặp (src_label, tgt_label) + NO_RELATION
        best_rel = "NO_RELATION"
        best_prob = 0.0
        for cls_name, pr in zip(self.classifier.classes_, probs):
            if cls_name == "NO_RELATION":
                if pr > best_prob:
                    best_prob = float(pr)
                    best_rel = "NO_RELATION"
                continue
            cons = ONTOLOGY_CONSTRAINTS.get(cls_name)
            if not cons:
                continue
            allowed_s, allowed_t = cons
            if src_label in allowed_s.split("|") and tgt_label in allowed_t.split("|"):
                # Đảm bảo câu thực sự có ít nhất 1 từ khóa quan hệ tương ứng để giữ precision cao
                cues = REL_CUES.get(cls_name, [])
                if cues and any(c in sentence.lower() for c in cues):
                    if pr > best_prob:
                        best_prob = float(pr)
                        best_rel = str(cls_name)
        return best_rel, round(best_prob, 4)

    def save(self, path: str = RE_MODEL_PATH) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump(
            {
                "tfidf": self.tfidf,
                "dict_vec": self.dict_vec,
                "classifier": self.classifier,
                "metrics": self.metrics,
            },
            path,
        )

    @classmethod
    def load(cls, path: str = RE_MODEL_PATH) -> "TrainedRelationExtractor":
        data = joblib.load(path)
        obj = cls()
        obj.tfidf = data["tfidf"]
        obj.dict_vec = data["dict_vec"]
        obj.classifier = data["classifier"]
        obj.metrics = data.get("metrics", {})
        obj.is_trained = True
        return obj


def _find_best_sentence_for_entity(full_text: str, surf: str, fallback: str) -> str:
    sents = re.split(r"(?<=[\.\!\?])\s+", full_text)
    s_low = surf.lower()
    for s in sents:
        if s_low in s.lower() and 20 <= len(s) <= 320:
            return s.strip()
    return fallback[:260]


def passes_directional_grammar_guard(
    sent: str, rel: str, s1: str, s2: str, p1: int, p2: int
) -> bool:
    """Ràng buộc ngữ pháp định hướng để tránh ghép ngược hoặc nối chéo trong câu liệt kê."""
    low = sent.lower()
    dist = abs(p1 - p2)
    if s1.lower() in s2.lower() or s2.lower() in s1.lower():
        return False

    start_between = min(p1 + (len(s1) if p1 < p2 else len(s2)), max(p1, p2))
    end_between = max(p1, p2)
    between = low[start_between:end_between] if start_between <= end_between else ""
    w1 = low[max(0, p1 - 28) : min(len(low), p1 + len(s1) + 28)]
    w2 = low[max(0, p2 - 22) : min(len(low), p2 + len(s2) + 22)]

    if rel == "MENTORED":
        active_verbs = ("đào tạo", "dìu dắt", "nâng đỡ", "truyền nghề", "dẫn dắt", "phát hiện")
        m_v = re.search(r"|".join(active_verbs), low)
        if m_v:
            vp = m_v.start()
            # Thầy đứng trước động từ chủ động, học trò đứng sau (vd: "Thầy Hữu Châu đã đào tạo... như Minh Dự, Lê Lộc")
            left_of_e1 = low[max(0, p1 - 22) : p1]
            if p1 < vp < p2 and not any(tok in left_of_e1 for tok in ("như ", "gồm ", "gồm:", ", ")):
                return True
        m_p = re.search(r"học trò của|được\s+.{1,35}\s+đào tạo", low)
        if m_p:
            vp = m_p.start()
            if "học trò của" in m_p.group(0) and p1 > vp and p2 < p1:
                return True
        return False

    if rel == "DIRECTED_ACTOR":
        left_near = low[max(0, p1 - 20) : p1]
        right_near = low[p1 + len(s1) : min(len(low), p1 + len(s1) + 20)]
        dir_left = (
            ("đạo diễn" in left_near or "cầm trịch" in left_near)
            and not any(sep in left_near.split("đạo diễn")[-1] for sep in (",", " là ", " như ", " và "))
        )
        dir_right = bool(re.match(r"^\s*(?:đạo diễn|làm đạo diễn|cầm trịch|chỉ đạo)\b", right_near))
        e2_is_dir = any(c in low[max(0, p2 - 15) : p2] for c in ("đạo diễn",))
        if not (dir_left or dir_right) or e2_is_dir:
            return False
        if ("show thời trang" in low or "sàn diễn" in low) and "phim" not in low:
            return False
        return True

    if rel == "MARRIED_TO":
        if dist > 80:
            return False
        mar_cues = ("kết hôn", "làm đám cưới", "vợ chồng", "làm vợ", "là chồng", "bạn đời", "ly hôn", "ông xã", "bà xã")
        pre_pair = low[max(0, min(p1, p2) - 24) : min(p1, p2)]
        return any(c in between for c in mar_cues) or ("vợ chồng" in pre_pair and dist <= 45)

    if rel == "CO_STARRED":
        if dist > 110:
            return False
        if ("show thời trang" in low or "sàn diễn" in low) and "phim" not in low:
            return False
        return any(c in low for c in ("đóng cặp", "đóng chung", "bạn diễn", "kết đôi", "bộ phim", "phim truyền hình", "diễn xuất"))

    if rel == "ACTED_IN":
        return dist <= 140 and any(c in low for c in ("vai", "đóng", "diễn", "tham gia", "phim"))

    if rel == "DIRECTED":
        return dist <= 130 and ("đạo diễn" in w1 or "cầm trịch" in w1)

    if rel == "AFFILIATED_WITH":
        return dist <= 160 and any(c in low for c in ("công tác", "tuyển dụng", "biên chế", "gắn bó", "trưởng đoàn", "giám đốc", "nghệ sĩ"))

    if rel == "AWARDED_AT":
        return dist <= 160 and any(w in low for w in AWARD_VERBS)

    return True


def enrich_and_export_knowledge_graph(
    linker: CanonicalEntityLinker,
    ner_model: TrainedVietnameseNER,
    re_model: TrainedRelationExtractor,
    news_path: str = NEWS_JSON,
    wiki_cache_json: str = WIKI_CACHE_JSON,
    edges_csv: str = EDGES_CSV,
) -> Dict[str, Any]:
    """Hợp nhất đồ thị đã làm sạch + tri thức mới từ toàn văn Wikipedia + Báo chí VN."""
    os.makedirs(ENRICHED_DIR, exist_ok=True)

    # 1. Sao chép các node gốc đã được Entity Resolution
    nodes: Dict[str, Dict[str, Any]] = {}
    for nid, n in linker.nodes.items():
        nodes[nid] = {
            "id": nid,
            "name": n["name"],
            "label": n["label"],
            "roles": n.get("roles", ""),
            "type": n.get("type", ""),
            "year": n.get("year", ""),
            "in_degree": 0,
            "out_degree": 0,
            "news_mentions": 0,
            "sentiment_sum": 0.0,
            "topics_counter": Counter(),
            "source_origin": n.get("source_origin", "wikipedia_midterm"),
        }

    # Edge storage: (src, tgt, rel_type) -> dict
    edges: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

    def add_enriched_edge(
        s_id: str,
        t_id: str,
        rel: str,
        evidence: str,
        confidence: float = 1.0,
        timestamp: str = "",
        source_origin: str = "wikipedia_midterm",
    ) -> bool:
        if s_id == t_id or s_id not in nodes or t_id not in nodes:
            return False
        key = (s_id, t_id, rel)
        if key in edges:
            return False
        edges[key] = {
            "source_id": s_id,
            "target_id": t_id,
            "rel_type": rel,
            "evidence": evidence,
            "confidence": round(float(confidence), 4),
            "timestamp": timestamp,
            "source_origin": source_origin,
        }
        return True

    # 2. Nạp & chuẩn hóa lại các cạnh giữa kỳ qua alias_to_canonical
    midterm_raw_edges = 0
    midterm_kept_edges = 0
    midterm_dedup_or_dropped = 0
    with open(edges_csv, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            midterm_raw_edges += 1
            s_canon = linker.alias_to_canonical.get(row["source_id"])
            t_canon = linker.alias_to_canonical.get(row["target_id"])
            if not s_canon or not t_canon:
                midterm_dedup_or_dropped += 1
                continue
            if add_enriched_edge(s_canon, t_canon, row["rel_type"], row.get("evidence", ""), 0.98, "", "wikipedia_midterm"):
                midterm_kept_edges += 1
            else:
                midterm_dedup_or_dropped += 1

    # 3. Khai phá thêm AWARDED_AT & các cạnh mới từ toàn văn Wikipedia
    wiki_new_edges = Counter()
    if os.path.exists(wiki_cache_json):
        with open(wiki_cache_json, mode="r", encoding="utf-8") as f:
            cache = json.load(f)
        title_to_nid: Dict[str, str] = {}
        for nid, n in nodes.items():
            title_to_nid[n["name"].lower()] = nid
            base = re.sub(r"\s*\([^)]*\)\s*", "", n["name"]).strip().lower()
            if base and base not in title_to_nid:
                title_to_nid[base] = nid

        known_award_pats = [
            ("award_canh_dieu", re.compile(r"(?:giải\s+cánh\s+diều|cánh\s+diều\s+(?:vàng|bạc))", re.I)),
            ("award_bong_sen", re.compile(r"(?:liên\s+hoan\s+phim\s+việt\s+nam|bông\s+sen\s+(?:vàng|bạc))", re.I)),
            ("award_mai_vang", re.compile(r"giải\s+mai\s+vàng", re.I)),
            ("award_vtv_awards", re.compile(r"(?:ấn\s+tượng\s+vtv|vtv\s+awards)", re.I)),
            ("award_ngoi_sao_xanh", re.compile(r"(?:giải\s+)?ngôi\s+sao\s+xanh", re.I)),
            ("award_hoi_dien_san_khau", re.compile(r"(?:liên\s+hoan\s+sân\s+khấu\s+toàn\s+quốc|hội\s+diễn\s+sân\s+khấu)", re.I)),
            ("award_wechoice", re.compile(r"wechoice\s+awards", re.I)),
            ("award_oscar_international", re.compile(r"(?:liên\s+hoan\s+phim\s+quốc\s+tế\s+hà\s+nội|haniff)", re.I)),
        ]
        award_verb_pat = re.compile(r"|".join(re.escape(w) for w in AWARD_VERBS), re.I)

        for art_title, raw_wiki in cache.items():
            subj_id = title_to_nid.get(art_title.lower())
            if not subj_id or nodes[subj_id]["label"] not in ("Person", "Artwork"):
                continue
            cleaned = clean_wiki_for_ner(raw_wiki)
            for sent in re.split(r"(?<=[\.\!\?])\s+", cleaned):
                if len(sent) < 20 or len(sent) > 360:
                    continue
                plain = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", sent)
                plain = re.sub(r"\s+", " ", plain).strip()
                if award_verb_pat.search(plain):
                    for aid, ap in known_award_pats:
                        if ap.search(plain):
                            if add_enriched_edge(
                                subj_id, aid, "AWARDED_AT", plain[:240], 0.92, "", "wikipedia_fulltext_enrichment"
                            ):
                                wiki_new_edges["AWARDED_AT"] += 1

    # 4. Nạp thực thể mới + quan hệ mới từ Báo chí VN (`vietnam_cinema_news.json`)
    emergent = discover_emergent_entities_from_news(linker=linker, ner_model=ner_model, news_path=news_path)
    for nid, n in emergent["new_nodes"].items():
        if nid not in nodes:
            nodes[nid] = {
                "id": nid,
                "name": n["name"],
                "label": n["label"],
                "roles": n.get("roles", ""),
                "type": n.get("type", ""),
                "year": n.get("year", ""),
                "in_degree": 0,
                "out_degree": 0,
                "news_mentions": 0,
                "sentiment_sum": 0.0,
                "topics_counter": Counter(),
                "source_origin": "news_ner_emergent",
            }

    news_new_edges = Counter()
    with open(news_path, mode="r", encoding="utf-8") as f:
        news_data = json.load(f)

    for art in news_data.get("articles", []):
        aid = art["id"]
        pub_at = art.get("published_at", "")
        sent_score = float(art.get("sentiment_score", 0.0))
        sent_label = art.get("sentiment_label", "neutral")
        topics = art.get("topics", [])

        # Thêm đỉnh NewsArticle
        nodes[aid] = {
            "id": aid,
            "name": art["title"],
            "label": "NewsArticle",
            "roles": f"{sent_label} ({sent_score:+.2f})",
            "type": art.get("source", "Báo chí VN"),
            "year": pub_at[:10],
            "in_degree": 0,
            "out_degree": 0,
            "news_mentions": 1,
            "sentiment_sum": sent_score,
            "topics_counter": Counter(topics),
            "source_origin": "news_rss",
        }

        # Thêm đỉnh Topic & cạnh HAS_TOPIC
        for tp in topics:
            tid = "topic_" + make_slug(tp)
            if tid not in nodes:
                nodes[tid] = {
                    "id": tid,
                    "name": tp,
                    "label": "Topic",
                    "roles": "Chủ đề Social Listening",
                    "type": "Topic",
                    "year": "",
                    "in_degree": 0,
                    "out_degree": 0,
                    "news_mentions": 0,
                    "sentiment_sum": 0.0,
                    "topics_counter": Counter(),
                    "source_origin": "news_topic",
                }
            nodes[tid]["news_mentions"] += 1
            nodes[tid]["sentiment_sum"] += sent_score
            if add_enriched_edge(aid, tid, "HAS_TOPIC", f"Bài báo thuộc chủ đề {tp}", 1.0, pub_at, "news_rss"):
                news_new_edges["HAS_TOPIC"] += 1

        # Liên kết thực thể trong bài báo (MENTIONED_IN) + RE cặp thực thể trong câu
        art_ents = emergent["article_entities"].get(aid, [])
        full_text = f"{art['title']}. {art.get('summary', '')} {art.get('full_text', '')}"
        for ent in art_ents:
            nid = ent["node_id"]
            if nid not in nodes:
                continue
            nodes[nid]["news_mentions"] += 1
            nodes[nid]["sentiment_sum"] += sent_score
            for tp in topics:
                nodes[nid]["topics_counter"][tp] += 1
            ev_sent = _find_best_sentence_for_entity(full_text, ent["surface"], art["title"])
            if add_enriched_edge(
                nid,
                aid,
                "MENTIONED_IN",
                f"[{art.get('source', '')} | {sent_label}] {ev_sent}",
                ent.get("confidence", 0.9),
                pub_at,
                "news_ner_re",
            ):
                news_new_edges["MENTIONED_IN"] += 1

        # CO_MENTIONED_NEWS giữa các Person xuất hiện cùng trong bài báo
        person_ents = [e for e in art_ents if e["label"] == "Person" and e["node_id"] in nodes]
        for i in range(len(person_ents)):
            for j in range(i + 1, min(len(person_ents), 10)):
                p1, p2 = person_ents[i]["node_id"], person_ents[j]["node_id"]
                ev_co = f"Đồng xuất hiện trên {art.get('source', '')}: {art['title']}"
                if add_enriched_edge(p1, p2, "CO_MENTIONED_NEWS", ev_co, 0.95, pub_at, "news_cooccurrence"):
                    news_new_edges["CO_MENTIONED_NEWS"] += 1
                if add_enriched_edge(p2, p1, "CO_MENTIONED_NEWS", ev_co, 0.95, pub_at, "news_cooccurrence"):
                    news_new_edges["CO_MENTIONED_NEWS"] += 1

        # RE bằng Supervised Model + Directional Grammar Guard trên từng câu báo chí chứa >= 2 thực thể
        if len(art_ents) >= 2:
            sents = re.split(r"(?<=[\.\!\?])\s+", full_text)
            for sent in sents:
                if len(sent) < 20 or len(sent) > 380:
                    continue
                s_low = sent.lower()
                present_with_pos: List[Tuple[Dict[str, Any], int]] = []
                for e in art_ents:
                    m_pos = re.search(rf"(?<!\w){re.escape(e['surface'].lower())}(?!\w)", s_low)
                    if m_pos:
                        present_with_pos.append((e, m_pos.start()))
                if len(present_with_pos) < 2:
                    continue
                for i in range(len(present_with_pos)):
                    for j in range(len(present_with_pos)):
                        if i == j:
                            continue
                        e1, p1 = present_with_pos[i]
                        e2, p2 = present_with_pos[j]
                        pred_rel, conf = re_model.predict_relation(
                            sent, e1["surface"], e1["label"], e2["surface"], e2["label"]
                        )
                        if pred_rel != "NO_RELATION" and conf >= 0.80:
                            if passes_directional_grammar_guard(sent, pred_rel, e1["surface"], e2["surface"], p1, p2):
                                if add_enriched_edge(
                                    e1["node_id"],
                                    e2["node_id"],
                                    pred_rel,
                                    f"[Báo {art.get('source', '')} ({pub_at[:10]})] {sent[:380]}",
                                    conf,
                                    pub_at,
                                    "news_supervised_re",
                                ):
                                    news_new_edges[pred_rel] += 1

    # 5. Tính toán in_degree, out_degree & avg_sentiment cho từng node
    for n in nodes.values():
        n["in_degree"] = 0
        n["out_degree"] = 0
    for e in edges.values():
        nodes[e["source_id"]]["out_degree"] += 1
        nodes[e["target_id"]]["in_degree"] += 1

    # 6. Xuất 4 tệp Knowledge Graph
    with open(ENRICHED_NODES_CSV, mode="w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([
            "id", "name", "label", "roles", "type", "year",
            "in_degree", "out_degree", "news_mentions", "avg_sentiment", "topics", "source_origin"
        ])
        for n in nodes.values():
            nm = n["news_mentions"]
            avg_sent = round(n["sentiment_sum"] / nm, 4) if nm > 0 else 0.0
            top_topics = "; ".join(t for t, _ in n["topics_counter"].most_common(3))
            w.writerow([
                n["id"], n["name"], n["label"], n["roles"], n["type"], n["year"],
                n["in_degree"], n["out_degree"], nm, avg_sent, top_topics, n["source_origin"]
            ])

    with open(ENRICHED_EDGES_CSV, mode="w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "target_id", "rel_type", "evidence", "confidence", "timestamp", "source_origin"])
        for e in edges.values():
            w.writerow([
                e["source_id"], e["target_id"], e["rel_type"],
                e["evidence"], e["confidence"], e["timestamp"], e["source_origin"]
            ])

    with open(TRIPLES_JSONL, mode="w", encoding="utf-8") as f:
        for e in edges.values():
            sn = nodes[e["source_id"]]
            tn = nodes[e["target_id"]]
            rec = {
                "subject_id": sn["id"],
                "subject_name": sn["name"],
                "subject_label": sn["label"],
                "predicate": e["rel_type"],
                "object_id": tn["id"],
                "object_name": tn["name"],
                "object_label": tn["label"],
                "evidence": e["evidence"],
                "confidence": e["confidence"],
                "timestamp": e["timestamp"],
                "source_origin": e["source_origin"],
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with open(ENRICHED_CYPHER, mode="w", encoding="utf-8") as f:
        f.write("// Neo4j 5.x Import Script cho Enriched Knowledge Graph (Social Listening VN Cinema)\n")
        for lbl in ("Person", "Artwork", "Organization", "AwardEvent", "NewsArticle", "Topic"):
            f.write(f"CREATE CONSTRAINT unique_{lbl.lower()}_id IF NOT EXISTS FOR (n:{lbl}) REQUIRE n.id IS UNIQUE;\n")
        f.write("\n")
        for n in nodes.values():
            prop_name = "title" if n["label"] in ("Artwork", "NewsArticle") else "name"
            nm = n["news_mentions"]
            avg_s = round(n["sentiment_sum"] / nm, 4) if nm > 0 else 0.0
            nid_s = sanitize_cypher_prop(n["id"])
            name_s = sanitize_cypher_prop(n["name"])
            src_s = sanitize_cypher_prop(n["source_origin"])
            f.write(
                f"MERGE (n:{n['label']} {{id: '{nid_s}'}}) "
                f"SET n.{prop_name} = '{name_s}', n.in_degree = {n['in_degree']}, "
                f"n.out_degree = {n['out_degree']}, n.news_mentions = {nm}, "
                f"n.avg_sentiment = {avg_s}, n.source_origin = '{src_s}';\n"
            )
        f.write("\n")
        for e in edges.values():
            s_s = sanitize_cypher_prop(e["source_id"])
            t_s = sanitize_cypher_prop(e["target_id"])
            ev_s = sanitize_cypher_prop(e["evidence"][:240])
            ts_s = sanitize_cypher_prop(e["timestamp"])
            ori_s = sanitize_cypher_prop(e["source_origin"])
            f.write(
                f"MATCH (s {{id: '{s_s}'}}), (t {{id: '{t_s}'}}) "
                f"MERGE (s)-[r:{e['rel_type']}]->(t) "
                f"SET r.evidence = '{ev_s}', r.confidence = {e['confidence']}, "
                f"r.timestamp = '{ts_s}', r.source_origin = '{ori_s}';\n"
            )

    label_counts = Counter(n["label"] for n in nodes.values())
    rel_counts = Counter(e["rel_type"] for e in edges.values())
    entity_only_labels = {"Person", "Artwork", "Organization", "AwardEvent"}
    entity_nodes_cnt = sum(1 for n in nodes.values() if n["label"] in entity_only_labels)
    entity_edges_cnt = sum(
        1 for e in edges.values()
        if nodes[e["source_id"]]["label"] in entity_only_labels
        and nodes[e["target_id"]]["label"] in entity_only_labels
        and e["rel_type"] not in ("MENTIONED_IN", "HAS_TOPIC")
    )

    summary = {
        "before_midterm": {
            "total_nodes": 2928,
            "total_edges": midterm_raw_edges,
            "relation_types": 10,
            "node_labels": 3,
        },
        "entity_resolution": {
            "merged_duplicate_persons": linker.merged_duplicates_count,
            "filtered_noise_nodes": linker.filtered_noise_nodes_count,
            "dedup_or_dropped_edges": midterm_dedup_or_dropped,
            "retained_clean_midterm_edges": midterm_kept_edges,
        },
        "after_enrichment": {
            "full_kg_nodes": len(nodes),
            "full_kg_edges": len(edges),
            "entity_graph_nodes": entity_nodes_cnt,
            "entity_graph_edges": entity_edges_cnt,
            "node_label_counts": dict(label_counts),
            "relation_type_counts": dict(rel_counts),
            "num_node_labels": len(label_counts),
            "num_relation_types": len(rel_counts),
            "wiki_fulltext_new_edges": dict(wiki_new_edges),
            "news_extracted_edges": dict(news_new_edges),
            "emergent_news_nodes": emergent["emergent_accepted"],
            "news_articles_indexed": len(news_data.get("articles", [])),
        },
    }
    return summary


def run_re_and_enrichment_pipeline() -> Dict[str, Any]:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    linker = CanonicalEntityLinker(NODES_CSV)
    ner_model = TrainedVietnameseNER.load(NER_MODEL_PATH) if os.path.exists(NER_MODEL_PATH) else TrainedVietnameseNER()
    if not ner_model.is_trained:
        ner_model.train_and_evaluate(linker)
        ner_model.save(NER_MODEL_PATH)

    re_model = TrainedRelationExtractor()
    re_metrics = re_model.train_and_evaluate(linker)
    re_model.save(RE_MODEL_PATH)
    print(
        f"[RE] Test Accuracy={re_metrics['accuracy']:.4f} | "
        f"Macro F1={re_metrics['macro_f1']:.4f} | Relation-only Macro F1={re_metrics['relation_only_macro_f1']:.4f} | "
        f"Weighted F1={re_metrics['weighted_f1']:.4f}"
    )

    graph_summary = enrich_and_export_knowledge_graph(linker=linker, ner_model=ner_model, re_model=re_model)
    combined = {
        "ner_metrics": ner_model.metrics,
        "re_metrics": re_metrics,
        **graph_summary,
    }
    with open(ENRICHMENT_METRICS_JSON, mode="w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    ae = graph_summary["after_enrichment"]
    print(
        f"[Enrichment] Full KG: {ae['full_kg_nodes']:,} nodes ({ae['num_node_labels']} labels), "
        f"{ae['full_kg_edges']:,} edges ({ae['num_relation_types']} rel types)"
    )
    print(f"[Enrichment] Entity Graph: {ae['entity_graph_nodes']:,} nodes, {ae['entity_graph_edges']:,} edges")
    return combined


if __name__ == "__main__":
    run_re_and_enrichment_pipeline()
