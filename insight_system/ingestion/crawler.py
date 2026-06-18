from __future__ import annotations

from insight_system.ingestion.cleaner import clean_text
from insight_system.ingestion.metadata_extractor import infer_source_type
from insight_system.models.article import Article


class MockCrawler:
    """Converts local JSON/mock records into Article objects."""

    def fetch(self, records: list[dict]) -> list[Article]:
        articles = []
        for record in records:
            content = clean_text(record.get("content", ""))
            summary = clean_text(record.get("summary", ""))
            source_type = record.get("source_type") or infer_source_type(record.get("source_name", ""), record.get("url", ""))
            articles.append(
                Article(
                    id=record.get("id", ""),
                    title=record.get("title", "Untitled"),
                    url=record.get("url", ""),
                    source_name=record.get("source_name", ""),
                    source_type=source_type,
                    published_at=record.get("published_at", ""),
                    summary=summary,
                    content=content,
                    entities=record.get("entities", []) or [],
                    keywords=record.get("keywords", []) or [],
                )
            )
        return articles
