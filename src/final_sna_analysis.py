"""
final_sna_analysis.py
Phân tích mạng xã hội chuyên sâu cho bài tập cuối kỳ SNA (Nhóm 10):
1. Chứng minh khái niệm Thế giới nhỏ (Small-World: L, C, phân bố 1..7+ hops, 10 đồ thị Erdős-Rényi, sigma)
2. Xếp hạng đỉnh đa thuật toán (PageRank d=0.75/0.85/0.90, HITS, Betweenness, Closeness, Eigenvector) + Tương quan Spearman
3. Phát hiện Cộng đồng (Louvain vs Greedy Modularity) & Tìm Hạt nhân (k-Core, Community Nuclei, Inter-community Brokers)
"""

from __future__ import annotations

import csv
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List, Set, Tuple

import community as community_louvain
import networkx as nx
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, shortest_path
from scipy.stats import spearmanr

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

MIDTERM_NODES_CSV = os.path.join(DATA_DIR, "vietnam_cinema_nodes.csv")
MIDTERM_EDGES_CSV = os.path.join(DATA_DIR, "vietnam_cinema_edges.csv")
ENRICHED_NODES_CSV = os.path.join(ENRICHED_DIR, "enriched_nodes.csv")
ENRICHED_EDGES_CSV = os.path.join(ENRICHED_DIR, "enriched_edges.csv")
SNA_OUT_JSON = os.path.join(REPORTS_DIR, "final_sna_results.json")

ENTITY_LABELS = {"Person", "Artwork", "Organization", "AwardEvent"}


