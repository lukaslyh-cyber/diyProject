from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from insight_system.db.migrations import run_migrations
from insight_system.models import Alert, Article, Event, Report, ScoreDetail, Source, UserFeedback
from insight_system.models.common import json_dumps, json_loads, now_iso


class Database:
    def __init__(self, path: str | Path = "data/insights.db") -> None:
        self.path = Path(path)
        if self.path != Path(":memory:"):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(self.path))
        self.connection.row_factory = sqlite3.Row
        run_migrations(self.connection)

    def close(self) -> None:
        self.connection.close()

    def execute(self, sql: str, params: Iterable = ()) -> sqlite3.Cursor:
        cursor = self.connection.execute(sql, tuple(params))
        self.connection.commit()
        return cursor

    def query(self, sql: str, params: Iterable = ()) -> list[sqlite3.Row]:
        return list(self.connection.execute(sql, tuple(params)))

    def save_article(self, article: Article) -> None:
        self.execute(
            """
            INSERT OR REPLACE INTO articles (
                id,title,url,normalized_url,source_id,source_name,source_type,published_at,fetched_at,
                content,summary,content_hash,language,topic,subtopic,entities_json,keywords_json,
                embedding_json,dedup_group_id,event_id,is_duplicate,created_at,updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                article.id,
                article.title,
                article.url,
                article.normalized_url,
                article.source_id,
                article.source_name,
                article.source_type or "unknown",
                article.published_at,
                article.fetched_at,
                article.content,
                article.summary,
                article.content_hash,
                article.language,
                article.topic,
                article.subtopic,
                json_dumps(article.entities),
                json_dumps(article.keywords),
                json_dumps(article.embedding),
                article.dedup_group_id,
                article.event_id,
                int(article.is_duplicate),
                article.created_at,
                article.updated_at,
            ),
        )

    def save_event(self, event: Event) -> None:
        self.execute(
            """
            INSERT OR REPLACE INTO events (
                id,title,summary,topic,subtopic,first_seen_at,last_seen_at,main_entities_json,
                main_keywords_json,center_embedding_json,article_count,source_count,primary_article_id,
                engineering_stage,automation_level,novelty_score,credibility_score,impact_score,
                relevance_score,total_score,grade,score_reason,scored_at,created_at,updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                event.id,
                event.title,
                event.summary,
                event.topic,
                event.subtopic,
                event.first_seen_at,
                event.last_seen_at,
                json_dumps(event.main_entities),
                json_dumps(event.main_keywords),
                json_dumps(event.center_embedding),
                event.article_count,
                event.source_count,
                event.primary_article_id,
                event.engineering_stage,
                event.automation_level,
                event.novelty_score,
                event.credibility_score,
                event.impact_score,
                event.relevance_score,
                event.total_score,
                event.grade,
                event.score_reason,
                event.scored_at,
                event.created_at,
                event.updated_at,
            ),
        )

    def link_event_article(
        self,
        event_id: str,
        article_id: str,
        relation_type: str = "related",
        similarity_score: float = 0.0,
        is_primary_source: bool = False,
    ) -> None:
        self.execute(
            """
            INSERT INTO event_articles (
                event_id, article_id, relation_type, similarity_score, is_primary_source, created_at
            ) VALUES (?,?,?,?,?,?)
            """,
            (event_id, article_id, relation_type, similarity_score, int(is_primary_source), now_iso()),
        )

    def save_source(self, source: Source) -> None:
        self.execute(
            """
            INSERT OR REPLACE INTO sources (
                id,name,url,source_type,trust_score,enabled,fetch_interval_hours,last_fetched_at,
                last_success_at,last_error,success_count,failure_count,avg_fetch_latency_ms,
                health_status,created_at,updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                source.id,
                source.name,
                source.url,
                source.source_type or "unknown",
                source.trust_score,
                int(source.enabled),
                source.fetch_interval_hours,
                source.last_fetched_at,
                source.last_success_at,
                source.last_error,
                source.success_count,
                source.failure_count,
                source.avg_fetch_latency_ms,
                source.health_status,
                source.created_at,
                source.updated_at,
            ),
        )

    def save_score_detail(self, detail: ScoreDetail) -> None:
        self.execute(
            """
            INSERT INTO event_score_details (event_id, dimension, score, signals_json, reason, created_at)
            VALUES (?,?,?,?,?,?)
            """,
            (detail.event_id, detail.dimension, detail.score, json_dumps(detail.signals), detail.reason, detail.created_at),
        )

    def save_feedback(self, feedback: UserFeedback) -> None:
        self.execute(
            """
            INSERT INTO user_feedback (target_type, target_id, feedback_type, note, created_at)
            VALUES (?,?,?,?,?)
            """,
            (feedback.target_type, feedback.target_id, feedback.feedback_type, feedback.note, feedback.created_at),
        )

    def save_report(self, report: Report) -> None:
        self.execute(
            """
            INSERT OR REPLACE INTO reports (
                id,title,period_type,period_start,period_end,content_markdown,summary,top_events_json,created_at
            ) VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                report.id,
                report.title,
                report.period_type,
                report.period_start,
                report.period_end,
                report.content_markdown,
                report.summary,
                json_dumps(report.top_events),
                report.created_at,
            ),
        )

    def save_alert(self, alert: Alert) -> None:
        self.execute(
            """
            INSERT OR REPLACE INTO alerts (id,event_id,alert_type,title,message,severity,status,created_at)
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (alert.id, alert.event_id, alert.alert_type, alert.title, alert.message, alert.severity, alert.status, alert.created_at),
        )

    def get_articles(self) -> list[Article]:
        return [row_to_article(row) for row in self.query("SELECT * FROM articles ORDER BY published_at")]

    def get_events(self) -> list[Event]:
        return [row_to_event(row) for row in self.query("SELECT * FROM events ORDER BY total_score DESC, first_seen_at DESC")]

    def get_event(self, event_id: str) -> Event | None:
        rows = self.query("SELECT * FROM events WHERE id = ?", (event_id,))
        return row_to_event(rows[0]) if rows else None

    def get_articles_for_event(self, event_id: str) -> list[Article]:
        return [
            row_to_article(row)
            for row in self.query(
                """
                SELECT a.* FROM articles a
                JOIN event_articles ea ON ea.article_id = a.id
                WHERE ea.event_id = ?
                ORDER BY ea.is_primary_source DESC, a.published_at
                """,
                (event_id,),
            )
        ]

    def get_feedback(self, target_type: str, target_id: str) -> list[UserFeedback]:
        return [
            UserFeedback(
                id=row["id"],
                target_type=row["target_type"],
                target_id=row["target_id"],
                feedback_type=row["feedback_type"],
                note=row["note"] or "",
                created_at=row["created_at"],
            )
            for row in self.query(
                "SELECT * FROM user_feedback WHERE target_type = ? AND target_id = ?",
                (target_type, target_id),
            )
        ]


def row_to_article(row: sqlite3.Row) -> Article:
    return Article(
        id=row["id"],
        title=row["title"],
        url=row["url"],
        normalized_url=row["normalized_url"],
        source_id=row["source_id"] or "",
        source_name=row["source_name"] or "",
        source_type=row["source_type"] or "unknown",
        published_at=row["published_at"] or "",
        fetched_at=row["fetched_at"],
        content=row["content"] or "",
        summary=row["summary"] or "",
        content_hash=row["content_hash"] or "",
        language=row["language"] or "",
        topic=row["topic"] or "",
        subtopic=row["subtopic"] or "",
        entities=json_loads(row["entities_json"]),
        keywords=json_loads(row["keywords_json"]),
        embedding=json_loads(row["embedding_json"]),
        dedup_group_id=row["dedup_group_id"] or "",
        event_id=row["event_id"] or "",
        is_duplicate=bool(row["is_duplicate"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def row_to_event(row: sqlite3.Row) -> Event:
    return Event(
        id=row["id"],
        title=row["title"],
        summary=row["summary"] or "",
        topic=row["topic"] or "",
        subtopic=row["subtopic"] or "",
        first_seen_at=row["first_seen_at"],
        last_seen_at=row["last_seen_at"],
        main_entities=json_loads(row["main_entities_json"]),
        main_keywords=json_loads(row["main_keywords_json"]),
        center_embedding=json_loads(row["center_embedding_json"]),
        article_count=row["article_count"] or 0,
        source_count=row["source_count"] or 0,
        primary_article_id=row["primary_article_id"] or "",
        engineering_stage=row["engineering_stage"] or "",
        automation_level=row["automation_level"] or "",
        novelty_score=row["novelty_score"] or 0.0,
        credibility_score=row["credibility_score"] or 0.0,
        impact_score=row["impact_score"] or 0.0,
        relevance_score=row["relevance_score"] or 0.0,
        total_score=row["total_score"] or 0.0,
        grade=row["grade"] or "",
        score_reason=row["score_reason"] or "",
        scored_at=row["scored_at"] or "",
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
