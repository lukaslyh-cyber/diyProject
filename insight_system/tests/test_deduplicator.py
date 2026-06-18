import unittest

from insight_system.clustering import Deduplicator
from insight_system.models import Article


class DeduplicatorTest(unittest.TestCase):
    def test_same_normalized_url_is_duplicate(self):
        existing = Article("A", "https://example.com/a?utm_source=x", content="one")
        incoming = Article("B", "https://example.com/a", content="two")
        duplicate, duplicate_id, score = Deduplicator().is_duplicate(incoming, [existing])
        self.assertTrue(duplicate)
        self.assertEqual(duplicate_id, existing.id)
        self.assertEqual(score, 1.0)

    def test_same_content_hash_is_duplicate(self):
        existing = Article("A", "https://example.com/a", content="same body")
        incoming = Article("B", "https://example.com/b", content="same body")
        duplicate, _, _ = Deduplicator().is_duplicate(incoming, [existing])
        self.assertTrue(duplicate)

    def test_embedding_similarity_is_duplicate(self):
        existing = Article("A", "https://example.com/a", content="a")
        incoming = Article("B", "https://example.com/b", content="b")
        existing.embedding = [1.0, 0.0]
        incoming.embedding = [0.93, 0.0]
        duplicate, _, score = Deduplicator().is_duplicate(incoming, [existing])
        self.assertTrue(duplicate)
        self.assertGreaterEqual(score, 0.92)

    def test_different_topic_does_not_match_on_embedding_only(self):
        existing = Article("A", "https://example.com/a", content="a", topic="AI Testing")
        incoming = Article("B", "https://example.com/b", content="b", topic="AI DevOps")
        existing.embedding = [1.0, 0.0]
        incoming.embedding = [1.0, 0.0]
        duplicate, _, _ = Deduplicator().is_duplicate(incoming, [existing])
        self.assertFalse(duplicate)


if __name__ == "__main__":
    unittest.main()
