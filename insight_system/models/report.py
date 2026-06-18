from __future__ import annotations

from dataclasses import dataclass, field

from insight_system.models.common import now_iso, stable_id


@dataclass
class Report:
    title: str
    period_type: str
    period_start: str
    period_end: str
    content_markdown: str
    id: str = ""
    summary: str = ""
    top_events: list[str] = field(default_factory=list)
    created_at: str = ""

    def __post_init__(self) -> None:
        self.created_at = self.created_at or now_iso()
        self.id = self.id or stable_id("report", self.title, self.period_type, self.period_start, self.period_end)
