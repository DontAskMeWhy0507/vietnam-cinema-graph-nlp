"""
final_graphrag.py
Động cơ Knowledge Graph, Social Listening Analytics & Multi-hop GraphRAG
kết hợp phân tích SNA (PageRank, Louvain, k-Core, Small-World) và SLM Spark-X2.6-4B.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict, deque
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple

import community as community_louvain
import networkx as nx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from final_ner_model import CanonicalEntityLinker, NODES_CSV
from slm_client import SparkSLMClient


class SLMUnavailableError(RuntimeError):
    """Ném lỗi tường minh khi chưa kết nối được SLM bản hoàn chỉnh và người dùng chưa cho phép Fallback."""

    def __init__(self, payload: Dict[str, Any]):
        super().__init__(payload.get("message", "Chưa kết nối tới SLM Spark-X2.6-4B."))
        self.payload = payload

ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "data")
ENRICHED_DIR = os.path.join(DATA_DIR, "enriched")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")

ENRICHED_NODES_CSV = os.path.join(ENRICHED_DIR, "enriched_nodes.csv")
ENRICHED_EDGES_CSV = os.path.join(ENRICHED_DIR, "enriched_edges.csv")
NEWS_JSON = os.path.join(ENRICHED_DIR, "vietnam_cinema_news.json")
SNA_JSON = os.path.join(REPORTS_DIR, "final_sna_results.json")
QUALITY_JSON = os.path.join(REPORTS_DIR, "final_quality_evaluation.json")
ENRICHMENT_JSON = os.path.join(REPORTS_DIR, "final_enrichment_metrics.json")

ENTITY_LABELS = {"Person", "Artwork", "Organization", "AwardEvent"}


class CinemaGraphRAGEngine:
    """Động cơ GraphRAG Multi-hop + Social Listening Analytics trên Knowledge Graph."""

    def __init__(self, slm_client: Optional[SparkSLMClient] = None):
        self.slm = slm_client or SparkSLMClient()
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Dict[str, Any]] = []
        self.G_dir = nx.MultiDiGraph()
        self.G_entity_und = nx.Graph()  # Đồ thị vô hướng dùng cho shortest path Multi-hop xã hội
        self.G_full_und = nx.Graph()    # Bao gồm cả NewsArticle
        self.news_data: Dict[str, Any] = {}
        self.articles: List[Dict[str, Any]] = []
        self.articles_by_id: Dict[str, Dict[str, Any]] = {}
        self.sna_results: Dict[str, Any] = {}
        self.quality_results: Dict[str, Any] = {}
        self.enrichment_results: Dict[str, Any] = {}
        self.entity_to_articles: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.article_to_entities: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.linker: Optional[CanonicalEntityLinker] = None

        self.tfidf_entity: Optional[TfidfVectorizer] = None
        self.entity_ids_vec: List[str] = []
        self.entity_mat = None

        self.tfidf_news: Optional[TfidfVectorizer] = None
        self.news_ids_vec: List[str] = []
        self.news_mat = None

        self.reload()

    def reload(self) -> None:
        self.nodes.clear()
        self.edges.clear()
        self.G_dir.clear()
        self.G_entity_und.clear()
        self.G_full_und.clear()
        self.entity_to_articles.clear()
        self.article_to_entities.clear()

        if os.path.exists(SNA_JSON):
            with open(SNA_JSON, mode="r", encoding="utf-8") as f:
                self.sna_results = json.load(f)
        if os.path.exists(QUALITY_JSON):
            with open(QUALITY_JSON, mode="r", encoding="utf-8") as f:
                self.quality_results = json.load(f)
        if os.path.exists(ENRICHMENT_JSON):
            with open(ENRICHMENT_JSON, mode="r", encoding="utf-8") as f:
                self.enrichment_results = json.load(f)
        if os.path.exists(NEWS_JSON):
            with open(NEWS_JSON, mode="r", encoding="utf-8") as f:
                self.news_data = json.load(f)
        self.articles = self.news_data.get("articles", [])
        self.articles_by_id = {a["id"]: a for a in self.articles}

        # Nạp nút
        with open(ENRICHED_NODES_CSV, mode="r", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                nid = r["id"]
                self.nodes[nid] = {
                    "id": nid,
                    "name": r["name"],
                    "label": r["label"],
                    "roles": r.get("roles", ""),
                    "type": r.get("type", ""),
                    "year": r.get("year", ""),
                    "in_degree": int(r.get("in_degree") or 0),
                    "out_degree": int(r.get("out_degree") or 0),
                    "news_mentions": int(r.get("news_mentions") or 0),
                    "avg_sentiment": float(r.get("avg_sentiment") or 0.0),
                    "topics": r.get("topics", ""),
                    "source_origin": r.get("source_origin", ""),
                    "pagerank": 0.0,
                    "betweenness": 0.0,
                    "closeness": 0.0,
                    "eigenvector": 0.0,
                    "k_core": 0,
                    "community": -1,
                }
                self.G_dir.add_node(nid, **self.nodes[nid])
                if r["label"] in ENTITY_LABELS:
                    self.G_entity_und.add_node(nid)
                if r["label"] != "Topic":
                    self.G_full_und.add_node(nid)

        # Nạp cạnh
        with open(ENRICHED_EDGES_CSV, mode="r", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                s_id, t_id, rel = r["source_id"], r["target_id"], r["rel_type"]
                if s_id not in self.nodes or t_id not in self.nodes:
                    continue
                edge_rec = {
                    "source_id": s_id,
                    "target_id": t_id,
                    "rel_type": rel,
                    "evidence": r.get("evidence", ""),
                    "confidence": float(r.get("confidence") or 1.0),
                    "timestamp": r.get("timestamp", ""),
                    "source_origin": r.get("source_origin", ""),
                }
                self.edges.append(edge_rec)
                self.G_dir.add_edge(s_id, t_id, key=rel, **edge_rec)
                if self.nodes[s_id]["label"] in ENTITY_LABELS and self.nodes[t_id]["label"] in ENTITY_LABELS:
                    self.G_entity_und.add_edge(s_id, t_id)
                if self.nodes[s_id]["label"] != "Topic" and self.nodes[t_id]["label"] != "Topic":
                    self.G_full_und.add_edge(s_id, t_id)
                if rel == "MENTIONED_IN" and t_id in self.articles_by_id:
                    art = self.articles_by_id[t_id]
                    self.entity_to_articles[s_id].append(art)
                    self.article_to_entities[t_id].append(self.nodes[s_id])

        # Sắp xếp bài báo mới nhất cho mỗi thực thể
        for nid in self.entity_to_articles:
            self.entity_to_articles[nid].sort(key=lambda a: a.get("published_at", ""), reverse=True)

        # Tính nhanh PageRank + k-Core + Louvain trực tiếp trên Enriched Entity Graph để đồng bộ 100% với mọi node
        if self.G_entity_und.number_of_nodes() > 0:
            pr_map = nx.pagerank(
                self.G_dir.subgraph([n for n, d in self.nodes.items() if d["label"] in ENTITY_LABELS]),
                alpha=0.85,
            )
            kc_map = nx.core_number(self.G_entity_und)
            lv_map = community_louvain.best_partition(self.G_entity_und, random_state=42)
            # Nối thêm betweenness/closeness/eigenvector từ SNA cache nếu có
            betw_cache: Dict[str, float] = {}
            rank_sec = self.sna_results.get("enriched_entity", {}).get("ranking", {})
            for lst_key in ("top20_pagerank", "top15_betweenness", "top15_closeness", "top15_eigenvector"):
                for item in rank_sec.get(lst_key, []):
                    betw_cache[item["id"]] = item.get("betweenness", 0.0)
            for nid in self.G_entity_und.nodes():
                self.nodes[nid]["pagerank"] = round(float(pr_map.get(nid, 0.0)), 6)
                self.nodes[nid]["k_core"] = int(kc_map.get(nid, 0))
                self.nodes[nid]["community"] = int(lv_map.get(nid, -1))
                if nid in betw_cache:
                    self.nodes[nid]["betweenness"] = betw_cache[nid]

        # Linker + TF-IDF cho GraphRAG
        self.linker = CanonicalEntityLinker(NODES_CSV)
        # Bổ sung cả nút mới từ báo chí vào surface lookup
        for nid, n in self.nodes.items():
            if nid not in self.linker.nodes and n["label"] in ENTITY_LABELS:
                self.linker.nodes[nid] = n
                low = n["name"].lower().strip()
                if nid not in self.linker.surface_to_ids[low]:
                    self.linker.surface_to_ids[low].append(nid)
        self.linker._compile_patterns()

        # Chỉ mục TF-IDF thực thể (dùng cho GraphRAG search fallback)
        self.entity_ids_vec = [nid for nid, n in self.nodes.items() if n["label"] in ENTITY_LABELS]
        ent_docs = []
        for nid in self.entity_ids_vec:
            n = self.nodes[nid]
            nbr_names = " ".join(self.nodes[nb]["name"] for nb in list(self.G_entity_und.neighbors(nid))[:10])
            ent_docs.append(f"{n['name']} {n['label']} {n['roles']} {n['topics']} {nbr_names}")
        if ent_docs:
            self.tfidf_entity = TfidfVectorizer(ngram_range=(1, 2), max_features=8000)
            self.entity_mat = self.tfidf_entity.fit_transform(ent_docs)

        # Chỉ mục TF-IDF tin tức
        self.news_ids_vec = [a["id"] for a in self.articles]
        news_docs = [
            f"{a['title']} {a.get('summary', '')} {' '.join(a.get('topics', []))} {a.get('full_text', '')[:1200]}"
            for a in self.articles
        ]
        if news_docs:
            self.tfidf_news = TfidfVectorizer(ngram_range=(1, 2), max_features=8000)
            self.news_mat = self.tfidf_news.fit_transform(news_docs)

    def _sentiment_tag(self, score: float) -> str:
        if score >= 0.14:
            return "positive"
        if score <= -0.14:
            return "negative"
        return "neutral"

    def compute_buzz_entities(self, limit: int = 15, label_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Xếp hạng thực thể theo Social Buzz Impact Score = Mentions * (1 + 2.5 * PR_norm)."""
        entity_nodes = [
            n for n in self.nodes.values()
            if n["label"] in ENTITY_LABELS and n["news_mentions"] > 0
            and (label_filter is None or n["label"] == label_filter)
        ]
        if not entity_nodes:
            return []
        max_pr = max((n["pagerank"] for n in entity_nodes), default=1e-6) or 1e-6
        ranked = []
        for n in entity_nodes:
            pr_norm = n["pagerank"] / max_pr
            buzz = n["news_mentions"] * (1.0 + 2.5 * pr_norm) + (0.25 if n["k_core"] >= 15 else 0.0)
            arts = self.entity_to_articles.get(n["id"], [])
            latest_art = arts[0] if arts else None
            ranked.append({
                "id": n["id"],
                "name": n["name"],
                "label": n["label"],
                "roles": n["roles"],
                "news_mentions": n["news_mentions"],
                "avg_sentiment": round(n["avg_sentiment"], 4),
                "sentiment_label": self._sentiment_tag(n["avg_sentiment"]),
                "pagerank": n["pagerank"],
                "k_core": n["k_core"],
                "community": n["community"],
                "buzz_score": round(buzz, 2),
                "topics": [t.strip() for t in (n.get("topics") or "").split(";") if t.strip()],
                "latest_headline": latest_art["title"] if latest_art else "",
                "latest_source": latest_art["source"] if latest_art else "",
                "latest_date": latest_art["published_at"][:10] if latest_art else "",
            })
        ranked.sort(key=lambda x: (-x["buzz_score"], -x["news_mentions"], -x["pagerank"]))
        return ranked[:limit]

    def get_overview(self) -> Dict[str, Any]:
        """Trả về dữ liệu tổng quan Dashboard Social Listening & chỉ số SNA."""
        enr_sna = self.sna_results.get("enriched_entity", {})
        sw = enr_sna.get("small_world", {})
        cc = enr_sna.get("communities_and_cores", {})
        topo = enr_sna.get("topology", {})
        full_kg = self.sna_results.get("full_knowledge_graph", {})

        # Phân bố chủ đề & cảm xúc tin tức
        topic_stats: Dict[str, Dict[str, Any]] = {}
        sent_counts = Counter()
        date_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"positive": 0, "neutral": 0, "negative": 0, "total": 0})
        source_counts = Counter()

        for a in self.articles:
            sl = a.get("sentiment_label", "neutral")
            sent_counts[sl] += 1
            source_counts[a.get("source", "Khác")] += 1
            day = (a.get("published_at") or "")[:10]
            if day:
                date_counts[day][sl] += 1
                date_counts[day]["total"] += 1
            for tp in a.get("topics", []):
                if tp not in topic_stats:
                    topic_stats[tp] = {"topic": tp, "count": 0, "positive": 0, "neutral": 0, "negative": 0, "sum_sent": 0.0}
                topic_stats[tp]["count"] += 1
                topic_stats[tp][sl] += 1
                topic_stats[tp]["sum_sent"] += float(a.get("sentiment_score", 0.0))

        topics_list = []
        for ts in sorted(topic_stats.values(), key=lambda x: -x["count"]):
            topics_list.append({
                "topic": ts["topic"],
                "count": ts["count"],
                "positive": ts["positive"],
                "neutral": ts["neutral"],
                "negative": ts["negative"],
                "avg_sentiment": round(ts["sum_sent"] / ts["count"], 3) if ts["count"] else 0.0,
            })

        timeline = [{"date": d, **date_counts[d]} for d in sorted(date_counts.keys())[-14:]]

        # Cảm xúc theo Top 6 cộng đồng Louvain
        comm_listening = []
        for cm in cc.get("top6_communities", []):
            cid = cm["community_id"]
            cm_nodes = [n for n in self.nodes.values() if n["community"] == cid and n["news_mentions"] > 0]
            pos = sum(1 for n in cm_nodes if n["avg_sentiment"] >= 0.14)
            neg = sum(1 for n in cm_nodes if n["avg_sentiment"] <= -0.14)
            neu = len(cm_nodes) - pos - neg
            lead_name = cm["top_nuclei"][0]["name"] if cm.get("top_nuclei") else f"Cụm C{cid}"
            comm_listening.append({
                "community_id": cid,
                "label": f"C{cid}: {lead_name}",
                "size": cm["size"],
                "active_entities_in_news": len(cm_nodes),
                "total_mentions": cm["news_mentions"],
                "avg_sentiment": cm["avg_sentiment"],
                "positive": pos,
                "neutral": neu,
                "negative": neg,
                "top_orgs": cm.get("top_orgs", []),
            })

        return {
            "kpis": {
                "full_kg_nodes": full_kg.get("nodes", len(self.nodes)),
                "full_kg_edges": full_kg.get("edges", len(self.edges)),
                "entity_nodes": topo.get("nodes", 0),
                "entity_edges": topo.get("edges", 0),
                "relation_types": len(full_kg.get("edge_types", {})) or 14,
                "news_articles": len(self.articles),
                "fetched_at": self.news_data.get("fetched_at", ""),
                "small_world_sigma": sw.get("small_world_sigma", 0.0),
                "avg_path_L": sw.get("avg_shortest_path_length_L", 0.0),
                "pct_within_6_hops": sw.get("pct_within_6_hops", 0.0),
                "louvain_q": cc.get("louvain_modularity_q", 0.0),
                "k_core_max": cc.get("k_core_max", 0),
            },
            "sentiment_summary": {
                "positive": sent_counts.get("positive", 0),
                "neutral": sent_counts.get("neutral", 0),
                "negative": sent_counts.get("negative", 0),
                "total": len(self.articles),
            },
            "source_counts": dict(source_counts),
            "topics": topics_list,
            "timeline": timeline,
            "community_listening": comm_listening,
            "trending_entities": self.compute_buzz_entities(limit=15),
            "trending_artworks": self.compute_buzz_entities(limit=8, label_filter="Artwork"),
            "slm_status": self.slm.health_check(),
        }

    def get_news(
        self,
        topic: Optional[str] = None,
        sentiment: Optional[str] = None,
        source: Optional[str] = None,
        q: Optional[str] = None,
        limit: int = 60,
    ) -> List[Dict[str, Any]]:
        res = []
        ql = (q or "").strip().lower()
        for a in self.articles:
            if topic and topic != "all" and topic not in a.get("topics", []):
                continue
            if sentiment and sentiment != "all" and a.get("sentiment_label") != sentiment:
                continue
            if source and source != "all" and a.get("source") != source:
                continue
            ents = [
                {"id": e["id"], "name": e["name"], "label": e["label"], "pagerank": e["pagerank"]}
                for e in self.article_to_entities.get(a["id"], [])
            ]
            if ql:
                hay = f"{a['title']} {a.get('summary', '')} {' '.join(e['name'] for e in ents)}".lower()
                if ql not in hay:
                    continue
            res.append({
                "id": a["id"],
                "title": a["title"],
                "summary": a.get("summary", ""),
                "url": a["url"],
                "source": a["source"],
                "published_at": a["published_at"],
                "sentiment_label": a["sentiment_label"],
                "sentiment_score": a["sentiment_score"],
                "topics": a.get("topics", []),
                "entities": sorted(ents, key=lambda x: -x["pagerank"])[:8],
            })
            if len(res) >= limit:
                break
        return res

    def search_entities(self, q: str, limit: int = 15) -> List[Dict[str, Any]]:
        ql = (q or "").strip().lower()
        matches = []
        for nid, n in self.nodes.items():
            if n["label"] not in ENTITY_LABELS:
                continue
            nl = n["name"].lower()
            if not ql:
                score = n["pagerank"] * 1000 + n["news_mentions"]
            elif nl == ql:
                score = 10000.0
            elif nl.startswith(ql):
                score = 5000.0 + n["pagerank"] * 1000
            elif ql in nl:
                score = 1000.0 + n["pagerank"] * 1000 + n["news_mentions"] * 10
            else:
                continue
            matches.append((score, n))
        matches.sort(key=lambda x: -x[0])
        return [
            {
                "id": n["id"],
                "name": n["name"],
                "label": n["label"],
                "roles": n["roles"],
                "pagerank": n["pagerank"],
                "k_core": n["k_core"],
                "community": n["community"],
                "in_degree": n["in_degree"],
                "news_mentions": n["news_mentions"],
            }
            for _, n in matches[:limit]
        ]

    def compute_news_propagation(self, seed_ids: List[str], max_hops: int = 2) -> Dict[str, Any]:
        """Tính phạm vi lan tỏa tin tức Multi-hop từ 1 hoặc nhóm thực thể hạt giống trên mạng xã hội."""
        visited: Dict[str, int] = {}
        q: deque = deque()
        for sid in seed_ids:
            if sid in self.G_entity_und:
                visited[sid] = 0
                q.append(sid)

        while q:
            u = q.popleft()
            if visited[u] >= max_hops:
                continue
            for v in self.G_entity_und.neighbors(u):
                if v not in visited:
                    visited[v] = visited[u] + 1
                    q.append(v)

        hop1_ids = [nid for nid, d in visited.items() if d == 1]
        hop2_ids = [nid for nid, d in visited.items() if d == 2]
        hop3_ids = [nid for nid, d in visited.items() if d == 3]
        comms_reached = Counter(self.nodes[nid]["community"] for nid in visited if self.nodes[nid]["community"] >= 0)
        top_reached_persons = sorted(
            [self.nodes[nid] for nid in hop1_ids + hop2_ids if self.nodes[nid]["label"] == "Person"],
            key=lambda x: (-x["pagerank"], -x["news_mentions"]),
        )[:8]
        return {
            "hop1_count": len(hop1_ids),
            "hop2_count": len(hop2_ids),
            "hop3_count": len(hop3_ids),
            "total_reach_within_hops": len(hop1_ids) + len(hop2_ids) + len(hop3_ids),
            "communities_reached_count": len(comms_reached),
            "communities_distribution": dict(comms_reached),
            "key_connected_artists": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "hop": visited[p["id"]],
                    "community": p["community"],
                    "pagerank": p["pagerank"],
                    "k_core": p["k_core"],
                }
                for p in top_reached_persons
            ],
        }

    def _extract_subgraph_payload(
        self,
        center_ids: List[str],
        path_edges: Optional[List[Tuple[str, str]]] = None,
        max_hops: int = 2,
        max_nodes: int = 28,
        include_news_nodes: bool = True,
    ) -> Dict[str, Any]:
        """Xây đồ thị con cô đọng, trực quan gồm đường đi Multi-hop + hàng xóm quan trọng nhất."""
        selected_ids: Set[str] = {cid for cid in center_ids if cid in self.nodes}
        hop_dist: Dict[str, int] = {cid: 0 for cid in selected_ids}

        if path_edges:
            for u, v in path_edges:
                selected_ids.add(u)
                selected_ids.add(v)
                hop_dist.setdefault(u, 1)
                hop_dist.setdefault(v, 1)

        # Mở rộng theo ưu tiên độ quan trọng (PageRank + Buzz)
        frontier = list(selected_ids)
        for h in range(1, max_hops + 1):
            candidates: List[Tuple[float, str]] = []
            for u in frontier:
                if u not in self.G_entity_und:
                    continue
                for v in self.G_entity_und.neighbors(u):
                    if v not in selected_ids:
                        nv = self.nodes[v]
                        sc = nv["pagerank"] * 1000.0 + nv["news_mentions"] * 1.5 + (0.5 if nv["label"] == "Person" else 0.2)
                        candidates.append((sc, v))
            candidates.sort(key=lambda x: -x[0])
            new_frontier = []
            for _, v in candidates:
                if len(selected_ids) >= max_nodes - (4 if include_news_nodes else 0):
                    break
                if v not in selected_ids:
                    selected_ids.add(v)
                    hop_dist[v] = h
                    new_frontier.append(v)
            frontier = new_frontier
            if not frontier or len(selected_ids) >= max_nodes:
                break

        # Bổ sung tối đa 4 nút bài báo mới nhất nối vào seed
        if include_news_nodes:
            added_news = 0
            for cid in center_ids:
                for art in self.entity_to_articles.get(cid, [])[:2]:
                    if art["id"] in self.nodes and art["id"] not in selected_ids and added_news < 4:
                        selected_ids.add(art["id"])
                        hop_dist[art["id"]] = 1
                        added_news += 1

        nodes_out = []
        for nid in selected_ids:
            n = self.nodes[nid]
            nodes_out.append({
                "id": nid,
                "name": n["name"],
                "label": n["label"],
                "is_seed": nid in center_ids,
                "hop": hop_dist.get(nid, 1),
                "community": n["community"],
                "k_core": n["k_core"],
                "pagerank": n["pagerank"],
                "news_mentions": n["news_mentions"],
                "avg_sentiment": round(n["avg_sentiment"], 3),
                "in_degree": n["in_degree"],
                "out_degree": n["out_degree"],
            })

        # Lọc cạnh giữa các nút đã chọn, ưu tiên đường đi quan trọng & đa dạng rel_type
        edges_out = []
        seen_pair_rel: Set[Tuple[str, str, str]] = set()
        path_edge_set = {(u, v) for u, v in (path_edges or [])} | {(v, u) for u, v in (path_edges or [])}

        # Đưa cạnh đường đi lên trước
        for u, v in selected_ids_pairs(selected_ids, self.G_dir):
            pass

        candidate_edges = []
        for u in selected_ids:
            for _, v, rel, data in self.G_dir.out_edges(u, keys=True, data=True):
                if v in selected_ids and u != v:
                    is_on_path = (u, v) in path_edge_set
                    priority = (2 if is_on_path else 0) + (1 if rel in ("DIRECTED_ACTOR", "MENTORED", "MENTIONED_IN", "AWARDED_AT") else 0)
                    candidate_edges.append((priority, u, v, rel, data, is_on_path))

        candidate_edges.sort(key=lambda x: -x[0])
        for _, u, v, rel, data, is_on_path in candidate_edges:
            if (u, v, rel) in seen_pair_rel:
                continue
            seen_pair_rel.add((u, v, rel))
            edges_out.append({
                "source": u,
                "target": v,
                "rel_type": rel,
                "evidence": data.get("evidence", "")[:180],
                "is_path_edge": is_on_path,
            })
            if len(edges_out) >= 65:
                break

        return {"nodes": nodes_out, "edges": edges_out}

    def get_entity_profile(self, node_id: str, hops: int = 2) -> Optional[Dict[str, Any]]:
        if node_id not in self.nodes:
            return None
        n = self.nodes[node_id]
        prop = self.compute_news_propagation([node_id], max_hops=max(1, min(3, hops)))
        sub = self._extract_subgraph_payload([node_id], max_hops=max(1, min(3, hops)), max_nodes=18)
        arts = [
            {
                "id": a["id"],
                "title": a["title"],
                "source": a["source"],
                "published_at": a["published_at"],
                "sentiment_label": a["sentiment_label"],
                "sentiment_score": a["sentiment_score"],
                "topics": a["topics"],
                "url": a["url"],
            }
            for a in self.entity_to_articles.get(node_id, [])[:10]
        ]

        # Thống kê phân bố quan hệ xung quanh nút
        rel_summary = Counter()
        for _, _, rel in self.G_dir.out_edges(node_id, keys=True):
            rel_summary[rel] += 1
        for _, _, rel in self.G_dir.in_edges(node_id, keys=True):
            rel_summary[f"IN:{rel}"] += 1

        return {
            "entity": n,
            "relation_summary": dict(rel_summary),
            "propagation": prop,
            "subgraph": sub,
            "related_news": arts,
        }

    def find_multihop_paths(self, source_id: str, target_id: str, max_hops: int = 4) -> Dict[str, Any]:
        """Tìm toàn bộ đường đi ngắn nhất Multi-hop giữa 2 thực thể trên đồ thị tri thức."""
        if source_id not in self.G_entity_und or target_id not in self.G_entity_und:
            return {"found": False, "source_id": source_id, "target_id": target_id, "paths": [], "subgraph": {"nodes": [], "edges": []}}

        try:
            raw_paths = []
            for p in nx.all_shortest_paths(self.G_entity_und, source=source_id, target=target_id):
                if len(p) - 1 <= max_hops:
                    raw_paths.append(p)
                if len(raw_paths) >= 6:
                    break
        except nx.NetworkXNoPath:
            raw_paths = []

        formatted_paths = []
        path_edges_all: List[Tuple[str, str]] = []
        for p in raw_paths:
            steps = []
            for i in range(len(p) - 1):
                u, v = p[i], p[i + 1]
                path_edges_all.append((u, v))
                # Chọn cạnh có hướng ý nghĩa nhất giữa u và v
                chosen = None
                for _, _, rel, data in self.G_dir.out_edges(u, keys=True, data=True):
                    if data or True:
                        pass
                pair_cands = []
                if self.G_dir.has_edge(u, v):
                    for rel, data in self.G_dir[u][v].items():
                        pair_cands.append((u, v, rel, data.get("evidence", "")))
                if self.G_dir.has_edge(v, u):
                    for rel, data in self.G_dir[v][u].items():
                        pair_cands.append((v, u, rel, data.get("evidence", "")))
                # Ưu tiên DIRECTED_ACTOR / MENTORED / MARRIED_TO / ACTED_IN / CO_STARRED
                prio = {"MENTORED": 5, "DIRECTED_ACTOR": 4, "MARRIED_TO": 4, "ACTED_IN": 3, "DIRECTED": 3, "AWARDED_AT": 3, "CO_STARRED": 2}
                pair_cands.sort(key=lambda x: -prio.get(x[2], 1))
                chosen = pair_cands[0] if pair_cands else (u, v, "CONNECTED", "")
                steps.append({
                    "from_id": chosen[0],
                    "from_name": self.nodes[chosen[0]]["name"],
                    "to_id": chosen[1],
                    "to_name": self.nodes[chosen[1]]["name"],
                    "rel_type": chosen[2],
                    "evidence": chosen[3][:200],
                })
            formatted_paths.append({
                "hops": len(p) - 1,
                "node_ids": p,
                "node_names": [self.nodes[x]["name"] for x in p],
                "steps": steps,
            })

        sub = self._extract_subgraph_payload(
            center_ids=[source_id, target_id],
            path_edges=path_edges_all,
            max_hops=1,
            max_nodes=18,
            include_news_nodes=True,
        )
        return {
            "found": len(formatted_paths) > 0,
            "source": {"id": source_id, "name": self.nodes[source_id]["name"]},
            "target": {"id": target_id, "name": self.nodes[target_id]["name"]},
            "shortest_hops": formatted_paths[0]["hops"] if formatted_paths else None,
            "paths": formatted_paths,
            "subgraph": sub,
        }

    def _detect_seed_entities(self, question: str) -> List[Dict[str, Any]]:
        seeds: List[Dict[str, Any]] = []
        seen: Set[str] = set()
        if self.linker:
            linked = self.linker.link_entities_in_text(question)
            for e in linked:
                nid = e["node_id"]
                if nid in self.nodes and nid not in seen:
                    seen.add(nid)
                    seeds.append(self.nodes[nid])

        # Nếu chưa đủ hoặc tìm thêm bằng so khớp chuỗi con tên thực thể (hỗ trợ người dùng gõ thường không viết hoa)
        ql = question.lower()
        if len(seeds) < 2:
            cands = []
            for nid in self.entity_ids_vec:
                if nid in seen:
                    continue
                n = self.nodes[nid]
                base = re.sub(r"\s*\([^)]*\)\s*", "", n["name"]).strip().lower()
                if len(base.split()) >= 2 and len(base) >= 6 and re.search(rf"(?<!\w){re.escape(base)}(?!\w)", ql):
                    cands.append((len(base), n["pagerank"], n))
            cands.sort(key=lambda x: (-x[0], -x[1]))
            for _, _, n in cands[:3]:
                if n["id"] not in seen:
                    seen.add(n["id"])
                    seeds.append(n)

        # Fallback TF-IDF nếu câu hỏi theo chủ đề chung (vd: "xu hướng phòng vé tuần này", "cụm VFC nổi bật")
        if not seeds and self.tfidf_entity is not None and self.entity_mat is not None:
            q_vec = self.tfidf_entity.transform([question])
            sims = cosine_similarity(q_vec, self.entity_mat).flatten()
            top_idx = np.argsort(-sims)[:5]
            for idx in top_idx:
                if sims[idx] > 0.08:
                    nid = self.entity_ids_vec[idx]
                    n = self.nodes[nid]
                    if nid not in seen:
                        seen.add(nid)
                        seeds.append(n)
                if len(seeds) >= 2:
                    break

        if not seeds:
            # Fallback sang top buzzing artists
            for b in self.compute_buzz_entities(limit=2):
                seeds.append(self.nodes[b["id"]])

        return seeds[:4]

    def _retrieve_relevant_news(self, question: str, seed_ids: List[str], limit: int = 6) -> List[Dict[str, Any]]:
        scored: Dict[str, Tuple[float, Dict[str, Any]]] = {}
        for sid in seed_ids:
            for art in self.entity_to_articles.get(sid, []):
                scored[art["id"]] = (2.5 + float(art.get("sentiment_score", 0.0)) * 0.1, art)

        if self.tfidf_news is not None and self.news_mat is not None:
            q_vec = self.tfidf_news.transform([question])
            sims = cosine_similarity(q_vec, self.news_mat).flatten()
            for idx in np.argsort(-sims)[:10]:
                if sims[idx] > 0.05:
                    aid = self.news_ids_vec[idx]
                    art = self.articles_by_id[aid]
                    old_sc = scored[aid][0] if aid in scored else 0.0
                    scored[aid] = (max(old_sc, float(sims[idx]) * 2.0), art)

        if not scored:
            for art in self.articles[:limit]:
                scored[art["id"]] = (0.5, art)

        out = sorted(scored.values(), key=lambda x: (-x[0], x[1].get("published_at", "")), reverse=False)
        out = sorted(scored.values(), key=lambda x: (-x[0], x[1].get("published_at", "")))
        return [
            {
                "id": a["id"],
                "title": a["title"],
                "source": a["source"],
                "published_at": a["published_at"],
                "sentiment_label": a["sentiment_label"],
                "sentiment_score": a["sentiment_score"],
                "topics": a["topics"],
                "url": a["url"],
                "snippet": (a.get("full_text") or a.get("summary") or "")[:240],
            }
            for _, a in out[:limit]
        ]

    def _prepare_query_context(self, question: str, max_hops: int = 2) -> Dict[str, Any]:
        """Truy xuất đồ thị con, chuỗi multi-hop, lan tỏa, tin liên quan và ghép prompt GraphRAG."""
        t0 = time.time()
        max_hops = max(1, min(3, int(max_hops)))
        seeds = self._detect_seed_entities(question)
        seed_ids = [s["id"] for s in seeds]

        reasoning_paths: List[Dict[str, Any]] = []
        path_edges: List[Tuple[str, str]] = []
        if len(seed_ids) >= 2:
            for i in range(len(seed_ids)):
                for j in range(i + 1, min(len(seed_ids), 3)):
                    mp = self.find_multihop_paths(seed_ids[i], seed_ids[j], max_hops=max(2, max_hops + 1))
                    if mp["found"]:
                        reasoning_paths.extend(mp["paths"][:2])
                        for p in mp["paths"][:2]:
                            for u, v in zip(p["node_ids"], p["node_ids"][1:]):
                                path_edges.append((u, v))

        subgraph = self._extract_subgraph_payload(
            center_ids=seed_ids,
            path_edges=path_edges,
            max_hops=max_hops,
            max_nodes=18,
            include_news_nodes=True,
        )
        propagation = self.compute_news_propagation(seed_ids, max_hops=max_hops)
        related_news = self._retrieve_relevant_news(question, seed_ids, limit=6)

        # Tổng hợp ngữ cảnh đồ thị giàu cấu trúc cho SLM
        ctx_lines: List[str] = []
        ctx_lines.append("=== 1. CHỈ SỐ SNA CỦA THỰC THỂ HẠT GIỐNG ===")
        for s in seeds:
            ctx_lines.append(
                f"- {s['name']} [{s['label']}]: PageRank={s['pagerank']}, k-Core={s['k_core']}, "
                f"Community=C{s['community']}, InDeg={s['in_degree']}, OutDeg={s['out_degree']}, "
                f"NewsMentions={s['news_mentions']}, AvgSentiment={s['avg_sentiment']:+.2f}"
            )
        ctx_lines.append(
            f"\n=== 2. PHẠM VI LAN TỎA {max_hops}-HOP ==="
            f"\n- 1-hop trực tiếp: {propagation['hop1_count']} thực thể | 2-hop gián tiếp: {propagation['hop2_count']} thực thể"
            f"\n- Cộng đồng Louvain kết nối: {propagation['communities_reached_count']} cụm"
        )
        if reasoning_paths:
            ctx_lines.append("\n=== 3. CHUỖI SUY LUẬN MULTI-HOP ===")
            for rp in reasoning_paths[:4]:
                step_strs = [f"{st['from_name']} --[{st['rel_type']}]--> {st['to_name']}" for st in rp["steps"]]
                ctx_lines.append(f"- ({rp['hops']} bước): " + " | ".join(step_strs))

        ctx_lines.append("\n=== 4. QUAN HỆ ĐỒ THỊ TRI THỨC TRÍCH XUẤT ===")
        id_name = {n["id"]: n["name"] for n in subgraph["nodes"]}
        for ed in subgraph["edges"][:22]:
            ctx_lines.append(
                f"- {id_name.get(ed['source'], ed['source'])} --[{ed['rel_type']}]--> "
                f"{id_name.get(ed['target'], ed['target'])} ({ed['evidence'][:110]})"
            )

        ctx_lines.append("\n=== 5. TIN TỨC BÁO CHÍ MỚI NHẤT LIÊN QUAN ===")
        for a in related_news:
            ctx_lines.append(
                f"- [{a['source']} | {a['published_at'][:10]} | {a['sentiment_label']} ({a['sentiment_score']:+.2f})] "
                f"{a['title']}: {a['snippet'][:160]}"
            )

        graph_context = "\n".join(ctx_lines)
        prompt = (
            f"Dựa TUYỆT ĐỐI vào dữ liệu Đồ thị Tri thức, chỉ số SNA và tin tức báo chí bên dưới để trả lời câu hỏi bằng tiếng Việt rõ ràng, dễ đọc (khoảng 300–550 từ).\n"
            f"BẮT BUỘC trình bày đúng bố cục 3 mục xuống dòng và gạch đầu dòng riêng (KHÔNG gộp thành 1 đoạn văn, KHÔNG viết '---'):\n\n"
            f"### 1. Vị thế SNA của các thực thể liên quan\n"
            f"- Nêu chính xác từng chỉ số PageRank, k-Core, Cộng đồng (C...), InDeg/OutDeg, số tin báo và điểm cảm xúc.\n\n"
            f"### 2. Kết nối Multi-hop & Phạm vi lan tỏa\n"
            f"- Phân tích từng chặng đường đi (ví dụ A --[QUAN_HỆ]--> B), tầm lan tỏa 1-hop, 2-hop và các cộng đồng liên thông.\n\n"
            f"### 3. Dư luận Báo chí Mới nhất\n"
            f"- Tóm tắt từng bài báo nổi bật (tên báo, ngày, nhãn cảm xúc) và nhận định chung. Kết thúc trọn câu.\n\n"
            f"CÂU HỎI: {question}\n\n{graph_context}"
        )

        seed_payload = [
            {
                "id": s["id"],
                "name": s["name"],
                "label": s["label"],
                "community": s["community"],
                "k_core": s["k_core"],
                "pagerank": s["pagerank"],
                "news_mentions": s["news_mentions"],
                "avg_sentiment": round(s["avg_sentiment"], 3),
            }
            for s in seeds
        ]
        return {
            "t0": t0,
            "max_hops": max_hops,
            "seeds": seeds,
            "seed_payload": seed_payload,
            "subgraph": subgraph,
            "reasoning_paths": reasoning_paths,
            "propagation": propagation,
            "related_news": related_news,
            "prompt": prompt,
        }

    def _build_unavailable_payload(self, question: str, ctx: Dict[str, Any], err_detail: str) -> Dict[str, Any]:
        active_mdl = getattr(self.slm, "active_model", self.slm.MODEL_ID)
        return {
            "code": "SLM_UNAVAILABLE",
            "slm_mode": "slm_unavailable",
            "requires_user_consent": True,
            "can_fallback": True,
            "model_name": active_mdl,
            "message": (
                f"Chưa kết nối được bản hoàn chỉnh SLM {active_mdl}. "
                "Hệ thống KHÔNG tự động dùng Fallback trừ khi bạn bấm đồng ý."
            ),
            "error": err_detail,
            "question": question,
            "max_hops": ctx["max_hops"],
            "seed_entities": ctx["seed_payload"],
            "reasoning_paths": ctx["reasoning_paths"][:4],
            "propagation": ctx["propagation"],
            "subgraph": ctx["subgraph"],
            "related_news": ctx["related_news"],
            "latency_ms": round((time.time() - ctx["t0"]) * 1000.0, 1),
        }

    def _build_fallback_answer(self, question: str, ctx: Dict[str, Any]) -> Tuple[str, str]:
        """Tổng hợp câu trả lời Extractive Grounded Fallback khi người dùng đã chủ động đồng ý."""
        max_hops = ctx["max_hops"]
        seeds = ctx["seeds"]
        subgraph = ctx["subgraph"]
        reasoning_paths = ctx["reasoning_paths"]
        propagation = ctx["propagation"]
        related_news = ctx["related_news"]

        parts: List[str] = [
            f"**[Chế độ Fallback do người dùng đồng ý]** *Phân tích GraphRAG Multi-hop ({max_hops} chặng) cho:* *\"{question}\"*\n"
        ]
        seed_desc = ", ".join(
            f"**{s['name']}** (`{s['label']}`, Cụm `C{s['community']}`, k-Core=`{s['k_core']}`, PageRank=`{s['pagerank']:.5f}`, `{s['news_mentions']}` tin báo, cảm xúc `{s['avg_sentiment']:+.2f}`)"
            for s in seeds
        )
        parts.append(f"1. **Thực thể hạt giống & Vị thế SNA:** {seed_desc}.")
        parts.append(
            f"2. **Phạm vi lan tỏa thông tin ({max_hops}-hop):** Tiếp cận **{propagation['hop1_count']}** thực thể trực tiếp ở bước 1 và **{propagation['hop2_count']}** thực thể gián tiếp ở bước 2, vươn tới **{propagation['communities_reached_count']}** cộng đồng nghệ thuật Louvain."
        )
        if reasoning_paths:
            parts.append("3. **Đường đi suy luận Multi-hop phát hiện:**")
            for rp in reasoning_paths[:3]:
                chain = " → ".join(
                    f"{st['from_name']} *[{st['rel_type']}]* {st['to_name']}" if idx == 0 else f"*[{st['rel_type']}]* {st['to_name']}"
                    for idx, st in enumerate(rp["steps"])
                )
                parts.append(f"   - ({rp['hops']} bước): {chain}")
        if propagation["key_connected_artists"]:
            nbr_s = ", ".join(
                f"{k['name']} ({k['hop']}-hop, C{k['community']}, k-Core={k['k_core']})"
                for k in propagation["key_connected_artists"][:5]
            )
            parts.append(f"4. **Nghệ sĩ liên kết nổi bật chịu tác động lan tỏa:** {nbr_s}.")
        if related_news:
            parts.append("5. **Dòng chảy Social Listening báo chí mới nhất:**")
            for a in related_news[:4]:
                parts.append(
                    f"   - *[{a['source']}, {a['published_at'][:10]}, {a['sentiment_label']} ({a['sentiment_score']:+.2f})]* **{a['title']}**"
                )
        answer = "\n".join(parts)
        thinking = (
            f"[GraphRAG Trace - Extractive Fallback (User Consented)]\n"
            f"- Seeds: {[s['id'] for s in seeds]}\n"
            f"- Multi-hop Subgraph: {len(subgraph['nodes'])} nodes, {len(subgraph['edges'])} edges (max_hops={max_hops})\n"
            f"- News Grounded: {len(related_news)} articles\n"
            f"- Status: Người dùng đã xác nhận chạy chế độ Fallback tạm thời khi SLM chưa kết nối."
        )
        return answer, thinking

    def query(
        self,
        question: str,
        max_hops: int = 2,
        reasoning_effort: str = "none",
        allow_fallback: bool = False,
    ) -> Dict[str, Any]:
        """Thực thi suy luận Multi-hop GraphRAG với SLM; KHÔNG tự động fallback trừ khi allow_fallback=True."""
        ctx = self._prepare_query_context(question=question, max_hops=max_hops)
        slm_res = self.slm.generate(ctx["prompt"], reasoning_effort=reasoning_effort)
        if slm_res.get("ok") and slm_res.get("content"):
            answer = slm_res["content"]
            thinking = slm_res.get("reasoning_content", "")
            slm_mode = slm_res.get("mode", "live_colab_spark")
            fallback_used = False
        elif not allow_fallback:
            err_detail = slm_res.get("error") or "Chưa bật Local SLM (RTX 5060) hoặc chưa cấu hình URL Colab Cloudflare."
            raise SLMUnavailableError(self._build_unavailable_payload(question, ctx, err_detail))
        else:
            answer, thinking = self._build_fallback_answer(question, ctx)
            slm_mode = "graphrag_extractive_fallback"
            fallback_used = True

        return {
            "question": question,
            "answer": answer,
            "thinking_trace": thinking,
            "slm_mode": slm_mode,
            "fallback_used": fallback_used,
            "model_name": getattr(self.slm, "active_model", self.slm.MODEL_ID),
            "max_hops": ctx["max_hops"],
            "seed_entities": ctx["seed_payload"],
            "reasoning_paths": ctx["reasoning_paths"][:4],
            "propagation": ctx["propagation"],
            "subgraph": ctx["subgraph"],
            "related_news": ctx["related_news"],
            "latency_ms": round((time.time() - ctx["t0"]) * 1000.0, 1),
        }

    def prepare_stream(
        self,
        question: str,
        max_hops: int = 2,
        reasoning_effort: str = "none",
        allow_fallback: bool = False,
    ) -> Iterator[Dict[str, Any]]:
        """Kiểm tra SLM trước rồi trả về generator stream từng token kiểu ChatGPT."""
        ctx = self._prepare_query_context(question=question, max_hops=max_hops)
        status = self.slm.health_check()
        connected = bool(status.get("connected"))
        if not connected and not allow_fallback:
            err_detail = status.get("message") or "Chưa bật Local SLM (RTX 5060) hoặc chưa cấu hình URL Colab Cloudflare."
            raise SLMUnavailableError(self._build_unavailable_payload(question, ctx, err_detail))

        active_mdl = status.get("model") or getattr(self.slm, "active_model", self.slm.MODEL_ID)

        def _gen() -> Iterator[Dict[str, Any]]:
            yield {
                "type": "evidence",
                "question": question,
                "max_hops": ctx["max_hops"],
                "model_name": active_mdl,
                "seed_entities": ctx["seed_payload"],
                "reasoning_paths": ctx["reasoning_paths"][:4],
                "propagation": ctx["propagation"],
                "subgraph": ctx["subgraph"],
                "related_news": ctx["related_news"],
            }
            if not connected:
                fb_ans, fb_think = self._build_fallback_answer(question, ctx)
                yield {"type": "thinking_delta", "delta": fb_think}
                words = fb_ans.split(" ")
                for i in range(0, len(words), 4):
                    chunk = " ".join(words[i : i + 4]) + (" " if i + 4 < len(words) else "")
                    yield {"type": "content_delta", "delta": chunk}
                    time.sleep(0.015)
                yield {
                    "type": "done",
                    "slm_mode": "graphrag_extractive_fallback",
                    "fallback_used": True,
                    "model_name": active_mdl,
                    "latency_ms": round((time.time() - ctx["t0"]) * 1000.0, 1),
                }
                return

            has_content = False
            think_buf: List[str] = []
            mode_out = status.get("mode", "live_local_spark")
            retrieval_trace = (
                f"[Retrieval Trace - {active_mdl}]\n"
                f"- Seeds: {[s['id'] for s in ctx['seeds']]}\n"
                f"- Subgraph: {len(ctx['subgraph']['nodes'])} nodes, {len(ctx['subgraph']['edges'])} edges ({ctx['max_hops']}-hop)\n"
                f"- Reach: 1-hop={ctx['propagation']['hop1_count']}, 2-hop={ctx['propagation']['hop2_count']}, Communities={ctx['propagation']['communities_reached_count']}\n"
                f"- Grounded News: {len(ctx['related_news'])} articles\n"
            )
            yield {"type": "thinking_delta", "delta": retrieval_trace}
            for ev in self.slm.stream_generate(ctx["prompt"], reasoning_effort=reasoning_effort):
                etype = ev.get("type")
                if etype == "thinking_delta":
                    think_buf.append(ev["delta"])
                    yield ev
                elif etype == "content_delta":
                    has_content = True
                    yield ev
                elif etype == "error":
                    yield ev
                    return
                elif etype == "done":
                    mode_out = ev.get("mode", mode_out)
            if not has_content and think_buf:
                fallback_from_think = "".join(think_buf).strip()
                yield {"type": "content_delta", "delta": fallback_from_think}
            yield {
                "type": "done",
                "slm_mode": mode_out,
                "fallback_used": False,
                "model_name": active_mdl,
                "latency_ms": round((time.time() - ctx["t0"]) * 1000.0, 1),
            }

        return _gen()


def selected_ids_pairs(s_ids: Set[str], G: nx.MultiDiGraph) -> List[Tuple[str, str]]:
    return []


if __name__ == "__main__":
    eng = CinemaGraphRAGEngine()
    ov = eng.get_overview()
    print("KPIs:", ov["kpis"])
    print("Top 5 Buzz:", [(b["name"], b["buzz_score"], b["news_mentions"], b["sentiment_label"]) for b in ov["trending_entities"][:5]])
    q_res = eng.query("Mối quan hệ giữa Trấn Thành và Ninh Dương Lan Ngọc trên đồ thị và tin tức gần đây ra sao?", max_hops=2, allow_fallback=True)
    print("Query seeds:", [s["name"] for s in q_res["seed_entities"]])
    print("Reasoning paths count:", len(q_res["reasoning_paths"]))
    print("Subgraph:", len(q_res["subgraph"]["nodes"]), "nodes,", len(q_res["subgraph"]["edges"]), "edges")
    print("Answer preview:\n", q_res["answer"][:500])
