from __future__ import annotations

from dataclasses import dataclass

from insight_system.models.common import now_iso, stable_id


@dataclass
class Source:
    name: str
    url: str
    source_type: str = "unknown"
    id: str = ""
    trust_score: float = 50.0
    enabled: bool = True
    fetch_interval_hours: int = 24
    last_fetched_at: str = ""
    last_success_at: str = ""
    last_error: str = ""
    success_count: int = 0
    failure_count: int = 0
    avg_fetch_latency_ms: float = 0.0
    health_status: str = "unknown"
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        stamp = now_iso()
        self.id = self.id or stable_id("source", self.name, self.url)
        self.created_at = self.created_at or stamp
        self.updated_at = self.updated_at or stamp
