import hashlib
import html
import re
import time
from datetime import timedelta
from email.utils import parsedate_to_datetime
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from storage import load_blacklist, now_iso, now_utc, parse_iso


AI_TERMS = {
    "ai",
    "artificial intelligence",
    "llm",
    "large language model",
    "model",
    "openai",
    "anthropic",
    "claude",
    "chatgpt",
    "gpt",
    "gemini",
    "deepmind",
    "copilot",
    "agent",
    "agents",
    "machine learning",
}


def fetch_and_process_news(sources, config):
    blacklist = load_blacklist()
    all_items = []
    errors = []

    for source in sources:
        if not source.get("enabled", True):
            continue
        if source.get("name") in blacklist["sources"]:
            continue

        try:
            all_items.extend(_fetch_source(source))
        except Exception as exc:
            errors.append(
                {
                    "source": source.get("name", "Unknown source"),
                    "message": str(exc),
                    "failed_at": now_iso(),
                }
            )

    items = [_normalize_item(item) for item in all_items]
    items = _remove_blacklisted(items, blacklist)
    items = _deduplicate(items)
    items = _group_related(items)
    items = _rank_items(items, sources, config)
    return items, errors


def _fetch_source(source):
    url = source.get("feed_url") or source.get("url")
    if not url:
        return []
    text = _download(url)
    if "<rss" in text.lower() or "<feed" in text.lower():
        return _parse_feed(text, source)
    return _parse_page_links(text, source)


def _download(url):
    request = Request(
        url,
        headers={
            "User-Agent": "TheLatestAiNews/1.0 (+http://localhost:8088)",
            "Accept": "application/rss+xml, application/atom+xml, text/html;q=0.9, */*;q=0.8",
        },
    )
    try:
        with urlopen(request, timeout=4) as response:
            return response.read().decode("utf-8", errors="replace")
    except URLError as exc:
        raise RuntimeError(f"Could not fetch source: {exc}") from exc


def _parse_feed(text, source):
    root = ElementTree.fromstring(text)
    entries = []
    for element in root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry"):
        title = _text(element, "title")
        link = _text(element, "link")
        if not link:
            atom_link = element.find("{http://www.w3.org/2005/Atom}link")
            link = atom_link.get("href", "") if atom_link is not None else ""
        description = _first_text(element, ["description", "summary", "content"])
        published = _first_text(element, ["pubDate", "published", "updated", "dc:date"])
        entries.append(
            {
                "title": title,
                "url": link,
                "source": source.get("name", "Unknown source"),
                "source_url": source.get("url") or source.get("feed_url"),
                "description": _clean_text(description),
                "published_at": _parse_date(published),
            }
        )
    return entries


