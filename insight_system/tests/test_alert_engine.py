import unittest

from insight_system.alerts import AlertEngine
from insight_system.models import Event, Source


class AlertEngineTest(unittest.TestCase):
    def test_event_and_trend_and_source_alerts(self):
        engine = AlertEngine()
        event = Event("Important coding agent", grade="S", total_score=90, subtopic="Coding Agent", credibility_score=90, primary_article_id="a1")
        event_alerts = engine.evaluate_event(event)
        self.assertTrue(any(alert.alert_type == "high_score_event" for alert in event_alerts))
        self.assertTrue(any(alert.alert_type == "official_source_update" for alert in event_alerts))
        trend_alerts = engine.evaluate_trends({"topic_changes": [{"topic": "AI Testing", "trend": "rising", "change_rate": 0.6}]})
        self.assertEqual(trend_alerts[0].alert_type, "topic_spike")
        source = Source("Bad", "https://bad.example", failure_count=5, health_status="failed")
        source_alerts = engine.evaluate_source_health(source)
        self.assertEqual(source_alerts[0].alert_type, "source_failure")


if __name__ == "__main__":
    unittest.main()