def _load_graph_subset(
    nodes_csv: str,
    edges_csv: str,
    allowed_labels: Optional[Set[str]] = None,
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str, str, str]]]:
    nodes: List[Dict[str, Any]] = []
    allowed_ids: Set[str] = set()
    with open(nodes_csv, mode="r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if allowed_labels and r["label"] not in allowed_labels:
                continue
            nodes.append({
                "id": r["id"],
                "name": r["name"],
                "label": r["label"],
                "roles": r.get("roles", ""),
                "type": r.get("type", ""),
                "year": r.get("year", ""),
                "in_degree": 0,
                "out_degree": 0,
                "news_mentions": int(r.get("news_mentions") or 0),
                "avg_sentiment": float(r.get("avg_sentiment") or 0.0),
                "topics": r.get("topics", ""),
                "source_origin": r.get("source_origin", "wikipedia"),
            })
            allowed_ids.add(r["id"])

    edges: List[Tuple[str, str, str, str]] = []
    node_map = {n["id"]: n for n in nodes}
    seen_directed: Set[Tuple[str, str, str]] = set()
    with open(edges_csv, mode="r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            s_id, t_id, rel = r["source_id"], r["target_id"], r["rel_type"]
            if s_id == t_id or s_id not in allowed_ids or t_id not in allowed_ids:
                continue
            if (s_id, t_id, rel) in seen_directed:
                continue
            seen_directed.add((s_id, t_id, rel))
            edges.append((s_id, t_id, rel, r.get("evidence", "")))
            node_map[s_id]["out_degree"] += 1
            node_map[t_id]["in_degree"] += 1

    return nodes, edges


def compute_small_world_metrics(G_und: nx.Graph, n_er_trials: int = 10) -> Dict[str, Any]:
    """Chứng minh Small-World trên GCC + đối chứng 10 mạng ngẫu nhiên Erdős-Rényi G(n, m)."""
    if G_und.number_of_nodes() == 0:
        return {}
    comps = sorted(nx.connected_components(G_und), key=len, reverse=True)
    gcc_nodes = list(comps[0])
    G_gcc = G_und.subgraph(gcc_nodes).copy()
    n_gcc = G_gcc.number_of_nodes()
    m_gcc = G_gcc.number_of_edges()

    # Chuyển GCC sang ma trận thưa để tính chính xác tất cả cặp khoảng cách ngắn nhất trong < 0.5s
    idx_map = {nid: i for i, nid in enumerate(gcc_nodes)}
    rows, cols = [], []
    for u, v in G_gcc.edges():
        iu, iv = idx_map[u], idx_map[v]
        rows.extend((iu, iv))
        cols.extend((iv, iu))
    adj_gcc = csr_matrix((np.ones(len(rows), dtype=float), (rows, cols)), shape=(n_gcc, n_gcc))
    dist_mat = shortest_path(adj_gcc, directed=False, unweighted=True)
    triu_r, triu_c = np.triu_indices(n_gcc, k=1)
    pair_dists = dist_mat[triu_r, triu_c]
    pair_dists = pair_dists[~np.isinf(pair_dists)].astype(int)

    L_emp = float(np.mean(pair_dists))
    std_L = float(np.std(pair_dists))
    D_emp = int(np.max(pair_dists))

    # Phân bố khoảng cách theo số bước 1..6, 7+
    max_hop_bucket = max(7, D_emp)
    hop_counts = Counter(int(d) for d in pair_dists)
    total_pairs = len(pair_dists)
    hop_distribution = []
    within_6 = 0
    within_4 = 0
    for h in range(1, min(D_emp + 1, 7)):
        c = hop_counts.get(h, 0)
        within_6 += c
        if h <= 4:
            within_4 += c
        hop_distribution.append({
            "hop": str(h),
            "pairs": int(c),
            "pct": round(c / total_pairs * 100.0, 2),
        })
    plus7 = sum(c for d, c in hop_counts.items() if d >= 7)
    if plus7 > 0:
        hop_distribution.append({
            "hop": "7+",
            "pairs": int(plus7),
            "pct": round(plus7 / total_pairs * 100.0, 2),
        })

    C_emp = float(nx.average_clustering(G_gcc))
    transitivity = float(nx.transitivity(G_gcc))

    # Đối chứng 10 mạng ngẫu nhiên Erdős-Rényi G(n_gcc, m_gcc)
    l_rand_list: List[float] = []
    c_rand_list: List[float] = []
    for t in range(n_er_trials):
        G_er = nx.gnm_random_graph(n_gcc, m_gcc, seed=42 + t)
        c_rand_list.append(float(nx.average_clustering(G_er)))
        er_gcc_nodes = list(max(nx.connected_components(G_er), key=len))
        G_er_gcc = G_er.subgraph(er_gcc_nodes)
        er_map = {nid: idx for idx, nid in enumerate(er_gcc_nodes)}
        er_r, er_c = [], []
        for u, v in G_er_gcc.edges():
            iu, iv = er_map[u], er_map[v]
            er_r.extend((iu, iv))
            er_c.extend((iv, iu))
        adj_er = csr_matrix((np.ones(len(er_r), dtype=float), (er_r, er_c)), shape=(len(er_gcc_nodes), len(er_gcc_nodes)))
        d_er = shortest_path(adj_er, directed=False, unweighted=True)
        ur, uc = np.triu_indices(len(er_gcc_nodes), k=1)
        pd_er = d_er[ur, uc]
        pd_er = pd_er[~np.isinf(pd_er)]
        l_rand_list.append(float(np.mean(pd_er)))

    L_rand = float(np.mean(l_rand_list))
    L_rand_std = float(np.std(l_rand_list))
    C_rand = float(np.mean(c_rand_list))
    C_rand_std = float(np.std(c_rand_list))

    avg_k_gcc = 2.0 * m_gcc / n_gcc
    L_analytic = math.log(n_gcc) / math.log(avg_k_gcc) if avg_k_gcc > 1 else 0.0
    C_analytic = avg_k_gcc / n_gcc

    gamma_ratio = C_emp / C_rand if C_rand > 0 else 0.0
    lambda_ratio = L_emp / L_rand if L_rand > 0 else 0.0
    sigma = (gamma_ratio / lambda_ratio) if lambda_ratio > 0 else 0.0

    return {
        "gcc_nodes": n_gcc,
        "gcc_edges": m_gcc,
        "gcc_pct_of_graph": round(n_gcc / G_und.number_of_nodes() * 100.0, 2),
        "avg_degree_gcc": round(avg_k_gcc, 3),
        "total_shortest_path_pairs": total_pairs,
        "avg_shortest_path_length_L": round(L_emp, 4),
        "std_shortest_path": round(std_L, 4),
        "diameter_D": D_emp,
        "pct_within_4_hops": round(within_4 / total_pairs * 100.0, 2),
        "pct_within_6_hops": round(within_6 / total_pairs * 100.0, 2),
        "hop_distribution": hop_distribution,
        "avg_clustering_C": round(C_emp, 4),
        "transitivity": round(transitivity, 4),
        "er_trials": n_er_trials,
        "L_rand_mean": round(L_rand, 4),
        "L_rand_std": round(L_rand_std, 4),
        "C_rand_mean": round(C_rand, 6),
        "C_rand_std": round(C_rand_std, 6),
        "L_analytic_er": round(L_analytic, 4),
        "C_analytic_er": round(C_analytic, 6),
        "C_over_C_rand": round(gamma_ratio, 2),
        "L_over_L_rand": round(lambda_ratio, 4),
        "small_world_sigma": round(sigma, 2),
        "is_small_world": bool(sigma > 1.0 and lambda_ratio < 2.0 and gamma_ratio > 2.0),
    }


def _pagerank_vec(adj_directed: csr_matrix, damping: float = 0.85) -> np.ndarray:
    N = adj_directed.shape[0]
    out_sums = np.array(adj_directed.sum(axis=1)).flatten()
    dangling = out_sums == 0
    out_safe = np.where(out_sums == 0, 1.0, out_sums)
    M = adj_directed.multiply(1.0 / out_safe[:, None]).T.tocsr()
    pr = np.ones(N) / N
    for _ in range(80):
        pr_next = damping * (M.dot(pr) + np.sum(pr[dangling]) / N) + (1.0 - damping) / N
        if np.allclose(pr, pr_next, atol=1e-8):
            pr = pr_next
            break
        pr = pr_next
    return pr


def run_sna_on_graph(
    nodes: List[Dict[str, Any]],
    edges: List[Tuple[str, str, str, str]],
    include_er_small_world: bool = True,
) -> Dict[str, Any]:
    """Chạy đầy đủ bộ thuật toán SNA (Small-World, Ranking 5 độ đo, Louvain/Greedy + k-Core/Brokers)."""
    N = len(nodes)
    E = len(edges)
    id_to_idx = {n["id"]: i for i, n in enumerate(nodes)}
    idx_to_id = {i: n["id"] for i, n in enumerate(nodes)}
    id_to_node = {n["id"]: n for n in nodes}

    rows = [id_to_idx[s] for s, _, _, _ in edges]
    cols = [id_to_idx[t] for _, t, _, _ in edges]
    adj_dir = csr_matrix((np.ones(E, dtype=float), (rows, cols)), shape=(N, N))

    G_und = nx.Graph()
    for n in nodes:
        G_und.add_node(n["id"])
    for s, t, _, _ in edges:
        G_und.add_edge(s, t)

    # 1. Topology cơ bản
    n_wcc, labels_wcc = connected_components(adj_dir, directed=True, connection="weak")
    n_scc, labels_scc = connected_components(adj_dir, directed=True, connection="strong")
    largest_wcc = Counter(labels_wcc).most_common(1)[0][1]
    largest_scc = Counter(labels_scc).most_common(1)[0][1]
    edges_set = {(s, t) for s, t, _, _ in edges}
    reciprocal = sum(1 for (s, t) in edges_set if (t, s) in edges_set)
    isolated = sum(1 for n in nodes if G_und.degree(n["id"]) == 0)

    # 2. Small-World Proof
    small_world = compute_small_world_metrics(G_und, n_er_trials=10 if include_er_small_world else 3)

    # 3. Node Ranking (PageRank, HITS, Betweenness, Closeness, Eigenvector)
    pr_85 = _pagerank_vec(adj_dir, 0.85)
    pr_75 = _pagerank_vec(adj_dir, 0.75)
    pr_90 = _pagerank_vec(adj_dir, 0.90)

    h = np.ones(N)
    a = np.ones(N)
    adj_t = adj_dir.T.tocsr()
    for _ in range(35):
        a = adj_t.dot(h)
        na = np.linalg.norm(a)
        if na > 0:
            a /= na
        h = adj_dir.dot(a)
        nh = np.linalg.norm(h)
        if nh > 0:
            h /= nh

    betw = nx.betweenness_centrality(G_und, k=min(400, N), seed=42)

    adj_und_csr = adj_dir + adj_dir.T
    adj_und_csr.data = np.ones_like(adj_und_csr.data)
    dist_mat = shortest_path(adj_und_csr, directed=False, unweighted=True)
    reach_mask = (dist_mat > 0) & (~np.isinf(dist_mat))
    reach_cnt = np.sum(reach_mask, axis=1)
    tot_dist = np.sum(np.where(reach_mask, dist_mat, 0), axis=1)
    closeness = {}
    for i in range(N):
        rc = reach_cnt[i]
        td = tot_dist[i]
        closeness[idx_to_id[i]] = float((rc / (N - 1)) * (rc / td)) if (rc > 0 and td > 0 and N > 1) else 0.0

    # Eigenvector centrality trên GCC vô hướng
    gcc_nodes = max(nx.connected_components(G_und), key=len)
    G_gcc = G_und.subgraph(gcc_nodes)
    eigen_gcc = nx.eigenvector_centrality_numpy(G_gcc)
    eigenvector = {nid: float(eigen_gcc.get(nid, 0.0)) for nid in id_to_node}

    # Gán độ đo vào nodes
    for i, n in enumerate(nodes):
        nid = n["id"]
        n["pagerank"] = float(pr_85[i])
        n["pagerank_75"] = float(pr_75[i])
        n["pagerank_90"] = float(pr_90[i])
        n["authority"] = float(a[i])
        n["hub"] = float(h[i])
        n["betweenness"] = float(betw.get(nid, 0.0))
        n["closeness"] = float(closeness.get(nid, 0.0))
        n["eigenvector"] = float(eigenvector.get(nid, 0.0))
        n["total_degree"] = n["in_degree"] + n["out_degree"]

    # Tương quan Spearman giữa các độ đo xếp hạng trên tập Person
    persons = [n for n in nodes if n["label"] == "Person"]
    metric_keys = ["in_degree", "pagerank", "betweenness", "closeness", "eigenvector"]
    metric_names = ["In-Degree", "PageRank", "Betweenness", "Closeness", "Eigenvector"]
    spearman_matrix: Dict[str, Dict[str, float]] = {m1: {} for m1 in metric_names}
    for m1, k1 in zip(metric_names, metric_keys):
        v1 = [p[k1] for p in persons]
        for m2, k2 in zip(metric_names, metric_keys):
            v2 = [p[k2] for p in persons]
            rho, _ = spearmanr(v1, v2)
            spearman_matrix[m1][m2] = round(float(rho), 4)

    pr_sens_75_85 = round(float(spearmanr([p["pagerank_75"] for p in persons], [p["pagerank"] for p in persons])[0]), 4)
    pr_sens_90_85 = round(float(spearmanr([p["pagerank_90"] for p in persons], [p["pagerank"] for p in persons])[0]), 4)

    # 4. Community Detection (Louvain vs Greedy Modularity)
    louvain_part = community_louvain.best_partition(G_und, random_state=42)
    louvain_q = float(community_louvain.modularity(louvain_part, G_und))

    # Greedy modularity trên phần tử có liên kết (không tính nút cô lập)
    G_conn = G_und.subgraph([nid for nid in G_und.nodes() if G_und.degree(nid) > 0]).copy()
    greedy_comms = list(nx.algorithms.community.greedy_modularity_communities(G_conn))
    greedy_q = float(nx.algorithms.community.modularity(G_conn, greedy_comms)) if G_conn.number_of_edges() > 0 else 0.0

    # k-Core Decomposition
    core_nums = nx.core_number(G_und)
    k_max = max(core_nums.values()) if core_nums else 0
    k_shell_counts = Counter(core_nums.values())
    k_shell_dist = [{"k": k, "nodes": int(k_shell_counts[k])} for k in sorted(k_shell_counts.keys())]

    for n in nodes:
        n["community"] = int(louvain_part.get(n["id"], -1))
        n["k_core"] = int(core_nums.get(n["id"], 0))

    # Gán nhãn ngữ nghĩa tự động & thống kê Top 6 cộng đồng Louvain
    comm_groups: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for n in nodes:
        if G_und.degree(n["id"]) > 0:
            comm_groups[n["community"]].append(n)

    top_communities = []
    for rank, (cid, members) in enumerate(sorted(comm_groups.items(), key=lambda x: -len(x[1]))[:6], 1):
        mem_persons = sorted([m for m in members if m["label"] == "Person"], key=lambda x: -x["pagerank"])
        mem_orgs = sorted([m for m in members if m["label"] == "Organization"], key=lambda x: -x["total_degree"])
        news_cnt = sum(m["news_mentions"] for m in members)
        sent_weighted = [m["avg_sentiment"] for m in members if m["news_mentions"] > 0]
        avg_sent = round(float(np.mean(sent_weighted)), 4) if sent_weighted else 0.0
        topics_agg = Counter()
        for m in members:
            for tp in (m.get("topics") or "").split(";"):
                if tp.strip():
                    topics_agg[tp.strip()] += 1
        top_communities.append({
            "community_id": int(cid),
            "size": len(members),
            "pct_of_graph": round(len(members) / N * 100.0, 2),
            "person_count": len(mem_persons),
            "artwork_count": sum(1 for m in members if m["label"] == "Artwork"),
            "org_count": len(mem_orgs),
            "top_nuclei": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "pagerank": round(p["pagerank"], 6),
                    "in_degree": p["in_degree"],
                    "k_core": p["k_core"],
                    "news_mentions": p["news_mentions"],
                }
                for p in mem_persons[:5]
            ],
            "top_orgs": [o["name"] for o in mem_orgs[:3]],
            "news_mentions": int(news_cnt),
            "avg_sentiment": avg_sent,
            "top_topics": [t for t, _ in topics_agg.most_common(3)],
        })

    # Hạt nhân k_max-core và tầng lõi (k >= k_max - 2)
    max_core_members = sorted(
        [n for n in nodes if n["k_core"] == k_max],
        key=lambda x: (-x["pagerank"], -x["total_degree"]),
    )
    inner_core_count = sum(1 for n in nodes if n["k_core"] >= max(1, k_max - 2))

    # Cầu nối liên cộng đồng (Inter-community Brokers) bằng Participation Coefficient P_i + Betweenness
    brokers = []
    for p in persons:
        nid = p["id"]
        nbrs = list(G_und.neighbors(nid))
        k_i = len(nbrs)
        if k_i < 12:
            continue
        c_counts = Counter(louvain_part[nb] for nb in nbrs)
        p_coeff = 1.0 - sum((c_cnt / k_i) ** 2 for c_cnt in c_counts.values())
        broker_score = p["betweenness"] * (0.4 + p_coeff)
        brokers.append({
            "id": nid,
            "name": p["name"],
            "community_id": p["community"],
            "degree_undirected": k_i,
            "communities_bridged": len(c_counts),
            "participation_coeff": round(float(p_coeff), 4),
            "betweenness": round(p["betweenness"], 6),
            "broker_score": round(float(broker_score), 6),
            "pagerank": round(p["pagerank"], 6),
        })
    brokers.sort(key=lambda x: -x["broker_score"])

    def _top_list(key: str, limit: int = 20, pool: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        src_pool = pool if pool is not None else persons
        return [
            {
                "rank": idx,
                "id": p["id"],
                "name": p["name"],
                "label": p["label"],
                "roles": p["roles"],
                "community": p["community"],
                "k_core": p["k_core"],
                "in_degree": p["in_degree"],
                "out_degree": p["out_degree"],
                "pagerank": round(p["pagerank"], 6),
                "betweenness": round(p["betweenness"], 6),
                "closeness": round(p["closeness"], 6),
                "eigenvector": round(p["eigenvector"], 6),
                "hub": round(p["hub"], 4),
                "authority": round(p["authority"], 4),
                "news_mentions": p["news_mentions"],
            }
            for idx, p in enumerate(sorted(src_pool, key=lambda x: -x[key])[:limit], 1)
        ]

    return {
        "topology": {
            "nodes": N,
            "edges": E,
            "isolated_nodes": isolated,
            "connected_nodes": N - isolated,
            "density": round(E / (N * (N - 1)) if N > 1 else 0.0, 6),
            "avg_degree": round(E / N if N > 0 else 0.0, 2),
            "reciprocity_pct": round(reciprocal / E * 100.0 if E > 0 else 0.0, 2),
            "wcc_count": int(n_wcc),
            "giant_wcc_size": int(largest_wcc),
            "giant_wcc_pct": round(largest_wcc / N * 100.0, 2),
            "scc_count": int(n_scc),
            "giant_scc_size": int(largest_scc),
            "giant_scc_pct": round(largest_scc / N * 100.0, 2),
        },
        "small_world": small_world,
        "ranking": {
            "pagerank_sensitivity": {
                "spearman_d075_vs_d085": pr_sens_75_85,
                "spearman_d090_vs_d085": pr_sens_90_85,
            },
            "spearman_correlation_matrix": spearman_matrix,
            "top20_pagerank": _top_list("pagerank", 20),
            "top15_in_degree": _top_list("in_degree", 15),
            "top15_betweenness": _top_list("betweenness", 15),
            "top15_closeness": _top_list("closeness", 15),
            "top15_eigenvector": _top_list("eigenvector", 15),
            "top15_hits_authority": _top_list("authority", 15),
            "top15_hits_hub": _top_list("hub", 15),
        },
        "communities_and_cores": {
            "louvain_modularity_q": round(louvain_q, 4),
            "louvain_non_trivial_communities": sum(1 for c in comm_groups.values() if len(c) >= 2),
            "greedy_modularity_q": round(greedy_q, 4),
            "greedy_communities_count": len(greedy_comms),
            "top6_communities": top_communities,
            "k_core_max": int(k_max),
            "k_max_core_size": len(max_core_members),
            "inner_core_threshold": max(1, k_max - 2),
            "inner_core_size": int(inner_core_count),
            "k_shell_distribution": k_shell_dist,
            "k_max_core_nodes": [
                {
                    "id": n["id"],
                    "name": n["name"],
                    "label": n["label"],
                    "community": n["community"],
                    "in_degree": n["in_degree"],
                    "pagerank": round(n["pagerank"], 6),
                }
                for n in max_core_members[:45]
            ],
            "top12_brokers": brokers[:12],
        },
    }


def run_final_sna_pipeline() -> Dict[str, Any]:
    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)

    print("[SNA] Dang tinh toan trên Midterm Core Graph...")
    mid_nodes, mid_edges = _load_graph_subset(MIDTERM_NODES_CSV, MIDTERM_EDGES_CSV, allowed_labels=None)
    mid_res = run_sna_on_graph(mid_nodes, mid_edges, include_er_small_world=True)

    print("[SNA] Dang tinh toan trên Enriched Entity Graph (Person, Artwork, Organization, AwardEvent)...")
    enr_nodes, enr_edges = _load_graph_subset(ENRICHED_NODES_CSV, ENRICHED_EDGES_CSV, allowed_labels=ENTITY_LABELS)
    enr_res = run_sna_on_graph(enr_nodes, enr_edges, include_er_small_world=True)

    # Thống kê thêm Full KG (bao gồm NewsArticle & Topic)
    full_nodes, full_edges = _load_graph_subset(ENRICHED_NODES_CSV, ENRICHED_EDGES_CSV, allowed_labels=None)
    full_summary = {
        "nodes": len(full_nodes),
        "edges": len(full_edges),
        "node_labels": dict(Counter(n["label"] for n in full_nodes)),
        "edge_types": dict(Counter(rel for _, _, rel, _ in full_edges)),
    }

    output = {
        "elapsed_seconds": round(time.time() - t0, 2),
        "midterm_core": mid_res,
        "enriched_entity": enr_res,
        "full_knowledge_graph": full_summary,
    }
    with open(SNA_OUT_JSON, mode="w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    sw = enr_res["small_world"]
    cc = enr_res["communities_and_cores"]
    print(
        f"[SNA] Hoan tat trong {output['elapsed_seconds']}s! "
        f"Small-World (Enriched): L={sw['avg_shortest_path_length_L']} (ER={sw['L_rand_mean']}), "
        f"C={sw['avg_clustering_C']} (ER={sw['C_rand_mean']}), sigma={sw['small_world_sigma']} | "
        f"<=6 hops: {sw['pct_within_6_hops']}%"
    )
    print(
        f"[SNA] Communities: Louvain Q={cc['louvain_modularity_q']} vs Greedy Q={cc['greedy_modularity_q']} | "
        f"k_max={cc['k_core_max']} ({cc['k_max_core_size']} dinh)"
    )
    return output


if __name__ == "__main__":
    run_final_sna_pipeline()
