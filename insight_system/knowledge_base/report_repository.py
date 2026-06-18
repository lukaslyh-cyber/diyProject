from __future__ import annotations

from insight_system.db.database import Database
from insight_system.models.report import Report


class ReportRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def save(self, report: Report) -> None:
        self.db.save_report(report)
