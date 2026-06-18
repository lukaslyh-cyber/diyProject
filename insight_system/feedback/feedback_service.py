from __future__ import annotations

from insight_system.db.database import Database
from insight_system.models.feedback import UserFeedback


VALID_FEEDBACK = {"useful", "noise", "track", "ignore", "deep_dive"}


class FeedbackService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add_feedback(self, target_type: str, target_id: str, feedback_type: str, note: str | None = None) -> None:
        if feedback_type not in VALID_FEEDBACK:
            raise ValueError(f"unsupported feedback_type: {feedback_type}")
        self.db.save_feedback(UserFeedback(target_type=target_type, target_id=target_id, feedback_type=feedback_type, note=note or ""))

    def get_feedback_summary(self, target_type: str, target_id: str) -> dict:
        feedback = self.db.get_feedback(target_type, target_id)
        counts = {kind: 0 for kind in VALID_FEEDBACK}
        for item in feedback:
            counts[item.feedback_type] = counts.get(item.feedback_type, 0) + 1
        return {
            "target_type": target_type,
            "target_id": target_id,
            "counts": counts,
            "is_tracked": counts.get("track", 0) > 0,
            "is_ignored": counts.get("ignore", 0) > 0,
            "is_noise": counts.get("noise", 0) > 0,
            "is_useful": counts.get("useful", 0) > 0,
        }
