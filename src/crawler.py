"""Free steel news crawler & deduplicator for World Steel Tribune."""

from __future__ import annotations

import hashlib
import html
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from difflib import SequenceMatcher
from typing import Dict, List, Tuple
from urllib.parse import quote_plus

import feedparser
import requests
import yaml
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from src.models import RawArticle
from src.time_window import KST, TimeWindow

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
}


def load_config(config_path: str = "config/sources.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _clean_html(text: str) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(text, "lxml")
    cleaned = soup.get_text(" ", strip=True)
    cleaned = html.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_entry_date(entry) -> datetime | None:
    for key in ("published", "updated", "created"):
        val = entry.get(key)
        if val:
            try:
                dt = date_parser.parse(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=KST)
                return dt.astimezone(KST)
            except Exception:
                continue
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                dt = datetime(*parsed[:6], tzinfo=KST)
                return dt
            except Exception:
                continue
    return None


def _build_google_news_rss_url(query: str, hl: str, gl: str, ceid: str, days: int = 8) -> str:
    q = f"{query} when:{days}d"
    return (
        f"https://news.google.com/rss/search?q={quote_plus(q)}"
        f"&hl={quote_plus(hl)}&gl={quote_plus(gl)}&ceid={quote_plus(ceid)}"
    )


def _match_topics(title: str, summary: str, topics_cfg: dict, category: str) -> List[str]:
    text = f"{title} {summary}".lower()
    matched: List[str] = []
    if category == "demand":
        demand_cfg = topics_cfg["demand"]
        kws = demand_cfg.get("keywords_en", []) + demand_cfg.get("keywords_ko", [])
        if any(kw.lower() in text for kw in kws):
            matched.append(demand_cfg["ko"])
        else:
            matched.append(demand_cfg["ko"])
        return matched

    for topic in topics_cfg["core"]:
        kws = topic.get("keywords_en", []) + topic.get("keywords_ko", [])
        if any(kw.lower() in text for kw in kws):
            matched.append(topic["ko"])

    return matched


def _fetch_rss(url: str, timeout: int = 12) -> List[dict]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        return list(parsed.entries)
    except Exception as exc:
        logger.debug("RSS fetch failed for %s: %s", url, exc)
        return []


def _extract_source_name(entry, fallback_name: str) -> str:
    src = entry.get("source")
    if isinstance(src, dict) and src.get("title"):
        return str(src["title"]).strip()
    title = entry.get("title", "")
    if " - " in title:
        return title.rsplit(" - ", 1)[-1].strip()
    return fallback_name


def _clean_title(title: str) -> str:
    t = _clean_html(title)
    # Remove trailing " - Source Name" added by Google News RSS
    if " - " in t:
        parts = t.rsplit(" - ", 1)
        if len(parts[1]) <= 45:
            return parts[0].strip()
    return t


def _normalize_for_dedup(title: str) -> str:
    return re.sub(r"[^0-9a-zA-Z가-힣\u3040-\u30ff\u4e00-\u9fff]+", " ", title.lower()).strip()


def deduplicate_articles(articles: List[RawArticle], threshold: float = 0.72) -> List[RawArticle]:
    """Deduplicate by URL and fuzzy title similarity, keeping the richest record."""
    seen_urls: set[str] = set()
    kept: List[RawArticle] = []
    norm_titles: List[str] = []

    # Sort newest first
    sorted_arts = sorted(articles, key=lambda a: a.published_kst, reverse=True)

    for art in sorted_arts:
        url_key = art.url.split("?")[0].rstrip("/").lower()
        if url_key in seen_urls:
            continue

        norm_t = _normalize_for_dedup(art.title)
        is_dup = False
        for existing_t in norm_titles:
            if SequenceMatcher(None, norm_t, existing_t).ratio() >= threshold:
                is_dup = True
                break
        if is_dup:
            continue

        seen_urls.add(url_key)
        norm_titles.append(norm_t)
        kept.append(art)

    return kept


def _fetch_body_excerpt(url: str, timeout: int = 6) -> str:
    """Best-effort extraction of first ~800 chars from non-paywalled article."""
    if "news.google.com" in url:
        try:
            from googlenewsdecoder import new_decoderv1

            decoded = new_decoderv1(url, interval=0.2)
            if decoded.get("status") and decoded.get("decoded_url"):
                url = decoded["decoded_url"]
        except Exception:
            return ""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", ""):
            return ""
        soup = BeautifulSoup(resp.content, "lxml")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        paragraphs = [
            p.get_text(" ", strip=True)
            for p in soup.find_all("p")
            if len(p.get_text(" ", strip=True)) >= 40
        ]
        excerpt = " ".join(paragraphs[:6])
        return excerpt[:900]
    except Exception:
        return ""


def crawl_country(
    country_cfg: dict,
    topics_cfg: dict,
    window: TimeWindow,
    fetch_bodies: bool = False,
    max_per_country: int = 25,
) -> Tuple[str, List[RawArticle]]:
    """Crawl free steel news + demand industry news for a single country."""
    code = country_cfg["code"]
    name_ko = country_cfg["name_ko"]
    hl = country_cfg.get("google_news_hl", "en")
    gl = country_cfg.get("google_news_gl", "US")
    ceid = country_cfg.get("google_news_ceid", "US:en")
    days_span = max(8, (window.end_kst - window.start_kst).days + 2)

    collected: List[RawArticle] = []

    def _add_entries(entries: List[dict], fallback_source: str, category: str) -> None:
        for entry in entries:
            pub_dt = _parse_entry_date(entry)
            if pub_dt is None:
                continue
            if pub_dt < window.start_kst or pub_dt > window.end_kst:
                continue

            raw_title = entry.get("title", "")
            title = _clean_title(raw_title)
            if not title:
                continue
            url = entry.get("link", "").strip()
            if not url:
                continue

            summary_raw = _clean_html(entry.get("summary", "") or entry.get("description", ""))
            source = _extract_source_name(entry, fallback_source)
            matched = _match_topics(title, summary_raw, topics_cfg, category)

            art_id = hashlib.md5(f"{code}:{url}:{title}".encode("utf-8")).hexdigest()[:12]
            collected.append(
                RawArticle(
                    id=art_id,
                    country_code=code,
                    country_name_ko=name_ko,
                    title=title,
                    url=url,
                    source=source,
                    published_kst=pub_dt.isoformat(timespec="seconds"),
                    summary_raw=summary_raw[:600],
                    category=category,
                    matched_topics=matched,
                )
            )

    # 1) Direct RSS feeds from free sites
    for site in country_cfg.get("free_sites", []):
        for rss_url in site.get("rss_urls", []):
            entries = _fetch_rss(rss_url)
            _add_entries(entries, fallback_source=site["name"], category="core")

    # 2) Site-scoped & topic-scoped Google News RSS (core topics)
    for query in country_cfg.get("search_queries", []):
        gnews_url = _build_google_news_rss_url(query, hl=hl, gl=gl, ceid=ceid, days=days_span)
        entries = _fetch_rss(gnews_url)
        _add_entries(entries, fallback_source=f"{name_ko} Steel News", category="core")

    # 3) Demand industry Google News RSS
    for query in country_cfg.get("demand_queries", []):
        gnews_url = _build_google_news_rss_url(query, hl=hl, gl=gl, ceid=ceid, days=days_span)
        entries = _fetch_rss(gnews_url)
        _add_entries(entries, fallback_source=f"{name_ko} Demand Industry", category="demand")

    deduped = deduplicate_articles(collected)

    # Separate core and demand, cap counts so each agent gets balanced inputs
    core_list = [a for a in deduped if a.category == "core"]
    demand_list = [a for a in deduped if a.category == "demand"]

    # Prioritize core articles that explicitly matched one of the 8 topics
    core_list.sort(
        key=lambda a: (len(a.matched_topics) > 0, len(a.matched_topics), a.published_kst),
        reverse=True,
    )
    selected = core_list[: max_per_country - 5] + demand_list[:5]

    if fetch_bodies:
        for art in selected[:12]:
            art.body_excerpt = _fetch_body_excerpt(art.url)

    logger.info(
        "[%s] %s: raw=%d, deduped=%d, selected=%d (core=%d, demand=%d)",
        code,
        name_ko,
        len(collected),
        len(deduped),
        len(selected),
        sum(1 for a in selected if a.category == "core"),
        sum(1 for a in selected if a.category == "demand"),
    )
    return code, selected


def crawl_all_countries(
    config: dict,
    window: TimeWindow,
    fetch_bodies: bool = False,
    max_workers: int = 6,
) -> Dict[str, List[RawArticle]]:
    """Crawl all 12 countries in parallel."""
    topics_cfg = config["topics"]
    results: Dict[str, List[RawArticle]] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(crawl_country, c, topics_cfg, window, fetch_bodies): c["code"]
            for c in config["countries"]
        }
        for future in as_completed(futures):
            code = futures[future]
            try:
                c_code, articles = future.result()
                results[c_code] = articles
            except Exception as exc:
                logger.error("Failed crawling %s: %s", code, exc)
                results[code] = []

    return results
