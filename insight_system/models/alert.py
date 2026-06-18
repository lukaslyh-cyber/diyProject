from __future__ import annotations

from dataclasses import dataclass

from insight_system.models.common import now_iso, stable_id


@dataclass
class Alert:
    alert_type: str
    title: str
    message: str
    severity: str
    event_id: str = ""
    id: str = ""
    status: str = "new"
    created_at: str = ""

    def __post_init__(self) -> None:
        self.created_at = self.created_at or now_iso()
        self.id = self.id or stable_id("alert", self.alert_type, self.event_id, self.title, self.created_at)
