"""
final_ner_model.py
Mô hình nhận dạng thực thể (NER) kết hợp Entity Resolution và Phân lớp Giám sát (Hybrid NER)
cho 4 lớp thực thể: Person, Artwork, Organization, AwardEvent trên ngữ liệu Wikipedia + Báo chí VN.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

import joblib
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, precision_recall_fscore_support
from sklearn.model_selection import GroupShuffleSplit

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "data")
ENRICHED_DIR = os.path.join(DATA_DIR, "enriched")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
NODES_CSV = os.path.join(DATA_DIR, "vietnam_cinema_nodes.csv")
EDGES_CSV = os.path.join(DATA_DIR, "vietnam_cinema_edges.csv")
WIKI_CACHE_JSON = os.path.join(ROOT_DIR, "vietnam_cinema_articles_cache.json")
NEWS_JSON = os.path.join(ENRICHED_DIR, "vietnam_cinema_news.json")
NER_MODEL_PATH = os.path.join(ENRICHED_DIR, "ner_model.joblib")
NER_METRICS_JSON = os.path.join(ENRICHED_DIR, "ner_metrics.json")

PERSON_CUES = {
    "diễn viên", "đạo diễn", "nghệ sĩ", "nsnd", "nsưt", "nhà sản xuất",
    "biên kịch", "tài tử", "nữ diễn viên", "nam diễn viên", "cố nghệ sĩ",
    "nghệ sỹ", "danh hài", "mc", "bà", "ông", "anh", "chị", "vợ chồng",
}
ARTWORK_CUES = {
    "phim", "bộ phim", "phim điện ảnh", "phim truyền hình", "vở kịch",
    "vở chèo", "vở cải lương", "tác phẩm", "dự án phim", "tập cuối",
    "sitcom", "web drama", "series", "chiếu rạp",
}
ORG_CUES = {
    "hãng phim", "nhà hát", "sân khấu", "đoàn kịch", "công ty", "đài truyền hình",
    "trung tâm phim", "trường đại học", "studio", "kênh", "nhà sản xuất",
}
AWARD_CUES = {
    "giải", "giải thưởng", "liên hoan phim", "cánh diều", "bông sen",
    "mai vàng", "ấn tượng vtv", "vtv awards", "ngôi sao xanh", "wechoice",
    "cúp", "huy chương",
}

LOCATION_PROPER_STOP = {
    "việt nam", "hà nội", "tp hcm", "tp.hcm", "thành phố hồ chí minh", "sài gòn",
    "đà nẵng", "hải phòng", "huế", "thừa thiên huế", "cần thơ", "miền bắc", "miền nam", "miền trung",
    "an giang", "bà rịa", "vũng tàu", "bắc giang", "bắc kạn", "bạc liêu", "bắc ninh",
    "bến tre", "bình định", "bình dương", "bình phước", "bình thuận", "cà mau",
    "cao bằng", "đắk lắk", "đắk nông", "điện biên", "đồng nai", "đồng tháp",
    "gia lai", "hà giang", "hà nam", "hà tĩnh", "hải dương", "hậu giang",
    "hòa bình", "hưng yên", "khánh hòa", "nha trang", "kiên giang", "phú quốc",
    "kon tum", "lai châu", "lâm đồng", "đà lạt", "lạng sơn", "lào cai", "sa pa",
    "long an", "nam định", "nghệ an", "ninh bình", "ninh thuận", "phú thọ", "phú yên",
    "quảng bình", "quảng nam", "hội an", "quảng ngãi", "quảng ninh", "hạ long",
    "quảng trị", "sóc trăng", "sơn la", "tây ninh", "thái bình", "thái nguyên",
    "thanh hóa", "tiền giang", "trà vinh", "tuyên quang", "vĩnh long", "vĩnh phúc", "yên bái",
    "hồ gươm", "hoàn kiếm", "ba đình", "cầu giấy", "tây hồ", "thủ đức", "bến thành",
    "hoành điếm", "thượng hải", "bắc kinh", "hồng kông", "đài bắc", "seoul", "busan",
    "tokyo", "bangkok", "singapore", "hollywood", "los angeles", "new york", "london", "paris", "cannes",
    "james bond", "long đầu bò", "hương giang",
}

NEGATIVE_STOP_SPANS = LOCATION_PROPER_STOP | {
    "trung quốc", "hàn quốc", "nhật bản", "mỹ", "hoa kỳ", "pháp", "anh", "thái lan",
    "thứ hai", "thứ ba", "thứ tư", "thứ năm", "thứ sáu", "thứ bảy", "chủ nhật",
    "tháng một", "tháng hai", "tháng ba", "tháng tư", "tháng năm", "tháng sáu",
    "tháng bảy", "tháng tám", "tháng chín", "tháng mười", "hiện tại", "sau này",
    "ngoài ra", "tuy nhiên", "theo đó", "trong đó", "đồng thời", "cụ thể",
    "bên cạnh đó", "trước đó", "mới đây", "vừa qua", "hôm nay", "gần đây",
    "người dân", "khán giả", "công chúng", "người hâm mộ", "truyền thông",
    "mạng xã hội", "tối qua", "sáng nay", "chiều nay", "tiền phong", "vnexpress",
    "tuổi trẻ", "thanh niên", "dân trí", "vietnamnet", "vtv news", "người lao động",
    "điện ảnh việt nam", "nghệ sĩ nhân dân", "nghệ sĩ ưu tú",
}

KNOWN_AWARDS_CANONICAL = [
    ("award_canh_dieu", "Giải Cánh diều", ["giải cánh diều", "cánh diều vàng", "cánh diều bạc"]),
    ("award_bong_sen", "Liên hoan phim Việt Nam (Bông sen Vàng)", ["liên hoan phim việt nam", "bông sen vàng", "bông sen bạc"]),
    ("award_mai_vang", "Giải Mai Vàng", ["giải mai vàng", "mai vàng"]),
    ("award_vtv_awards", "Ấn tượng VTV (VTV Awards)", ["ấn tượng vtv", "vtv awards"]),
    ("award_ngoi_sao_xanh", "Giải Ngôi sao Xanh", ["ngôi sao xanh"]),
    ("award_hoi_dien_san_khau", "Liên hoan Sân khấu Toàn quốc", ["liên hoan sân khấu toàn quốc", "hội diễn sân khấu"]),
    ("award_wechoice", "WeChoice Awards", ["wechoice awards"]),
    ("award_oscar_international", "Liên hoan phim Quốc tế Hà Nội (HANIFF)", ["liên hoan phim quốc tế hà nội", "haniff"]),
]

DISAMBIGUATION_ROLE_PARENS = {
    "diễn viên", "đạo diễn", "nghệ sĩ", "nghệ sĩ hài", "nsnd", "nsưt",
    "nhà sản xuất", "biên kịch", "người mẫu", "ca sĩ", "mc",
    "diễn viên hài", "nghệ sĩ cải lương", "đạo diễn điện ảnh",
}


def strip_accents(text: str) -> str:
    nfd = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def make_slug(text: str) -> str:
    s = re.sub(r"\s+", "_", text.strip().lower())
    s = re.sub(r"[^\w_]", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s


def _normalize_paren_key(paren: str) -> str:
    p = paren.lower().strip()
    p = re.sub(r"[,;]+", " ", p)
    p = re.sub(r"\bsinh\b", "", p)
    p = re.sub(r"\s+", " ", p).strip()
    return p


class CanonicalEntityLinker:
    """Entity Resolution + Canonical Dictionary Linker cho 2.928+ nút và AwardEvent."""

    def __init__(self, nodes_csv: str = NODES_CSV):
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.alias_to_canonical: Dict[str, str] = {}
        self.surface_to_ids: Dict[str, List[str]] = defaultdict(list)
        self.merged_duplicates_count: int = 0
        self.filtered_noise_nodes_count: int = 0
        self.merge_examples: List[Tuple[str, str]] = []
        self.noise_examples: List[str] = []

        if os.path.exists(nodes_csv):
            self._load_and_resolve(nodes_csv)

        # Thêm các đỉnh AwardEvent chuẩn
        for aid, aname, aliases in KNOWN_AWARDS_CANONICAL:
            self.nodes[aid] = {
                "id": aid,
                "name": aname,
                "label": "AwardEvent",
                "roles": "Giải thưởng Điện ảnh/Sân khấu",
                "type": "AwardEvent",
                "year": "",
                "in_degree": 0,
                "out_degree": 0,
                "source_origin": "curated_award",
            }
            for al in aliases:
                self.surface_to_ids[al.lower()].append(aid)

        self._compile_patterns()

    def _load_and_resolve(self, nodes_csv: str) -> None:
        raw_rows: List[Dict[str, Any]] = []
        with open(nodes_csv, mode="r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                row["in_degree"] = int(row.get("in_degree") or 0)
                row["out_degree"] = int(row.get("out_degree") or 0)
                row["tot_deg"] = row["in_degree"] + row["out_degree"]
                raw_rows.append(row)

        # Bước 1: Lọc nút nhiễu dạng section link (#)
        clean_rows: List[Dict[str, Any]] = []
        for r in raw_rows:
            nid = r["id"]
            name = r["name"]
            if "#" in nid or "#" in name or len(name.strip()) <= 1:
                self.filtered_noise_nodes_count += 1
                if len(self.noise_examples) < 10:
                    self.noise_examples.append(name)
                continue
            clean_rows.append(r)

        # Bước 2: Phát hiện và hợp nhất biến thể tiêu đề trùng nghệ sĩ (Entity Resolution)
        # Gom theo (label, base_name_lower)
        by_base: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
        for r in clean_rows:
            name = r["name"].strip()
            base = re.sub(r"\s*\([^)]*\)\s*", "", name).strip()
            by_base[(r["label"], base.lower())].append(r)

        for (label, base_low), group in by_base.items():
            if len(group) == 1:
                r = group[0]
                self.nodes[r["id"]] = dict(r, source_origin="wikipedia_midterm")
                self.alias_to_canonical[r["id"]] = r["id"]
                continue

            # Nếu cùng (label, base_low) có nhiều nút:
            # Sắp xếp ưu tiên tổng bậc cao nhất làm nút đại diện tiềm năng
            group_sorted = sorted(group, key=lambda x: (-x["tot_deg"], len(x["name"])))
            clusters: List[Dict[str, Any]] = []

            for r in group_sorted:
                m = re.search(r"\(([^)]*)\)", r["name"])
                paren_norm = _normalize_paren_key(m.group(1)) if m else ""
                years = re.findall(r"\b(?:19|20)\d{2}\b", paren_norm)

                matched_canon = None
                for canon in clusters:
                    c_m = re.search(r"\(([^)]*)\)", canon["name"])
                    c_paren = _normalize_paren_key(c_m.group(1)) if c_m else ""
                    c_years = re.findall(r"\b(?:19|20)\d{2}\b", c_paren)

                    # Nếu có 2 năm sinh khác nhau -> 2 người khác nhau (không gộp!)
                    if years and c_years and years != c_years:
                        continue
                    # Nếu cùng nhãn Person và cùng normalized paren (vd: "diễn viên sinh 1961" == "diễn viên, sinh 1961")
                    if paren_norm and c_paren and paren_norm == c_paren:
                        matched_canon = canon
                        break
                    # Nếu 1 bên không có ngoặc và bên kia chỉ mang ngoặc vai trò phổ thông
                    if label == "Person":
                        if (not paren_norm and c_paren in DISAMBIGUATION_ROLE_PARENS) or (
                            not c_paren and paren_norm in DISAMBIGUATION_ROLE_PARENS
                        ):
                            matched_canon = canon
                            break

                if matched_canon is not None:
                    self.alias_to_canonical[r["id"]] = matched_canon["id"]
                    self.merged_duplicates_count += 1
                    if len(self.merge_examples) < 12:
                        self.merge_examples.append((r["name"], matched_canon["name"]))
                    # Hợp nhất roles nếu thiếu
                    if r.get("roles") and not matched_canon.get("roles"):
                        matched_canon["roles"] = r["roles"]
                else:
                    clusters.append(r)

            for canon in clusters:
                self.nodes[canon["id"]] = dict(canon, source_origin="wikipedia_midterm")
                self.alias_to_canonical[canon["id"]] = canon["id"]

        # Bước 3: Lập chỉ mục surface_to_ids (bỏ biến thể quá ngắn 1 từ gây nhiễu cao)
        for nid, n in self.nodes.items():
            full_low = n["name"].strip().lower()
            base = re.sub(r"\s*\([^)]*\)\s*", "", n["name"]).strip().lower()
            for surf in {full_low, base}:
                if not surf or surf in NEGATIVE_STOP_SPANS:
                    continue
                if nid not in self.surface_to_ids[surf]:
                    self.surface_to_ids[surf].append(nid)

        # Sắp xếp ưu tiên node có bậc cao hơn khi trùng surface
        for surf, ids in self.surface_to_ids.items():
            ids.sort(key=lambda x: -(self.nodes[x].get("in_degree", 0) + self.nodes[x].get("out_degree", 0)))

    def _compile_patterns(self) -> None:
        # Xây Aho-style fast multi-pattern regex chia nhóm theo độ dài ưu tiên khớp dài trước
        # Lọc các surface >= 2 từ hoặc >= 5 ký tự (để tên 1 từ như 'Mai', 'Cám' không match đại trà mọi nơi)
        valid_surfs = []
        for s in self.surface_to_ids:
            words = s.split()
            if len(words) >= 2 and len(s) >= 6:
                valid_surfs.append(s)
            elif len(words) == 1 and len(s) >= 7:
                # Tên 1 từ dài (vd: "VTV3", tên hãng phim) giữ lại, vẫn kiểm tra viết hoa khi match
                valid_surfs.append(s)
        valid_surfs.sort(key=lambda x: (-len(x), x))
        self.searchable_surfaces = valid_surfs
        # Lưu chỉ mục theo ký tự đầu để tìm siêu nhanh trên từng văn bản mà không compile regex 3000 nhánh quá nặng
        self.by_first_word: Dict[str, List[str]] = defaultdict(list)
        for s in valid_surfs:
            fw = s.split()[0]
            self.by_first_word[fw].append(s)
        # Cũng lưu các tên tác phẩm 1 từ phổ biến để match có ngữ cảnh ('phim Mai', 'phim Đào'...)
        self.short_artwork_surfaces: Set[str] = {
            s for s, ids in self.surface_to_ids.items()
            if len(s.split()) == 1 and 2 <= len(s) <= 8 and self.nodes[ids[0]]["label"] == "Artwork"
        }

    def link_entities_in_text(self, text: str) -> List[Dict[str, Any]]:
        """Tìm tất cả thực thể đã biết trong đồ thị xuất hiện trong văn bản (tôn trọng ngữ cảnh & viết hoa)."""
        if not text:
            return []
        text_low = text.lower()
        # Tách token cùng offset
        tokens = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[\w]+", text_low)]
        if not tokens:
            return []

        found_spans: List[Tuple[int, int, str, str]] = []  # (start, end, surface, node_id)
        seen_ids: Set[str] = set()

        # Quét từng vị trí token đầu của cụm danh từ
        for i, (tok, start_pos, end_pos) in enumerate(tokens):
            orig_tok = text[start_pos:end_pos]
            # Chỉ bắt đầu khớp ở token viết hoa chữ đầu hoặc toàn chữ hoa/số (trừ AwardEvent/tổ chức phổ biến)
            cand_surfs = self.by_first_word.get(tok, [])
            for surf in cand_surfs:
                sws = surf.split()
                k = len(sws)
                if i + k > len(tokens):
                    continue
                span_end = tokens[i + k - 1][2]
                seg_orig = text[start_pos:span_end]
                seg_low = seg_orig.lower()
                # Bảo đảm khoảng trắng/cấu trúc giữa các từ khớp mượt
                if re.sub(r"\s+", " ", seg_low) != surf:
                    continue

                nid = self.surface_to_ids[surf][0]
                label = self.nodes[nid]["label"]

                # Kiểm tra viết hoa để loại trừ khớp nhầm danh từ thường tiếng Việt ("tình yêu", "nơi tình yêu bắt đầu"...)
                left_ctx = text_low[max(0, start_pos - 30) : start_pos]
                in_quotes = (
                    (start_pos > 0 and text[start_pos - 1] in '"\'«“')
                    or (span_end < len(text) and text[span_end] in '"\'»”')
                )
                cap_words = sum(1 for w in seg_orig.split() if w and w[0].isupper())

                if label == "Person":
                    # Tên người bắt buộc viết hoa chữ đầu mọi âm tiết (loại tuyệt đối danh từ thường viết thường như "khả năng")
                    if cap_words < k:
                        continue
                    # Boundary Capitalization Guard: khong cat lay 2 am tiet cuoi/dau cua mot ten rieng dai hon (vd: Le Thanh Thao -> Thanh Thao)
                    honorifics = {
                        "ông", "bà", "anh", "chị", "cô", "chú", "bác", "em", "thầy", "cố",
                        "nsnd", "nsưt", "ts", "pgs", "gs", "ths", "bs", "mc", "dj", "ca",
                        "vợ", "chồng", "con", "mẹ", "cha", "bố",
                    }
                    if i > 0 and text[tokens[i - 1][2] : start_pos] == " ":
                        prev_orig = text[tokens[i - 1][1] : tokens[i - 1][2]]
                        if prev_orig and prev_orig[0].isupper() and prev_orig.lower() not in honorifics:
                            continue
                    if k == 2 and i + k < len(tokens) and text[span_end : tokens[i + k][1]] == " ":
                        next_orig = text[tokens[i + k][1] : tokens[i + k][2]]
                        if next_orig and next_orig[0].isupper() and not next_orig.isupper():
                            continue
                elif label == "Organization":
                    if cap_words < max(2, k - 1):
                        continue
                elif label == "Artwork":
                    has_cue = any(c in left_ctx for c in ARTWORK_CUES) or in_quotes
                    if not (seg_orig and seg_orig[0].isupper()):
                        continue
                    if not has_cue and cap_words < max(2, k - 1):
                        continue

                found_spans.append((start_pos, span_end, seg_orig, nid))

            # Kiểm tra tác phẩm 1 từ khi có cue 'phim "..."' hoặc 'bộ phim X'
            if tok in self.short_artwork_surfaces and orig_tok[0].isupper():
                left_ctx = text_low[max(0, start_pos - 22) : start_pos]
                in_quotes = start_pos > 0 and text[start_pos - 1] in '"\'«“'
                if any(c in left_ctx for c in ("phim", "bộ phim", "tác phẩm")) and (in_quotes or orig_tok[0].isupper()):
                    nid = self.surface_to_ids[tok][0]
                    found_spans.append((start_pos, end_pos, orig_tok, nid))

        # Khử chồng lấp spans: ưu tiên span dài hơn, rồi node bậc cao hơn
        found_spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
        accepted: List[Dict[str, Any]] = []
        last_end = -1
        for st, en, surf, nid in found_spans:
            if st < last_end:
                continue
            last_end = en
            if nid not in seen_ids:
                seen_ids.add(nid)
                node = self.nodes[nid]
                accepted.append({
                    "node_id": nid,
                    "name": node["name"],
                    "label": node["label"],
                    "surface": surf,
                    "start": st,
                    "end": en,
                    "confidence": 0.96,
                    "method": "entity_linker",
                })
        return accepted


def clean_wiki_for_ner(wikitext: str) -> str:
    """Làm sạch wikitext giữ nguyên [[Link|Text]] và bỏ template/ref để tạo câu gán nhãn NER/RE."""
    t = re.sub(r"<!--.*?-->", " ", wikitext, flags=re.DOTALL)
    t = re.sub(r"<ref[^>]*/>", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"<ref[^>]*>.*?</ref>", " ", t, flags=re.DOTALL | re.IGNORECASE)
    t = re.sub(r"\{\|.*?\|\}", " ", t, flags=re.DOTALL)
    # Rút gọn template nhưng giữ phần nội dung chữ ngắn nếu không lồng
    for _ in range(3):
        t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"={2,}.*?={2,}", ". ", t)
    return t


def extract_span_features(tokens: List[str], i: int, j: int, in_quotes: bool) -> Dict[str, Any]:
    """Rút trích vector đặc trưng ngữ cảnh cho cụm từ tokens[i:j]."""
    span_tokens = tokens[i:j]
    span_orig = " ".join(span_tokens)
    span_low = span_orig.lower()
    prev_1 = tokens[i - 1].lower() if i >= 1 else "<BOS>"
    prev_2 = tokens[i - 2].lower() if i >= 2 else "<BOS>"
    next_1 = tokens[j].lower() if j < len(tokens) else "<EOS>"
    next_2 = tokens[j + 1].lower() if j + 1 < len(tokens) else "<EOS>"
    left_bigram = f"{prev_2} {prev_1}".strip()
    right_bigram = f"{next_1} {next_2}".strip()

    left_window = f"{prev_2} {prev_1}"
    cap_count = sum(1 for tk in span_tokens if tk and tk[0].isupper())
    all_title = all(tk[0].isupper() for tk in span_tokens if tk and tk[0].isalpha())
    first_w = span_tokens[0].lower()
    last_w = span_tokens[-1].lower()

    return {
        "prev_1": prev_1,
        "prev_2": prev_2,
        "next_1": next_1,
        "next_2": next_2,
        "left_bigram": left_bigram,
        "right_bigram": right_bigram,
        "first_word": first_w,
        "last_word": last_w,
        "word_count": len(span_tokens),
        "char_len_bucket": min(5, len(span_low) // 5),
        "cap_ratio": round(cap_count / max(1, len(span_tokens)), 2),
        "all_title": all_title,
        "in_quotes": in_quotes,
        "has_digits": any(ch.isdigit() for ch in span_low),
        "prev_person_cue": any(c in left_window for c in PERSON_CUES),
        "prev_artwork_cue": any(c in left_window for c in ARTWORK_CUES),
        "prev_org_cue": any(c in left_window for c in ORG_CUES),
        "prev_award_cue": any(c in left_window for c in AWARD_CUES),
        "has_org_prefix": first_w in {"hãng", "nhà", "sân", "đoàn", "công", "trung", "đài", "kênh", "studio", "vtv", "htv"},
        "has_award_prefix": first_w in {"giải", "liên", "cánh", "bông", "mai", "huy", "ấn"},
        "starts_sent": i == 0,
    }


def _tokenize_plain_with_spans(sentence: str) -> Tuple[List[str], List[Tuple[int, int]]]:
    tokens: List[str] = []
    spans: List[Tuple[int, int]] = []
    for m in re.finditer(r"[^\s,.;:!?()\"'«»“”–—]+", sentence):
        tokens.append(m.group(0))
        spans.append((m.start(), m.end()))
    return tokens, spans


def build_ner_dataset_from_wikipedia(
    linker: CanonicalEntityLinker,
    cache_json: str = WIKI_CACHE_JSON,
    max_samples: int = 12000,
) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
    """Tạo tập mẫu Distant Supervision (X_feats, y_labels, groups) từ 2.253 bài Wikipedia."""
    with open(cache_json, mode="r", encoding="utf-8") as f:
        cache = json.load(f)

    # Map title_low -> entity label
    title_to_label: Dict[str, str] = {}
    for nid, node in linker.nodes.items():
        if node["label"] in ("Person", "Artwork", "Organization"):
            tl = node["name"].lower()
            title_to_label[tl] = node["label"]
            base = re.sub(r"\s*\([^)]*\)\s*", "", tl).strip()
            if base and base not in title_to_label:
                title_to_label[base] = node["label"]

    X_feats: List[Dict[str, Any]] = []
    y_labels: List[str] = []
    groups: List[str] = []

    award_regex = re.compile(
        r"\b(Giải(?:\s+(?:Cánh\s+diều|Mai\s+Vàng|Ngôi\s+sao\s+Xanh|thưởng\s+[A-ZÀ-Ỹ][^\.,;]{2,35}|[A-ZÀ-Ỹ][^\.,;]{2,30}))|"
        r"Liên\s+hoan\s+phim\s+[^\.,;]{2,35}|Ấn\s+tượng\s+VTV|Bông\s+sen\s+(?:Vàng|Bạc))\b"
    )

    for art_title, raw_wiki in cache.items():
        cleaned = clean_wiki_for_ner(raw_wiki)
        sentences = re.split(r"(?<=[\.\!\?])\s+", cleaned)
        for sent in sentences:
            if len(sent) < 25 or len(sent) > 350:
                continue
            # Thay wikilinks thành plain text đồng thời ghi nhận nhãn tại vị trí tương ứng
            plain_parts: List[str] = []
            gt_spans: List[Tuple[int, int, str]] = []
            pos = 0
            last = 0
            for m in re.finditer(r"\[\[([^\]\|]+)(?:\|([^\]]+))?\]\]", sent):
                plain_parts.append(sent[last : m.start()])
                pos += m.start() - last
                target = m.group(1).split("#")[0].strip().lower()
                disp = (m.group(2) or m.group(1)).strip()
                st_idx = pos
                plain_parts.append(disp)
                pos += len(disp)
                en_idx = pos
                last = m.end()

                lbl = title_to_label.get(target) or title_to_label.get(disp.lower())
                if lbl and disp.lower() not in NEGATIVE_STOP_SPANS and len(disp.split()) <= 6:
                    gt_spans.append((st_idx, en_idx, lbl))

            plain_parts.append(sent[last:])
            plain_sent = "".join(plain_parts)

            # Bổ sung mẫu AwardEvent trong câu
            for am in award_regex.finditer(plain_sent):
                a_txt = am.group(0).strip()
                if 2 <= len(a_txt.split()) <= 7:
                    gt_spans.append((am.start(), am.end(), "AwardEvent"))

            if not gt_spans:
                continue

            tokens, tok_spans = _tokenize_plain_with_spans(plain_sent)
            if len(tokens) < 4:
                continue

            # Map char offset -> token range
            occupied_tokens: Set[int] = set()
            for st_c, en_c, lbl in gt_spans:
                idx_list = [
                    idx for idx, (ts, te) in enumerate(tok_spans)
                    if ts >= st_c - 1 and te <= en_c + 1
                ]
                if not idx_list:
                    continue
                i, j = idx_list[0], idx_list[-1] + 1
                for idx in range(i, j):
                    occupied_tokens.add(idx)
                in_q = (st_c > 0 and plain_sent[st_c - 1] in '"\'«“') or (
                    en_c < len(plain_sent) and plain_sent[en_c] in '"\'»”'
                )
                X_feats.append(extract_span_features(tokens, i, j, in_q))
                y_labels.append(lbl)
                groups.append(art_title)

            # Lấy tối đa 2 mẫu âm (O) mỗi câu từ cụm viết hoa không nằm trong gt_spans
            neg_added = 0
            idx = 1
            while idx < len(tokens) and neg_added < 2:
                if idx not in occupied_tokens and tokens[idx][0].isupper():
                    j = idx + 1
                    while j < len(tokens) and j not in occupied_tokens and j - idx < 4 and tokens[j][0].isupper():
                        j += 1
                    seg_low = " ".join(tokens[idx:j]).lower()
                    if seg_low in NEGATIVE_STOP_SPANS or (j - idx == 1 and len(tokens[idx]) >= 2):
                        X_feats.append(extract_span_features(tokens, idx, j, False))
                        y_labels.append("O")
                        groups.append(art_title)
                        neg_added += 1
                    idx = j
                else:
                    idx += 1

            if len(X_feats) >= max_samples:
                break
        if len(X_feats) >= max_samples:
            break

    return X_feats, y_labels, groups


class TrainedVietnameseNER:
    """Bộ phân lớp NER 5 nhãn (Person, Artwork, Organization, AwardEvent, O)."""

    def __init__(self):
        self.vectorizer = DictVectorizer(sparse=True)
        self.classifier = LogisticRegression(
            max_iter=1000,
            C=2.0,
            class_weight="balanced",
            random_state=42,
        )
        self.metrics: Dict[str, Any] = {}
        self.is_trained: bool = False

    def train_and_evaluate(
        self,
        linker: CanonicalEntityLinker,
        cache_json: str = WIKI_CACHE_JSON,
        max_samples: int = 14000,
    ) -> Dict[str, Any]:
        X_feats, y_labels, groups = build_ner_dataset_from_wikipedia(
            linker=linker,
            cache_json=cache_json,
            max_samples=max_samples,
        )
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
        train_idx, test_idx = next(splitter.split(X_feats, y_labels, groups=groups))

        X_train = [X_feats[i] for i in train_idx]
        y_train = [y_labels[i] for i in train_idx]
        X_test = [X_feats[i] for i in test_idx]
        y_test = [y_labels[i] for i in test_idx]

        X_tr_vec = self.vectorizer.fit_transform(X_train)
        X_te_vec = self.vectorizer.transform(X_test)
        self.classifier.fit(X_tr_vec, y_train)
        self.is_trained = True

        y_pred = self.classifier.predict(X_te_vec)
        labels = sorted(list(set(y_labels)))
        rep = classification_report(y_test, y_pred, labels=labels, output_dict=True, zero_division=0)
        p_mac, r_mac, f_mac, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
        p_wt, r_wt, f_wt, _ = precision_recall_fscore_support(y_test, y_pred, average="weighted", zero_division=0)

        # Chỉ số riêng cho 4 lớp thực thể (bỏ O)
        ent_labels = [l for l in labels if l != "O"]
        p_ent, r_ent, f_ent, _ = precision_recall_fscore_support(
            y_test, y_pred, labels=ent_labels, average="macro", zero_division=0
        )

        self.metrics = {
            "total_samples": len(y_labels),
            "train_samples": len(y_train),
            "test_samples": len(y_test),
            "split_strategy": "GroupShuffleSplit (80% Train / 20% Test by Wikipedia article)",
            "model_architecture": "DictVectorizer + LogisticRegression(class_weight='balanced')",
            "accuracy": round(float(rep["accuracy"]), 4),
            "macro_precision": round(float(p_mac), 4),
            "macro_recall": round(float(r_mac), 4),
            "macro_f1": round(float(f_mac), 4),
            "entity_only_macro_f1": round(float(f_ent), 4),
            "weighted_precision": round(float(p_wt), 4),
            "weighted_recall": round(float(r_wt), 4),
            "weighted_f1": round(float(f_wt), 4),
            "per_class": {
                lbl: {
                    "precision": round(float(rep[lbl]["precision"]), 4),
                    "recall": round(float(rep[lbl]["recall"]), 4),
                    "f1": round(float(rep[lbl]["f1-score"]), 4),
                    "support": int(rep[lbl]["support"]),
                }
                for lbl in labels
            },
        }
        return self.metrics

    def save(self, path: str = NER_MODEL_PATH) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({"vectorizer": self.vectorizer, "classifier": self.classifier, "metrics": self.metrics}, path)

    @classmethod
    def load(cls, path: str = NER_MODEL_PATH) -> "TrainedVietnameseNER":
        data = joblib.load(path)
        obj = cls()
        obj.vectorizer = data["vectorizer"]
        obj.classifier = data["classifier"]
        obj.metrics = data.get("metrics", {})
        obj.is_trained = True
        return obj

    def predict_candidate_spans(self, text: str, min_prob: float = 0.72) -> List[Dict[str, Any]]:
        """Phát hiện các ứng viên thực thể mới (từ ngoặc kép hoặc cụm viết hoa theo sau vai trò/giải thưởng)."""
        if not self.is_trained or not text:
            return []
        results: List[Dict[str, Any]] = []
        sentences = re.split(r"(?<=[\.\!\?])\s+", text)
        for sent in sentences:
            tokens, tok_spans = _tokenize_plain_with_spans(sent)
            n = len(tokens)
            i = 0
            while i < n:
                # Bắt cụm trong ngoặc kép "..." hoặc cụm viết hoa 2..5 từ
                tok_st = tok_spans[i][0]
                in_q = tok_st > 0 and sent[tok_st - 1] in '"\'«“'
                if tokens[i] and tokens[i][0].isupper():
                    j = i + 1
                    while j < n and j - i < 5:
                        nxt = tokens[j]
                        # Cho phép nối chữ thường ngắn như 'của', 'và', 'với', 'trong' trong tên phim/giải thưởng
                        if nxt[0].isupper() or (nxt.lower() in {"của", "và", "về", "trong", "cho", "tại"} and j + 1 < n and tokens[j + 1][0].isupper()):
                            j += 1
                        else:
                            break
                    if j - i >= 2:
                        span_str = " ".join(tokens[i:j])
                        span_low = span_str.lower()
                        if span_low not in NEGATIVE_STOP_SPANS and not any(ch.isdigit() for ch in span_str[:2]):
                            en_pos = tok_spans[j - 1][1]
                            closed_q = en_pos < len(sent) and sent[en_pos] in '"\'»”'
                            feats = extract_span_features(tokens, i, j, in_q or closed_q)
                            vec = self.vectorizer.transform([feats])
                            probs = self.classifier.predict_proba(vec)[0]
                            best_idx = int(np.argmax(probs))
                            best_lbl = str(self.classifier.classes_[best_idx])
                            best_prob = float(probs[best_idx])
                            # Bộ lọc hậu kiểm tránh từ chung chung hoặc địa danh thành tên người
                            if best_lbl != "O" and best_prob >= min_prob:
                                prev_1 = tokens[i - 1].lower() if i >= 1 else ""
                                prev_21 = f"{tokens[i - 2].lower()} {prev_1}".strip() if i >= 2 else prev_1
                                left_w = " ".join(t.lower() for t in tokens[max(0, i - 3) : i])
                                valid = False
                                loc_preps = {"tại", "ở", "tỉnh", "quận", "huyện", "phường", "thành", "hồ", "sông", "đảo"}
                                if (
                                    best_lbl == "Person"
                                    and prev_1 not in loc_preps
                                    and (prev_1 in PERSON_CUES or prev_21 in PERSON_CUES)
                                    and all(w[0].isupper() for w in tokens[i:j] if w[0].isalpha())
                                    and 2 <= (j - i) <= 4
                                ):
                                    valid = True
                                elif best_lbl == "Artwork" and (
                                    (in_q and closed_q) or any(c in left_w for c in ARTWORK_CUES)
                                ):
                                    valid = True
                                elif best_lbl == "Organization" and any(
                                    k in span_low for k in ("hãng phim", "nhà hát", "sân khấu", "studio", "đoàn kịch", "trung tâm")
                                ):
                                    valid = True
                                elif best_lbl == "AwardEvent" and any(
                                    k in span_low for k in ("giải", "liên hoan phim", "cánh diều", "bông sen", "mai vàng", "vtv awards")
                                ):
                                    valid = True
                                if valid:
                                    results.append({
                                        "surface": span_str,
                                        "label": best_lbl,
                                        "confidence": round(best_prob, 4),
                                        "sentence": sent,
                                        "method": "supervised_ner",
                                    })
                    i = j
                else:
                    i += 1
        return results


def discover_emergent_entities_from_news(
    linker: CanonicalEntityLinker,
    ner_model: TrainedVietnameseNER,
    news_path: str = NEWS_JSON,
    min_prob: float = 0.74,
) -> Dict[str, Any]:
    """Dùng Hybrid NER (Linker + Supervised NER) phát hiện thực thể mới từ báo chí VN."""
    if not os.path.exists(news_path):
        return {"new_nodes": {}, "article_entities": {}}

    with open(news_path, mode="r", encoding="utf-8") as f:
        news_data = json.load(f)

    # Đếm ứng viên mới xuất hiện trong báo chí để lọc rác 1-lần trừ khi độ tin cậy rất cao + trong tiêu đề/ngoặc kép
    cand_occurrences: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    article_entities: Dict[str, List[Dict[str, Any]]] = {}

    for art in news_data.get("articles", []):
        aid = art["id"]
        full_text = f"{art['title']}. {art.get('summary', '')} {art.get('full_text', '')}"
        linked = linker.link_entities_in_text(full_text)
        known_lows = {e["name"].lower() for e in linked} | {e["surface"].lower() for e in linked}

        preds = ner_model.predict_candidate_spans(full_text, min_prob=min_prob)
        art_ents = list(linked)
        seen_surf = set(known_lows)

        for pr in preds:
            s_low = pr["surface"].lower().strip()
            if s_low in seen_surf or s_low in linker.surface_to_ids or s_low in NEGATIVE_STOP_SPANS:
                continue
            cand_occurrences[(s_low, pr["label"])].append({
                "article_id": aid,
                "surface": pr["surface"],
                "confidence": pr["confidence"],
                "title": art["title"],
                "in_title": s_low in art["title"].lower(),
            })

        article_entities[aid] = art_ents

    # Chọn các thực thể mới chất lượng: xuất hiện >= 2 bài báo HOẶC (conf >= 0.85 và nằm trong tiêu đề/Award/Org)
    new_nodes: Dict[str, Dict[str, Any]] = {}
    surf_to_new_id: Dict[str, str] = {}
    for (s_low, lbl), occs in cand_occurrences.items():
        if len(occs) >= 2 or (occs[0]["confidence"] >= 0.85 and (occs[0]["in_title"] or lbl in ("AwardEvent", "Organization"))):
            rep_name = Counter(o["surface"] for o in occs).most_common(1)[0][0]
            # Chống trùng với node gốc theo base slug
            slug = make_slug(rep_name)
            if not slug or len(slug) < 4:
                continue
            nid = f"news_{lbl.lower()}_{slug}" if slug in linker.nodes else slug
            if nid in linker.nodes:
                continue
            new_nodes[nid] = {
                "id": nid,
                "name": rep_name,
                "label": lbl,
                "roles": "Nghệ sĩ (báo chí 2026)" if lbl == "Person" else "",
                "type": lbl if lbl != "Person" else "",
                "year": "2026" if lbl == "Artwork" else "",
                "in_degree": 0,
                "out_degree": 0,
                "source_origin": "news_ner_emergent",
                "confidence": round(max(o["confidence"] for o in occs), 4),
            }
            surf_to_new_id[s_low] = nid

    # Gán thêm các thực thể mới này vào article_entities[aid] (và loại subspan ngắn hơn bị chứa lồng)
    for (s_low, lbl), occs in cand_occurrences.items():
        nid = surf_to_new_id.get(s_low)
        if not nid:
            continue
        node = new_nodes[nid]
        for o in occs:
            aid = o["article_id"]
            if not any(e["node_id"] == nid for e in article_entities[aid]):
                article_entities[aid] = [
                    e for e in article_entities[aid]
                    if e["surface"].lower() not in s_low or e["surface"].lower() == s_low
                ]
                article_entities[aid].append({
                    "node_id": nid,
                    "name": node["name"],
                    "label": node["label"],
                    "surface": o["surface"],
                    "confidence": o["confidence"],
                    "method": "supervised_ner",
                })

    return {
        "new_nodes": new_nodes,
        "article_entities": article_entities,
        "emergent_candidates_total": len(cand_occurrences),
        "emergent_accepted": len(new_nodes),
    }


def extract_with_slm(text: str, slm_client: Any) -> Dict[str, Any]:
    """Tầng 3 (Optional): Gọi Spark-X2.6-4B qua Colab để trích xuất thực thể & quan hệ dạng JSON."""
    prompt = (
        "Trích xuất các thực thể (Person, Artwork, Organization, AwardEvent) trong đoạn tin điện ảnh Việt Nam sau "
        "dưới dạng JSON hợp lệ gồm khóa 'entities': [{\"name\": ..., \"label\": ...}]. "
        "Chỉ trả lời JSON, không thêm lời bình.\n\nVăn bản:\n" + text[:1800]
    )
    res = slm_client.generate(prompt, system="Bạn là hệ thống NER tiếng Việt chuyên miền điện ảnh.", reasoning_effort="none")
    return res


def run_ner_pipeline() -> Dict[str, Any]:
    os.makedirs(ENRICHED_DIR, exist_ok=True)
    linker = CanonicalEntityLinker(NODES_CSV)
    print(
        f"[NER] Entity Resolution: {len(linker.nodes)} nut chuan hoa | "
        f"Gop trung lap: {linker.merged_duplicates_count} | Loai nhieu '#': {linker.filtered_noise_nodes_count}"
    )

    ner = TrainedVietnameseNER()
    metrics = ner.train_and_evaluate(linker=linker, cache_json=WIKI_CACHE_JSON, max_samples=14000)
    ner.save(NER_MODEL_PATH)
    print(
        f"[NER] Test Accuracy={metrics['accuracy']:.4f} | "
        f"Macro F1={metrics['macro_f1']:.4f} | Entity Macro F1={metrics['entity_only_macro_f1']:.4f} | "
        f"Weighted F1={metrics['weighted_f1']:.4f}"
    )

    emergent = discover_emergent_entities_from_news(linker=linker, ner_model=ner, news_path=NEWS_JSON)
    print(f"[NER] Phat hien them {emergent['emergent_accepted']} thuc the moi tu bao chi VN (trong {emergent['emergent_candidates_total']} ung vien).")

    out_summary = {
        "entity_resolution": {
            "resolved_node_count": len(linker.nodes),
            "merged_duplicates_count": linker.merged_duplicates_count,
            "filtered_noise_nodes_count": linker.filtered_noise_nodes_count,
            "merge_examples": linker.merge_examples[:8],
            "noise_examples": linker.noise_examples[:8],
        },
        "ner_metrics": metrics,
        "emergent_from_news": {
            "candidates_total": emergent["emergent_candidates_total"],
            "accepted_new_nodes": emergent["emergent_accepted"],
            "sample_new_nodes": list(emergent["new_nodes"].values())[:15],
        },
    }
    with open(NER_METRICS_JSON, mode="w", encoding="utf-8") as f:
        json.dump(out_summary, f, ensure_ascii=False, indent=2)
    return out_summary


if __name__ == "__main__":
    run_ner_pipeline()
