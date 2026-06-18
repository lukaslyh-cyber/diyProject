from __future__ import annotations

import time
import requests
from datetime import datetime, timedelta, timezone
from src.config import DEFAULT_SEARCH_QUERIES
from src.sources import NewsItem


TOP_QUERY = "AI OR LLM OR GPT OR Copilot OR programming OR developer"


def fetch(
    days_back: int = 2,
    queries: list[str] | None = None,
    min_points: int = 3,
    top_min_points: int = 20,
    hits_per_query: int = 50,
) -> list[NewsItem]:
    since = datetime.now(timezone.utc) - timedelta(days=days_back)
    since_ts = int(since.timestamp())

    items = []
    active_queries = queries or DEFAULT_SEARCH_QUERIES

    for idx, query in enumerate(active_queries):
        try:
            # Small delay to avoid rate limiting
            if idx > 0:
                time.sleep(1)

            resp = requests.get(
                "https://hn.algolia.com/api/v1/search_by_date",
                params={
                    "query": query,
                    "tags": "story",
                    "numericFilters": f"points>{min_points},created_at_i>={since_ts}",
                    "hitsPerPage": hits_per_query,
                },
                timeout=30,
            )
            resp.raise_for_status()
            for hit in resp.json()["hits"]:
                if hit.get("title") and hit.get("url"):
                    items.append(_parse_hit(hit))
        except requests.RequestException as e:
            print(f"[HackerNews] query '{query[:50]}...' failed: {e}")

    # Also catch high-point AI stories
    try:
        time.sleep(1)
        resp = requests.get(
            "https://hn.algolia.com/api/v1/search_by_date",
            params={
                "query": TOP_QUERY,
                "tags": "story",
                "numericFilters": f"points>{top_min_points},created_at_i>={since_ts}",
                "hitsPerPage": hits_per_query,
            },
            timeout=30,
        )
        resp.raise_for_status()
        for hit in resp.json()["hits"]:
            items.append(_parse_hit(hit))
    except requests.RequestException as e:
        print(f"[HackerNews] top stories failed: {e}")

    # Deduplicate by URL
    seen = set()
    deduped = []
    for item in items:
        if item.url not in seen:
            seen.add(item.url)
            deduped.append(item)

    print(f"[HackerNews] collected {len(deduped)} items")
    return deduped


def _parse_hit(hit: dict) -> NewsItem:
    return NewsItem(
        title=hit["title"],
        url=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
        description=(hit.get("story_text") or "")[:500],
        published_at=datetime.fromtimestamp(hit.get("created_at_i", 0), tz=timezone.utc),
        source_name="Hacker News",
    )
