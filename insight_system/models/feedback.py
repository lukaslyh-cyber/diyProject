from __future__ import annotations

from dataclasses import dataclass

from insight_system.models.common import now_iso


@dataclass
class UserFeedback:
    target_type: str
    target_id: str
    feedback_type: str
    note: str = ""
    id: int | None = None
    created_at: str = ""

    def __post_init__(self) -> None:
        self.created_at = self.created_at or now_iso()
