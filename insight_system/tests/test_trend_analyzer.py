import unittest

from insight_system.models import Event
from insight_system.trends.trend_analyzer import TrendAnalyzer


class TrendAnalyzerTest(unittest.TestCase):
    def test_rising_new_and_falling_trends(self):
        events = [
            Event("cur1", subtopic="AI Testing", first_seen_at="2026-06-12T00:00:00"),
            Event("cur2", subtopic="AI Testing", first_seen_at="2026-06-13T00:00:00"),
            Event("cur3", subtopic="AI Testing", first_seen_at="2026-06-14T00:00:00"),
            Event("prev1", subtopic="AI Testing", first_seen_at="2026-06-05T00:00:00"),
            Event("new1", subtopic="MCP", first_seen_at="2026-06-12T00:00:00"),
            Event("old1", subtopic="AI DevOps", first_seen_at="2026-06-05T00:00:00"),
            Event("old2", subtopic="AI DevOps", first_seen_at="2026-06-06T00:00:00"),
        ]
        result = TrendAnalyzer(events).compare_periods("2026-06-10T00:00:00", "2026-06-17T00:00:00", "2026-06-03T00:00:00", "2026-06-10T00:00:00")
        trends = {item["topic"]: item["trend"] for item in result["topic_changes"]}
        self.assertEqual(trends["AI Testing"], "rising")
        self.assertEqual(trends["MCP"], "new")
        self.assertEqual(trends["AI DevOps"], "falling")


if __name__ == "__main__":
    unittest.main()
