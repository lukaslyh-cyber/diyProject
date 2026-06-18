from __future__ import annotations

from dataclasses import dataclass

from insight_system.models.common import now_iso, stable_id


@dataclass
class Topic:
    name: str
    level: int
    id: str = ""
    parent_id: str = ""
    weight: float = 1.0
    description: str = ""
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        stamp = now_iso()
        self.id = self.id or stable_id("topic", self.parent_id, self.name)
        self.created_at = self.created_at or stamp
        self.updated_at = self.updated_at or stamp
