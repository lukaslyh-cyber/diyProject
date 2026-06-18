from __future__ import annotations

import feedparser
import re
import requests
from datetime import datetime, timezone
from src.config import DEFAULT_RSS_FEEDS
from src.sources import NewsItem

SOURCE_FEEDS = DEFAULT_RSS_FEEDS


def fetch(
    days_back: int = 2,
    feeds: list[dict[str, str]] | None = None,
    query_terms: list[str] | None = None,
) -> list[NewsItem]:
    from datetime import timedelta

    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    active_feeds = feeds or SOURCE_FEEDS
    items = []

    for feed_cfg in active_feeds:
        try:
            resp = requests.get(feed_cfg["url"], timeout=20, headers={
                "User-Agent": "Mozilla/5.0 (compatible; AI-Digest/1.0)"
            })
            resp.raise_for_status()
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries:
                published = _parse_date(entry)
                if published and published < cutoff:
                    continue
                title = entry.get("title", "").strip()
                if not title:
                    continue
                # Get description from summary or content
                desc = ""
                if entry.get("summary"):
                    from html import unescape
                    import re
                    desc = re.sub(r'<[^>]+>', '', unescape(entry.get("summary", "")))
                    desc = desc[:500].strip()
                if not _matches_query_terms(f"{title} {desc}", query_terms):
                    continue
                items.append(NewsItem(
                    title=title,
                    url=entry.get("link", ""),
                    description=desc,
                    published_at=published,
                    source_name=feed_cfg["name"],
                ))
        except Exception as e:
            print(f"[RSS] {feed_cfg.get('name', feed_cfg.get('url', 'feed'))} failed: {e}")
            continue

    # Deduplicate by URL
    seen = set()
    deduped = []
    for item in items:
        if item.url and item.url not in seen:
            seen.add(item.url)
            deduped.append(item)

    print(f"[RSS] collected {len(deduped)} items (from {len(items)} raw, {len(active_feeds)} feeds)")
    return deduped


def _parse_date(entry) -> datetime | None:
    from time import mktime
    published = entry.get("published_parsed") or entry.get("updated_parsed")
    if published:
        return datetime.fromtimestamp(mktime(published), tz=timezone.utc)
    return None


def _matches_query_terms(text: str, query_terms: list[str] | None) -> bool:
    terms = _expand_query_terms(query_terms or [])
    if not terms:
        return True
    haystack = text.lower()
    for term in terms:
        if " " in term and term in haystack:
            return True
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack):
            return True
    return False


def _expand_query_terms(query_terms: list[str]) -> list[str]:
    terms = []
    short_terms = {"ai", "llm", "rag", "ide", "mcp", "ci", "cd", "pr"}
    for query in query_terms:
        for part in re.split(r"[,，;；]+", query):
            part = part.strip().lower()
            if not part:
                continue
            terms.append(part)
            for token in part.split():
                if len(token) >= 3 or token in short_terms:
                    terms.append(token)
    return list(dict.fromkeys(terms))
