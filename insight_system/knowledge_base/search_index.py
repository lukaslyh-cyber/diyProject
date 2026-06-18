from __future__ import annotations

from insight_system.db.database import Database, row_to_event
from insight_system.models.report import Report
from insight_system.models.common import json_loads


class KnowledgeSearchService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def search_events(
        self,
        query: str | None = None,
        topic: str | None = None,
        grade: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 20,
    ) -> list:
        sql = "SELECT * FROM events WHERE 1=1"
        params: list = []
        if query:
            sql += " AND (title LIKE ? OR summary LIKE ?)"
            like = f"%{query}%"
            params.extend([like, like])
        if topic:
            sql += " AND (topic = ? OR subtopic = ?)"
            params.extend([topic, topic])
        if grade:
            sql += " AND grade = ?"
            params.append(grade)
        if start_date:
            sql += " AND first_seen_at >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND first_seen_at <= ?"
            params.append(end_date)
        sql += " ORDER BY total_score DESC LIMIT ?"
        params.append(limit)
        return [row_to_event(row) for row in self.db.query(sql, params)]

    def search_reports(self, query: str | None = None, period_type: str | None = None, limit: int = 10) -> list[Report]:
        sql = "SELECT * FROM reports WHERE 1=1"
        params: list = []
        if query:
            sql += " AND (title LIKE ? OR content_markdown LIKE ?)"
            like = f"%{query}%"
            params.extend([like, like])
        if period_type:
            sql += " AND period_type = ?"
            params.append(period_type)
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        return [
            Report(
                id=row["id"],
                title=row["title"],
                period_type=row["period_type"],
                period_start=row["period_start"],
                period_end=row["period_end"],
                content_markdown=row["content_markdown"],
                summary=row["summary"] or "",
                top_events=json_loads(row["top_events_json"]),
                created_at=row["created_at"],
            )
            for row in self.db.query(sql, params)
        ]
