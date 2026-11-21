"""
final_news_collector.py
Thu thập, lọc miền, chuẩn hóa nội dung, phân tích cảm xúc và phân loại chủ đề
cho tin tức báo chí điện ảnh - sân khấu Việt Nam phục vụ làm giàu đồ thị & Social Listening.
"""

from __future__ import annotations

import csv
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse, urlunparse
import xml.etree.ElementTree as ET

import httpx
from bs4 import BeautifulSoup

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "data")
ENRICHED_DIR = os.path.join(DATA_DIR, "enriched")
NODES_CSV = os.path.join(DATA_DIR, "vietnam_cinema_nodes.csv")
DEFAULT_NEWS_JSON = os.path.join(ENRICHED_DIR, "vietnam_cinema_news.json")

RSS_FEEDS: Dict[str, Tuple[str, str]] = {
    "vnexpress_giaitri": ("VnExpress", "https://vnexpress.net/rss/giai-tri.rss"),
    "tuoitre_giaitri": ("Tuổi Trẻ", "https://tuoitre.vn/rss/giai-tri.rss"),
    "tuoitre_vanhoa": ("Tuổi Trẻ", "https://tuoitre.vn/rss/van-hoa.rss"),
    "thanhnien_giaitri": ("Thanh Niên", "https://thanhnien.vn/rss/giai-tri.rss"),
    "thanhnien_vanhoa": ("Thanh Niên", "https://thanhnien.vn/rss/van-hoa.rss"),
    "dantri_giaitri": ("Dân Trí", "https://dantri.com.vn/rss/giai-tri.rss"),
    "vietnamnet_giaitri": ("VietnamNet", "https://vietnamnet.vn/rss/giai-tri.rss"),
    "tienphong_giaitri": ("Tiền Phong", "https://tienphong.vn/rss/giai-tri-36.rss"),
    "nld_giaitri": ("Người Lao Động", "https://nld.com.vn/rss/giai-tri.rss"),
    "vtv_vanhoa": ("VTV News", "https://vtv.vn/rss/van-hoa-giai-tri.rss"),
}

STRONG_DOMAIN_KEYWORDS = [
    "điện ảnh",
    "diễn viên",
    "đạo diễn",
    "phim truyền hình",
    "phim chiếu rạp",
    "phòng vé",
    "bộ phim",
    "vai diễn",
    "khởi chiếu",
    "công chiếu",
    "trailer",
    "nhà sản xuất phim",
    "hãng phim",
    "trường quay",
    "kịch nói",
    "sân khấu",
    "cải lương",
    "tuồng",
    "chèo",
    "vở kịch",
    "vở diễn",
    "nghệ sĩ nhân dân",
    "nghệ sĩ ưu tú",
    "nsnd",
    "nsưt",
    "cánh diều",
    "bông sen vàng",
    "liên hoan phim",
    "ấn tượng vtv",
    "giải mai vàng",
    "vfc",
    "htv",
    "trấn thành",
    "lý hải",
    "victor vũ",
    "ngô thanh vân",
    "ninh dương lan ngọc",
    "tuấn trần",
    "phương anh đào",
    "thái hòa",
    "hồng đào",
    "quyền linh",
    "xuân bắc",
    "tự long",
    "công lý",
    "doãn quốc đạm",
    "mạnh trường",
    "hồng diễm",
    "lan phương",
    "thanh sơn",
    "khả ngân",
    "việt hương",
    "hoài linh",
    "thu trang",
    "tiến luật",
    "kiều minh tuấn",
    "lâm vỹ dạ",
    "hứa vĩ văn",
    "minh dự",
]

MEDIUM_DOMAIN_KEYWORDS = [
    "phim",
    "rạp chiếu",
    "phát sóng",
    "tập cuối",
    "nghệ sĩ",
    "nhà hát",
    "doanh thu trăm tỷ",
    "trăm tỷ",
    "tác phẩm",
    "kịch bản",
    "biên kịch",
    "quay phim",
    "oscar",
]

NEGATIVE_NOISE_HINTS = [
    "hoa hậu",
    "á hậu",
    "nam vương",
    "miss universe",
    "miss grand",
    "miss world",
    "tuần lễ thời trang",
    "siêu mẫu",
    "sàn diễn thời trang",
    "blackpink",
    "bts",
    "k-pop",
]

