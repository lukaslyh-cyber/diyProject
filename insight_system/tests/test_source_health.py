import unittest

from insight_system.models import Source
from insight_system.sources import SourceHealthMonitor


class SourceHealthTest(unittest.TestCase):
    def test_health_transitions(self):
        monitor = SourceHealthMonitor()
        source = Source("Test", "https://example.com")
        monitor.record_failure(source, "timeout")
        monitor.record_failure(source, "timeout")
        self.assertEqual(source.health_status, "degraded")
        for _ in range(3):
            monitor.record_failure(source, "timeout")
        self.assertEqual(source.health_status, "failed")
        source = Source("Ok", "https://example.com/ok")
        monitor.record_success(source)
        self.assertEqual(source.health_status, "healthy")


if __name__ == "__main__":
    unittest.main()
