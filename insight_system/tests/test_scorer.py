import unittest

from insight_system.evidence import EvidenceBuilder
from insight_system.models import Article, Event
from insight_system.scoring import InsightScorer


class ScorerTest(unittest.TestCase):
    def test_official_multi_source_coding_agent_scores_high(self):
        articles = [
            Article(
                "GitHub Copilot adds coding agent capabilities",
                "https://github.blog/copilot",
                source_name="GitHub Blog",
                source_type="official_blog",
                summary="Copilot works on issues, runs tests and creates pull requests.",
                keywords=["coding agent", "pull request", "test"],
            ),
            Article(
                "Developer tests Copilot coding agent",
                "https://dev.example/copilot",
                source_name="Developer Blog",
                source_type="developer_blog",
                summary="Developer tested coding agent on real issues and PR review.",
                keywords=["coding agent", "pull request"],
            ),
        ]
        event = Event("GitHub Copilot coding agent", topic="AI Coding", subtopic="Coding Agent", summary=articles[0].summary)
        evidence = EvidenceBuilder().build_event_evidence(event, articles)
        scored, _ = InsightScorer().score_event(event, articles, evidence)
        self.assertIn(scored.grade, {"S", "A"})
        self.assertGreater(scored.relevance_score, 70)
        self.assertGreater(scored.credibility_score, 85)

    def test_social_single_source_hype_scores_low(self):
        articles = [
            Article(
                "Shocking secret AI model changes everything",
                "https://social.example/post",
                source_name="Social",
                source_type="social_media",
                summary="A general AI model rumor with no software engineering detail.",
            )
        ]
        event = Event("General AI rumor", topic="General AI Model", subtopic="General AI Model", summary=articles[0].summary)
        evidence = EvidenceBuilder().build_event_evidence(event, articles)
        scored, _ = InsightScorer().score_event(event, articles, evidence)
        self.assertLess(scored.total_score, 55)
        self.assertLess(scored.relevance_score, 50)


if __name__ == "__main__":
    unittest.main()