POSITIVE_LEXICON: Dict[str, float] = {
    "bùng nổ": 1.4,
    "kỷ lục": 1.3,
    "trăm tỷ": 1.2,
    "thắng lớn": 1.4,
    "cơn sốt": 1.2,
    "gây sốt": 1.2,
    "đoạt giải": 1.5,
    "vinh danh": 1.4,
    "chiến thắng": 1.3,
    "xuất sắc": 1.3,
    "ấn tượng": 1.1,
    "thành công": 1.2,
    "ngợi khen": 1.3,
    "khen ngợi": 1.3,
    "tán dương": 1.3,
    "chinh phục": 1.1,
    "yêu thích": 1.1,
    "ngưỡng mộ": 1.2,
    "tài năng": 1.1,
    "tâm huyết": 1.0,
    "lắng đọng": 1.0,
    "chạm tới cảm xúc": 1.2,
    "cảm động": 1.0,
    "rực rỡ": 1.1,
    "chất lượng": 0.9,
    "hấp dẫn": 1.0,
    "bứt phá": 1.1,
    "tỏa sáng": 1.2,
    "ăn khách": 1.1,
    "triệu view": 1.0,
    "hạnh phúc": 1.0,
    "trân trọng": 0.9,
    "cống hiến": 1.0,
    "đề cử": 0.8,
}

NEGATIVE_LEXICON: Dict[str, float] = {
    "tranh cãi": -1.2,
    "ồn ào": -1.2,
    "bê bối": -1.6,
    "scandal": -1.5,
    "tẩy chay": -1.6,
    "chỉ trích": -1.3,
    "ném đá": -1.4,
    "thất vọng": -1.2,
    "thất bại": -1.3,
    "thảm họa": -1.6,
    "nhạt nhòa": -1.0,
    "lùm xùm": -1.3,
    "phản cảm": -1.4,
    "vi phạm": -1.3,
    "bị phạt": -1.4,
    "cấm chiếu": -1.6,
    "rút khỏi rạp": -1.3,
    "rời rạp": -1.1,
    "lỗ nặng": -1.4,
    "ế ẩm": -1.3,
    "qua đời": -1.1,
    "từ trần": -1.1,
    "vĩnh biệt": -1.1,
    "đột ngột ra đi": -1.2,
    "tai nạn": -1.2,
    "ly hôn": -1.0,
    "chia tay": -0.9,
    "kiện tụng": -1.3,
    "nghi vấn": -0.8,
    "áp lực": -0.7,
    "tụt dốc": -1.2,
    "mờ nhạt": -1.0,
    "sượng sùng": -0.9,
    "kịch bản yếu": -1.2,
}

NEGATION_WORDS = {"không", "chưa", "chẳng", "đừng", "khỏi", "thiếu", "ít"}

TOPIC_RULES: List[Tuple[str, List[str]]] = [
    ("Phim chiếu rạp & Phòng vé", ["chiếu rạp", "phòng vé", "doanh thu", "trăm tỷ", "rạp chiếu", "khởi chiếu", "bán vé", "box office", "công chiếu"]),
    ("Phim truyền hình VTV/VFC", ["phim truyền hình", "vfc", "vtv1", "vtv3", "giờ vàng", "tập cuối", "phát sóng", "htv", "đài truyền hình", "series"]),
    ("Sân khấu & Nghệ thuật truyền thống", ["sân khấu", "kịch nói", "cải lương", "tuồng", "chèo", "nhà hát", "vở diễn", "vở kịch", "nghệ sĩ ưu tú", "nghệ sĩ nhân dân", "idecaf"]),
    ("Giải thưởng & Liên hoan phim", ["giải thưởng", "cánh diều", "bông sen", "liên hoan phim", "mai vàng", "oscar", "cannes", "đề cử", "đoạt giải", "vinh danh", "ấn tượng vtv"]),
    ("Đời tư & Dư luận nghệ sĩ", ["hôn nhân", "kết hôn", "ly hôn", "gia đình", "vợ chồng", "con cái", "lùm xùm", "tranh cãi", "ồn ào", "qua đời", "tang lễ", "từ thiện"]),
    ("Dự án & Hợp tác mới", ["dự án mới", "bấm máy", "khai máy", "tái xuất", "hợp tác", "vai diễn mới", "dàn diễn viên", "casting", "đạo diễn mới", "chuyển thể"]),
]


