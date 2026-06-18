from __future__ import annotations

from dataclasses import dataclass, field

from insight_system.models.common import now_iso, stable_id


@dataclass
class Event:
    title: str
    id: str = ""
    summary: str = ""
    topic: str = ""
    subtopic: str = ""
    first_seen_at: str = ""
    last_seen_at: str = ""
    main_entities: list[str] = field(default_factory=list)
    main_keywords: list[str] = field(default_factory=list)
    center_embedding: list[float] = field(default_factory=list)
    article_count: int = 0
    source_count: int = 0
    primary_article_id: str = ""
    engineering_stage: str = ""
    automation_level: str = ""
    novelty_score: float = 0.0
    credibility_score: float = 0.0
    impact_score: float = 0.0
    relevance_score: float = 0.0
    total_score: float = 0.0
    grade: str = ""
    score_reason: str = ""
    scored_at: str = ""
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        stamp = now_iso()
        self.id = self.id or stable_id("event", self.title, self.first_seen_at or stamp)
        self.first_seen_at = self.first_seen_at or stamp
        self.last_seen_at = self.last_seen_at or self.first_seen_at
        self.created_at = self.created_at or stamp
        self.updated_at = self.updated_at or stamp
