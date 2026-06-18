from __future__ import annotations

from datetime import datetime, timedelta, timezone

from insight_system.clustering.embedder import average_embeddings, cosine_similarity
from insight_system.models.article import Article
from insight_system.models.common import now_iso
from insight_system.models.event import Event


class EventClusterer:
    def __init__(self, similarity_threshold: float = 0.78, time_window_days: int = 7) -> None:
        self.similarity_threshold = similarity_threshold
        self.time_window_days = time_window_days

    def assign_article_to_event(self, article: Article, candidate_events: list[Event]) -> tuple[str, float]:
        best_event_id = ""
        best_similarity = 0.0
        article_time = _parse_dt(article.published_at) or datetime.now(timezone.utc)
        for event in candidate_events:
            event_time = _parse_dt(event.last_seen_at) or article_time
            if abs(article_time - event_time) > timedelta(days=self.time_window_days):
                continue
            similarity = _hybrid_similarity(article, event)
            if similarity > best_similarity:
                best_event_id = event.id
                best_similarity = similarity
        if best_similarity >= self.similarity_threshold:
            return best_event_id, best_similarity
        return "", best_similarity

    def create_event(self, article: Article) -> Event:
        event = Event(
            title=article.title,
            summary=article.summary or article.content[:240],
            topic=article.topic,
            subtopic=article.subtopic,
            first_seen_at=article.published_at or now_iso(),
            last_seen_at=article.published_at or now_iso(),
            main_entities=list(article.entities),
            main_keywords=list(article.keywords),
            center_embedding=list(article.embedding),
            article_count=1,
            source_count=1 if article.source_name else 0,
            primary_article_id=article.id,
        )
        article.event_id = event.id
        return event

    def update_event(self, event: Event, articles: list[Article]) -> Event:
        event.article_count = len(articles)
        event.source_count = len({article.source_name for article in articles if article.source_name})
        event.center_embedding = average_embeddings([article.embedding for article in articles])
        event.last_seen_at = max((article.published_at for article in articles if article.published_at), default=event.last_seen_at)
        event.main_entities = _top_terms([term for article in articles for term in article.entities])
        event.main_keywords = _top_terms([term for article in articles for term in article.keywords])
        event.updated_at = now_iso()
        return event


def _top_terms(values: list[str], limit: int = 8) -> list[str]:
    counts: dict[str, int] = {}
    for value in values:
        key = value.strip()
        if key:
            counts[key] = counts.get(key, 0) + 1
    return [key for key, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]


def _parse_dt(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _hybrid_similarity(article: Article, event: Event) -> float:
    similarity = cosine_similarity(article.embedding, event.center_embedding)
    if article.subtopic and article.subtopic == event.subtopic:
        similarity += 0.15
    article_keywords = {keyword.lower() for keyword in article.keywords}
    event_keywords = {keyword.lower() for keyword in event.main_keywords}
    if article_keywords and event_keywords:
        similarity += 0.2 * (len(article_keywords & event_keywords) / len(article_keywords | event_keywords))
    article_entities = {entity.lower() for entity in article.entities}
    event_entities = {entity.lower() for entity in event.main_entities}
    if article_entities and event_entities:
        similarity += 0.2 * (len(article_entities & event_entities) / len(article_entities | event_entities))
    return min(1.0, similarity)