def normalize_url(url: str) -> str:
    """Chuẩn hóa URL để khử trùng lặp (bỏ query UTM và fragment)."""
    if not url:
        return ""
    p = urlparse(url.strip())
    return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), "", "", ""))


def clean_html_text(raw: str) -> str:
    """Loại bỏ thẻ HTML và thực thể HTML, thu gọn khoảng trắng."""
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    soup = BeautifulSoup(unescaped, "lxml")
    txt = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", txt).strip()


def parse_pubdate_iso(pub_str: str) -> str:
    """Chuyển pubDate RSS sang chuẩn ISO-8601."""
    if not pub_str:
        return datetime.now(timezone.utc).isoformat()
    s = pub_str.strip()
    try:
        dt = email.utils.parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        hh = int(m.group(4) or 0)
        mm = int(m.group(5) or 0)
        try:
            dt = datetime(y, mo, d, hh, mm, tzinfo=timezone.utc)
            return dt.isoformat()
        except Exception:
            pass
    return datetime.now(timezone.utc).isoformat()


def load_known_cinema_entities(nodes_csv: str = NODES_CSV) -> Tuple[Set[str], Set[str]]:
    """Nạp tên nghệ sĩ, tác phẩm, tổ chức nổi bật (>= 2 từ) để khớp bài báo."""
    multi_word_names: Set[str] = set()
    strong_person_names: Set[str] = set()
    if not os.path.exists(nodes_csv):
        return multi_word_names, strong_person_names
    with open(nodes_csv, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = (row.get("name") or "").strip()
            base = re.sub(r"\s*\([^)]*\)\s*", "", name).strip()
            if not base or "#" in base:
                continue
            words = base.split()
            deg = int(row.get("in_degree") or 0) + int(row.get("out_degree") or 0)
            if len(words) >= 2 and len(base) >= 6:
                low = base.lower()
                multi_word_names.add(low)
                if row.get("label") == "Person" and deg >= 4:
                    strong_person_names.add(low)
    return multi_word_names, strong_person_names


def analyze_vietnamese_sentiment(text: str, title: str = "") -> Dict[str, Any]:
    """Phân tích cảm xúc tiếng Việt theo từ điển miền giải trí + xử lý phủ định."""
    def score_segment(seg: str) -> float:
        s = re.sub(r"[^\w\s]", " ", seg.lower())
        tokens = s.split()
        val = 0.0
        n = len(tokens)
        # Xét n-gram 1..3 từ
        for i in range(n):
            prev_neg = any(tokens[j] in NEGATION_WORDS for j in range(max(0, i - 2), i))
            for size in (3, 2, 1):
                if i + size > n:
                    continue
                gram = " ".join(tokens[i : i + size])
                weight = POSITIVE_LEXICON.get(gram)
                if weight is None:
                    weight = NEGATIVE_LEXICON.get(gram)
                if weight is not None:
                    if prev_neg:
                        val -= weight * 0.65
                    else:
                        val += weight
        return val

    raw = score_segment(title) * 2.0 + score_segment(text[:1800])
    norm = max(-1.0, min(1.0, raw / 4.5))
    if norm >= 0.14:
        label = "positive"
    elif norm <= -0.14:
        label = "negative"
    else:
        label = "neutral"
    return {"label": label, "score": round(float(norm), 4)}


def classify_news_topics(text: str) -> List[str]:
    """Phân loại 1-3 chủ đề nổi bật cho bài báo điện ảnh/sân khấu."""
    low = text.lower()
    scored: List[Tuple[int, str]] = []
    for topic, kws in TOPIC_RULES:
        hits = sum(1 for kw in kws if kw in low)
        if hits > 0:
            scored.append((hits, topic))
    scored.sort(key=lambda x: (-x[0], x[1]))
    topics = [t for _, t in scored[:3]]
    if not topics:
        topics = ["Tin tức Điện ảnh & Nghệ sĩ chung"]
    return topics


def is_cinema_relevant(title: str, summary: str, known_persons: Set[str]) -> bool:
    """Kiểm tra bài báo có thực sự liên quan điện ảnh, phim truyền hình, sân khấu, diễn viên, đạo diễn VN."""
    combined = f"{title} {summary}".lower()
    strong_hits = sum(1 for kw in STRONG_DOMAIN_KEYWORDS if kw in combined)
    med_hits = sum(1 for kw in MEDIUM_DOMAIN_KEYWORDS if kw in combined)
    entity_hit = False
    for name in known_persons:
        if len(name) >= 7 and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", combined):
            entity_hit = True
            break

    # Nếu chỉ nhắc hoa hậu / âm nhạc K-pop mà không có dấu hiệu phim ảnh mạnh thì bỏ qua
    noise_hits = sum(1 for kw in NEGATIVE_NOISE_HINTS if kw in combined)
    if noise_hits > 0 and strong_hits == 0 and not entity_hit:
        return False

    return strong_hits >= 1 or entity_hit or med_hits >= 2


def parse_rss_xml(xml_text: str, source_name: str) -> List[Dict[str, str]]:
    """Phân tích XML RSS chuẩn từ các báo Việt Nam."""
    items: List[Dict[str, str]] = []
    if not xml_text or "<item" not in xml_text.lower():
        return items
    try:
        root = ET.fromstring(xml_text)
        xml_items = root.findall(".//item")
        for el in xml_items:
            title = clean_html_text(el.findtext("title") or "")
            link = normalize_url(el.findtext("link") or "")
            desc = clean_html_text(el.findtext("description") or "")
            pub = parse_pubdate_iso(el.findtext("pubDate") or "")
            if title and link:
                items.append({
                    "title": title,
                    "summary": desc,
                    "url": link,
                    "source": source_name,
                    "published_at": pub,
                })
        return items
    except Exception:
        pass

    soup = BeautifulSoup(xml_text, "lxml-xml")
    for el in soup.find_all("item"):
        title = clean_html_text(el.title.get_text() if el.title else "")
        link = normalize_url(el.link.get_text() if el.link else "")
        desc = clean_html_text(el.description.get_text() if el.description else "")
        pub = parse_pubdate_iso(el.pubDate.get_text() if el.pubDate else "")
        if title and link:
            items.append({
                "title": title,
                "summary": desc,
                "url": link,
                "source": source_name,
                "published_at": pub,
            })
    return items


def extract_article_body(html_text: str) -> str:
    """Trích nội dung văn bản sạch từ trang HTML bài báo Việt Nam."""
    if not html_text:
        return ""
    soup = BeautifulSoup(html_text, "lxml")
    for tag in soup(["script", "style", "noscript", "header", "footer", "aside", "figure", "figcaption"]):
        tag.decompose()

    selectors = [
        "article.fck_detail",
        "div.fck_detail",
        "div#main-detail-body",
        "div.detail-content",
        "div.singular-content",
        "div.article__body",
        "div.maincontent",
        "div.entry-content",
        "article",
    ]
    paragraphs: List[str] = []
    for sel in selectors:
        box = soup.select_one(sel)
        if box:
            ps = [p.get_text(" ", strip=True) for p in box.find_all("p")]
            paragraphs = [p for p in ps if len(p) >= 25]
            if len(" ".join(paragraphs)) >= 200:
                break

    if len(" ".join(paragraphs)) < 180:
        ps = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        paragraphs = [p for p in ps if len(p) >= 40][:18]

    full = re.sub(r"\s+", " ", " ".join(paragraphs)).strip()
    return full[:2500]


def fetch_single_article_fulltext(url: str, timeout: float = 8.0) -> str:
    """Tải nội dung toàn văn bài báo."""
    time.sleep(0.06)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
    }
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                return extract_article_body(resp.text)
    except Exception:
        return ""
    return ""


