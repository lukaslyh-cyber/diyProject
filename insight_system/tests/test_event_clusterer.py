import unittest

from insight_system.clustering import EventClusterer
from insight_system.models import Article, Event


class EventClustererTest(unittest.TestCase):
    def test_similar_article_joins_existing_event(self):
        event = Event("Copilot agent", last_seen_at="2026-06-13T00:00:00", center_embedding=[1.0, 0.0])
        article = Article("Copilot agent update", "https://example.com/a", published_at="2026-06-14T00:00:00")
        article.embedding = [1.0, 0.0]
        event_id, score = EventClusterer().assign_article_to_event(article, [event])
        self.assertEqual(event_id, event.id)
        self.assertGreaterEqual(score, 0.78)

    def test_low_similarity_creates_new_event_signal(self):
        event = Event("Testing agent", last_seen_at="2026-06-13T00:00:00", center_embedding=[1.0, 0.0])
        article = Article("CI build fix", "https://example.com/b", published_at="2026-06-14T00:00:00")
        article.embedding = [0.0, 1.0]
        event_id, _ = EventClusterer().assign_article_to_event(article, [event])
        self.assertEqual(event_id, "")

    def test_old_event_outside_window_is_not_matched(self):
        event = Event("Old event", last_seen_at="2026-05-01T00:00:00", center_embedding=[1.0, 0.0])
        article = Article("Same vector", "https://example.com/c", published_at="2026-06-14T00:00:00")
        article.embedding = [1.0, 0.0]
        event_id, _ = EventClusterer().assign_article_to_event(article, [event])
        self.assertEqual(event_id, "")

    def test_center_embedding_updates(self):
        clusterer = EventClusterer()
        event = Event("Event", center_embedding=[1.0, 0.0])
        left = Article("Left", "https://example.com/left")
        right = Article("Right", "https://example.com/right")
        left.embedding = [1.0, 0.0]
        right.embedding = [0.0, 1.0]
        updated = clusterer.update_event(event, [left, right])
        self.assertEqual(updated.article_count, 2)
        self.assertAlmostEqual(updated.center_embedding[0], updated.center_embedding[1])


if __name__ == "__main__":
    unittest.main()
