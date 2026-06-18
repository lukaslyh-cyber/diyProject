from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from insight_system.alerts.alert_engine import AlertEngine
from insight_system.clustering import Deduplicator, EventClusterer, MockEmbedder
from insight_system.db import Database
from insight_system.evidence import EvidenceBuilder
from insight_system.ingestion import MockCrawler
from insight_system.knowledge_base import ReportRepository
from insight_system.models import Article, Event, Report, Source
from insight_system.reports import ReportGenerator
from insight_system.scoring import DEFAULT_SOURCE_TRUST, InsightScorer
from insight_system.sources import SourceHealthMonitor
from insight_system.topics import TopicClassifier
from insight_system.trends.trend_analyzer import TrendAnalyzer


@dataclass
class RefreshResult:
    status: str
    fetched_articles: int
    new_articles: int
    new_events: int
    updated_events: int
    alerts: int
    report_id: str
    report_markdown: str


class InsightPipeline:
    def __init__(self, db_path: str | Path = "data/insights.db") -> None:
        self.db = Database(db_path)
        self.crawler = MockCrawler()
        self.embedder = MockEmbedder()
        self.classifier = TopicClassifier()
        self.deduplicator = Deduplicator()
        self.clusterer = EventClusterer()
        self.evidence_builder = EvidenceBuilder()
        self.scorer = InsightScorer()
        self.alert_engine = AlertEngine()
        self.report_generator = ReportGenerator()
        self.source_health = SourceHealthMonitor()
        self.report_repository = ReportRepository(self.db)

    def close(self) -> None:
        self.db.close()

    def refresh(self, records: list[dict]) -> RefreshResult:
        fetched_articles = self.crawler.fetch(records)
        existing_articles = self.db.get_articles()
        processed_articles: list[Article] = []
        events = self.db.get_events()
        event_articles: dict[str, list[Article]] = {event.id: self.db.get_articles_for_event(event.id) for event in events}
        new_articles = 0
        new_events = 0
        updated_events = 0
        sources_by_id: dict[str, Source] = {}
        self.db.execute("DELETE FROM sources")

        for article in fetched_articles:
            self._prepare_article(article)
            source = self._source_from_article(article)
            self.source_health.record_success(source)
            sources_by_id[source.id] = source
            article.source_id = source.id

            duplicate, duplicate_id, similarity = self.deduplicator.is_duplicate(article, existing_articles + processed_articles)
            if duplicate:
                article.is_duplicate = True
                article.dedup_group_id = duplicate_id or ""
                matched = next((item for item in existing_articles + processed_articles if item.id == duplicate_id), None)
                if matched:
                    article.event_id = matched.event_id
                self.db.save_article(article)
                continue

            event_id, event_similarity = self.clusterer.assign_article_to_event(article, events)
            if event_id:
                event = next(item for item in events if item.id == event_id)
                article.event_id = event.id
                event_articles.setdefault(event.id, []).append(article)
                self.clusterer.update_event(event, event_articles[event.id])
                updated_events += 1
                relation = "related"
            else:
                event = self.clusterer.create_event(article)
                events.append(event)
                event_articles[event.id] = [article]
                new_events += 1
                event_similarity = 1.0
                relation = "primary"

            self.db.save_article(article)
            self.db.save_event(event)
            self.db.link_event_article(event.id, article.id, relation, event_similarity, relation == "primary")
            processed_articles.append(article)
            new_articles += 1

        evidence_by_event: dict[str, dict] = {}
        all_alerts = []
        for event in events:
            articles = event_articles.get(event.id, [])
            if not articles:
                continue
            evidence = self.evidence_builder.build_event_evidence(event, articles)
            scored_event, details = self.scorer.score_event(event, articles, evidence)
            evidence_by_event[event.id] = evidence
            self.db.save_event(scored_event)
            for detail in details:
                self.db.save_score_detail(detail)
            for alert in self.alert_engine.evaluate_event(scored_event):
                self.db.save_alert(alert)
                all_alerts.append(alert)

        for source in sources_by_id.values():
            self.db.save_source(source)
            for alert in self.alert_engine.evaluate_source_health(source):
                self.db.save_alert(alert)
                all_alerts.append(alert)

        trend = self._trend(events)
        for alert in self.alert_engine.evaluate_trends(trend):
            self.db.save_alert(alert)
            all_alerts.append(alert)

        report_markdown = self.report_generator.generate(events, evidence_by_event, trend, all_alerts, list(sources_by_id.values()))
        now = datetime.now()
        report = Report(
            title="AI for 软件工程技术洞察报告",
            period_type="weekly",
            period_start=(now - timedelta(days=7)).date().isoformat(),
            period_end=now.date().isoformat(),
            content_markdown=report_markdown,
            summary=trend.get("summary", ""),
            top_events=[event.id for event in sorted(events, key=lambda item: item.total_score, reverse=True)[:5]],
        )
        self.report_repository.save(report)
        return RefreshResult(
            status="ok",
            fetched_articles=len(fetched_articles),
            new_articles=new_articles,
            new_events=new_events,
            updated_events=updated_events,
            alerts=len(all_alerts),
            report_id=report.id,
            report_markdown=report_markdown,
        )

    def _prepare_article(self, article: Article) -> None:
        topic, subtopic, _confidence = self.classifier.classify(article.title, article.summary or article.content, article.keywords, article.entities)
        article.topic = topic
        article.subtopic = subtopic
        text = " ".join([article.title, article.summary, article.content, " ".join(article.keywords), " ".join(article.entities)])
        article.embedding = self.embedder.embed(text)

    def _source_from_article(self, article: Article) -> Source:
        source = Source(
            name=article.source_name or "Unknown",
            url=_site_url(article.url),
            source_type=article.source_type or "unknown",
            trust_score=DEFAULT_SOURCE_TRUST.get(article.source_type or "unknown", 40),
        )
        return source

    def _trend(self, events: list[Event]) -> dict:
        now = datetime.now()
        return TrendAnalyzer(events).compare_periods(now - timedelta(days=7), now + timedelta(days=1), now - timedelta(days=14), now - timedelta(days=7))


def _site_url(url: str) -> str:
    parsed = urlsplit(url)
    if not parsed.scheme or not parsed.netloc:
        return url
    return f"{parsed.scheme}://{parsed.netloc}"
