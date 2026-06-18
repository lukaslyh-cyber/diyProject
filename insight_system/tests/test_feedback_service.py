import tempfile
import unittest
from pathlib import Path

from insight_system.db import Database
from insight_system.feedback import FeedbackService


class FeedbackServiceTest(unittest.TestCase):
    def test_feedback_summary_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "test.db")
            service = FeedbackService(db)
            service.add_feedback("event", "event_1", "useful")
            service.add_feedback("event", "event_1", "noise")
            service.add_feedback("event", "event_1", "track")
            service.add_feedback("event", "event_1", "ignore")
            summary = service.get_feedback_summary("event", "event_1")
            self.assertTrue(summary["is_useful"])
            self.assertTrue(summary["is_noise"])
            self.assertTrue(summary["is_tracked"])
            self.assertTrue(summary["is_ignored"])
            db.close()


if __name__ == "__main__":
    unittest.main()
