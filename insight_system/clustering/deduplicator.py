from __future__ import annotations

from datetime import datetime

from insight_system.clustering.embedder import cosine_similarity
from insight_system.clustering.url_normalizer import normalize_url
from insight_system.models.article import Article


class Deduplicator:
    def __init__(self, similarity_threshold: float = 0.92, title_time_window_days: int = 2) -> None:
        self.similarity_threshold = similarity_threshold
        self.title_time_window_days = title_time_window_days

    def is_duplicate(self, article: Article, existing_articles: list[Article]) -> tuple[bool, str | None, float]:
        article_url = normalize_url(article.normalized_url or article.url)
        for existing in existing_articles:
            if article_url and article_url == normalize_url(existing.normalized_url or existing.url):
                return True, existing.id, 1.0
            if article.content_hash and article.content_hash == existing.content_hash:
                return True, existing.id, 1.0
            if self._same_title_close_time(article, existing):
                return True, existing.id, 0.96
            similarity = cosine_similarity(article.embedding, existing.embedding)
            same_topic = not article.topic or not existing.topic or article.topic == existing.topic
            if same_topic and similarity >= self.similarity_threshold:
                return True, existing.id, similarity
        return False, None, 0.0

    def _same_title_close_time(self, article: Article, existing: Article) -> bool:
        if article.title.strip().lower() != existing.title.strip().lower():
            return False
        left = _parse_dt(article.published_at)
        right = _parse_dt(existing.published_at)
        if not left or not right:
            return True
        return abs((left - right).days) <= self.title_time_window_days


def _parse_dt(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