def _parse_page_links(text, source):
    title_pattern = re.compile(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
    entries = []
    for url, label in title_pattern.findall(text):
        title = _clean_text(label)
        if len(title) < 16:
            continue
        if not _looks_like_ai(title):
            continue
        entries.append(
            {
                "title": title,
                "url": _absolute_url(source.get("url") or source.get("feed_url"), url),
                "source": source.get("name", "Unknown source"),
                "source_url": source.get("url") or source.get("feed_url"),
                "description": title,
                "published_at": now_iso(),
            }
        )
        if len(entries) >= 12:
            break
    return entries


def _text(element, tag):
    child = element.find(tag)
    if child is None:
        child = element.find(f"{{http://www.w3.org/2005/Atom}}{tag}")
    return child.text.strip() if child is not None and child.text else ""


def _first_text(element, tags):
    for tag in tags:
        value = _text(element, tag)
        if value:
            return value
    return ""


def _parse_date(value):
    if not value:
        return now_iso()
    try:
        parsed = parsedate_to_datetime(value)
        return parsed.isoformat()
    except (TypeError, ValueError):
        parsed = parse_iso(value)
        return parsed.isoformat() if parsed else now_iso()


def _normalize_item(item):
    title = _clean_text(item.get("title") or "Untitled AI news")
    description = _clean_text(item.get("description") or title)
    url = item.get("url", "").strip()
    source = item.get("source", "Unknown source").strip()
    published_at = item.get("published_at") or now_iso()
    item_id = hashlib.sha1(f"{source}|{url}|{title}".encode("utf-8")).hexdigest()[:16]
    return {
        "id": item_id,
        "title": title,
        "source": source,
        "source_url": item.get("source_url", ""),
        "url": url,
        "published_at": published_at,
        "collected_at": now_iso(),
        "one_liner": summarize_one_line(title, description),
        "summary": summarize_article(title, description),
        "is_top_story": False,
        "rank_score": 0,
        "related_group": "",
    }


def summarize_one_line(title, description):
    text = description or title
    return _clip(text, 180)


def summarize_article(title, description):
    text = description or title
    sentences = re.split(r"(?<=[.!?])\s+", text)
    useful = [sentence.strip() for sentence in sentences if sentence.strip()]
    if not useful:
        return _clip(title, 300)
    return _clip(" ".join(useful[:3]), 520)


def _remove_blacklisted(items, blacklist):
    kept = []
    for item in items:
        domain = urlparse(item.get("url", "")).netloc
        combined = f"{item.get('title', '')} {item.get('one_liner', '')}".lower()
        if item.get("url") in blacklist["urls"]:
            continue
        if domain in blacklist["domains"]:
            continue
        if any(keyword in combined for keyword in blacklist["keywords"]):
            continue
        kept.append(item)
    return kept


def _deduplicate(items):
    seen = {}
    for item in items:
        key = _topic_key(item["title"])
        if key not in seen:
            seen[key] = item
            seen[key]["mention_count"] = 1
            continue
        seen[key]["mention_count"] += 1
        if item.get("published_at", "") > seen[key].get("published_at", ""):
            seen[key].update({field: item[field] for field in ["title", "url", "source", "published_at", "summary", "one_liner"]})
    return list(seen.values())


def _group_related(items):
    for item in items:
        item["related_group"] = _topic_key(item["title"])
    return items


def _rank_items(items, sources, config):
    trust = {source.get("name"): int(source.get("trust_score", 50)) for source in sources}
    latest_hours = int(config.get("latest_hours", 24))
    top_days = int(config.get("top_story_days", 7))
    latest_cutoff = now_utc() - timedelta(hours=latest_hours)
    top_cutoff = now_utc() - timedelta(days=top_days)

    for item in items:
        published = parse_iso(item.get("published_at")) or now_utc()
        recency_score = max(0, 100 - int((now_utc() - published).total_seconds() // 3600))
        relevance_score = 60 if _looks_like_ai(f"{item['title']} {item['one_liner']}") else 0
        source_score = trust.get(item.get("source"), 50)
        mention_score = int(item.get("mention_count", 1)) * 20
        score = recency_score + relevance_score + source_score + mention_score
        item["rank_score"] = score
        item["is_latest"] = published >= latest_cutoff
        item["is_top_story"] = published >= top_cutoff and score >= 120

    return sorted(items, key=lambda item: (item["rank_score"], item.get("published_at", "")), reverse=True)


def _looks_like_ai(text):
    lowered = text.lower()
    return any(term in lowered for term in AI_TERMS)


def _topic_key(title):
    words = re.findall(r"[a-z0-9]+", title.lower())
    stop_words = {"the", "a", "an", "and", "or", "to", "of", "for", "in", "on", "with", "new", "announces"}
    terms = [word for word in words if word not in stop_words][:8]
    return "-".join(terms) or hashlib.sha1(title.encode("utf-8")).hexdigest()[:10]


def _clean_text(value):
    value = html.unescape(re.sub(r"<[^>]+>", " ", value or ""))
    value = re.sub(r"\s+", " ", value).strip()
    return value


def _clip(value, limit):
    if len(value) <= limit:
        return value
    return value[: limit - 3].rstrip() + "..."


def _absolute_url(base, url):
    if url.startswith("http"):
        return url
    parsed = urlparse(base or "")
    if url.startswith("/"):
        return f"{parsed.scheme}://{parsed.netloc}{url}"
    return f"{parsed.scheme}://{parsed.netloc}/{url}"
