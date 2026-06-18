from __future__ import annotations

from dataclasses import dataclass, field

from insight_system.models.common import now_iso


@dataclass
class ScoreDetail:
    event_id: str
    dimension: str
    score: float
    signals: dict = field(default_factory=dict)
    reason: str = ""
    created_at: str = ""

    def __post_init__(self) -> None:
        self.created_at = self.created_at or now_iso()
