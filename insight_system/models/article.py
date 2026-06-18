from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from insight_system.models.common import content_hash, now_iso, stable_id


TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref"}


def _normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlsplit(url.strip())
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    query = urlencode([(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS])
    return urlunsplit((parsed.scheme.lower(), netloc, path, query, ""))


@dataclass
class Article:
    title: str
    url: str
    id: str = ""
    normalized_url: str = ""
    source_id: str = ""
    source_name: str = ""
    source_type: str = "unknown"
    published_at: str = ""
    fetched_at: str = ""
    content: str = ""
    summary: str = ""
    content_hash: str = ""
    language: str = ""
    topic: str = ""
    subtopic: str = ""
    entities: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    embedding: list[float] = field(default_factory=list)
    dedup_group_id: str = ""
    event_id: str = ""
    is_duplicate: bool = False
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        self.normalized_url = self.normalized_url or _normalize_url(self.url)
        text = self.content or self.summary or self.title
        self.content_hash = self.content_hash or content_hash(text)
        self.id = self.id or stable_id("article", self.normalized_url or self.url, self.title)
        self.fetched_at = self.fetched_at or now_iso()
        self.created_at = self.created_at or now_iso()
        self.updated_at = self.updated_at or self.created_at