def collect_and_save_news(
    max_fulltext: int = 180,
    output_path: str = DEFAULT_NEWS_JSON,
    existing_cache_path: Optional[str] = DEFAULT_NEWS_JSON,
    timeout_per_feed: float = 10.0,
) -> Dict[str, Any]:
    """Thu thập báo chí Việt Nam từ 10 nguồn RSS, lọc chủ đề điện ảnh và xuất JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    _, strong_persons = load_known_cinema_entities(NODES_CSV)

    # Nạp cache cũ để tránh crawl lại toàn văn các bài đã có
    cached_by_url: Dict[str, Dict[str, Any]] = {}
    if existing_cache_path and os.path.exists(existing_cache_path):
        try:
            with open(existing_cache_path, mode="r", encoding="utf-8") as f:
                old = json.load(f)
            for art in old.get("articles", []):
                u = normalize_url(art.get("url", ""))
                if u:
                    cached_by_url[u] = art
        except Exception:
            pass

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    raw_items: List[Dict[str, str]] = []
    feed_stats: Dict[str, int] = {}

    with httpx.Client(timeout=timeout_per_feed, follow_redirects=True, headers=headers) as client:
        for feed_key, (source_name, feed_url) in RSS_FEEDS.items():
            try:
                resp = client.get(feed_url)
                if resp.status_code == 200:
                    parsed = parse_rss_xml(resp.text, source_name)
                    feed_stats[feed_key] = len(parsed)
                    raw_items.extend(parsed)
                else:
                    feed_stats[feed_key] = 0
            except Exception:
                feed_stats[feed_key] = 0

    # Gộp cả bài cũ trong cache để giữ lịch sử theo dõi khi RSS xoay vòng mới
    seen_urls: Set[str] = set()
    seen_titles: Set[str] = set()
    candidates: List[Dict[str, str]] = []

    def try_add(item: Dict[str, str], check_relevance: bool = True) -> None:
        u = normalize_url(item.get("url", ""))
        t_norm = re.sub(r"\s+", " ", (item.get("title") or "").lower()).strip()
        if not u or not t_norm or u in seen_urls or t_norm in seen_titles:
            return
        if check_relevance and not is_cinema_relevant(item.get("title", ""), item.get("summary", ""), strong_persons):
            return
        seen_urls.add(u)
        seen_titles.add(t_norm)
        candidates.append(item)

    for it in raw_items:
        try_add(it, check_relevance=True)

    for old_art in cached_by_url.values():
        try_add(old_art, check_relevance=True)

    # Sắp xếp mới nhất lên đầu
    candidates.sort(key=lambda x: x.get("published_at", ""), reverse=True)
    selected = candidates[:max_fulltext]

    # Tải full_text cho các bài chưa có full_text
    to_fetch_idx = [
        i for i, it in enumerate(selected)
        if not (it.get("full_text") or (it["url"] in cached_by_url and cached_by_url[it["url"]].get("full_text")))
    ]
    fetched_bodies: Dict[int, str] = {}
    if to_fetch_idx:
        with ThreadPoolExecutor(max_workers=6) as pool:
            fut_map = {pool.submit(fetch_single_article_fulltext, selected[i]["url"]): i for i in to_fetch_idx}
            for fut in as_completed(fut_map):
                idx = fut_map[fut]
                try:
                    fetched_bodies[idx] = fut.result()
                except Exception:
                    fetched_bodies[idx] = ""

    articles: List[Dict[str, Any]] = []
    source_counts: Dict[str, int] = {}
    for i, it in enumerate(selected):
        u = it["url"]
        body = (
            it.get("full_text")
            or cached_by_url.get(u, {}).get("full_text")
            or fetched_bodies.get(i)
            or it.get("summary", "")
        )
        full_content = f"{it['title']}. {it.get('summary', '')} {body}"
        sent = analyze_vietnamese_sentiment(body or it.get("summary", ""), title=it["title"])
        topics = classify_news_topics(full_content)
        aid = "news_" + hashlib.md5(u.encode("utf-8")).hexdigest()[:12]
        src = it.get("source", "Báo chí VN")
        source_counts[src] = source_counts.get(src, 0) + 1
        articles.append({
            "id": aid,
            "title": it["title"],
            "summary": it.get("summary", ""),
            "full_text": body,
            "url": u,
            "source": src,
            "published_at": it.get("published_at", datetime.now(timezone.utc).isoformat()),
            "sentiment_label": sent["label"],
            "sentiment_score": sent["score"],
            "topics": topics,
        })

    payload: Dict[str, Any] = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "total_rss_scanned": len(raw_items),
        "total_cinema_articles": len(articles),
        "feed_stats": feed_stats,
        "source_counts": source_counts,
        "articles": articles,
    }
    with open(output_path, mode="w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[NewsCollector] Da quet {len(raw_items)} tin RSS -> loc & luu {len(articles)} bai dien anh/san khau VN.")
    print(f"[NewsCollector] Phan bo nguon: {source_counts}")
    return payload


if __name__ == "__main__":
    collect_and_save_news(max_fulltext=180)
