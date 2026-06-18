from __future__ import annotations

from datetime import datetime

from insight_system.models.article import Article
from insight_system.models.event import Event


SOURCE_PRIORITY = [
    "official_docs",
    "official_blog",
    "github_release",
    "github_repo",
    "paper",
    "benchmark",
    "developer_blog",
    "tech_media",
    "community",
    "social_media",
    "unknown",
]

OFFICIAL_TYPES = {"official_docs", "official_blog", "github_release", "github_repo"}


class EvidenceBuilder:
    def build_event_evidence(self, event: Event, articles: list[Article]) -> dict:
        if not articles:
            return {
                "event_id": event.id,
                "primary_source": None,
                "supporting_sources": [],
                "evidence_summary": "暂无来源证据。",
                "source_count": 0,
                "has_official_source": False,
                "has_primary_evidence": False,
            }
        ordered = sorted(articles, key=lambda article: (_source_rank(article.source_type), _published(article.published_at)))
        primary = ordered[0]
        supporting = ordered[1:]
        has_official = any((article.source_type or "unknown") in OFFICIAL_TYPES for article in articles)
        source_count = len({article.source_name or article.url for article in articles})
        summary = (
            f"该事件由 {primary.source_name or primary.source_type or '未知来源'} 作为主来源，"
            f"共 {source_count} 个独立来源支持。"
        )
        if has_official:
            summary += " 包含官方或代码仓库来源。"
        return {
            "event_id": event.id,
            "primary_source": _article_ref(primary),
            "supporting_sources": [_article_ref(article) for article in supporting],
            "evidence_summary": summary,
            "source_count": source_count,
            "has_official_source": has_official,
            "has_primary_evidence": True,
        }


def _article_ref(article: Article) -> dict:
    return {
        "article_id": article.id,
        "title": article.title,
        "url": article.url,
        "source_name": article.source_name,
        "source_type": article.source_type or "unknown",
    }


def _source_rank(source_type: str) -> int:
    source_type = source_type or "unknown"
    return SOURCE_PRIORITY.index(source_type) if source_type in SOURCE_PRIORITY else len(SOURCE_PRIORITY)


def _published(value: str) -> datetime:
    if not value:
        return datetime.max
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return datetime.max
