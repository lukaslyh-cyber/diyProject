import json
import tempfile
import unittest
from pathlib import Path

from insight_system.db import Database
from insight_system.deep_dive import DeepDiveService
from insight_system.knowledge_base import KnowledgeSearchService
from insight_system.pipeline import InsightPipeline


class PipelineAndSearchTest(unittest.TestCase):
    def test_mock_pipeline_persists_and_searches(self):
        records = json.loads(Path("insight_system/mock_articles.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "insights.db"
            pipeline = InsightPipeline(db_path)
            result = pipeline.refresh(records)
            pipeline.close()
            self.assertEqual(result.status, "ok")
            self.assertEqual(result.fetched_articles, 3)
            self.assertGreaterEqual(result.new_events, 2)
            self.assertIn("AI for 软件工程技术洞察报告", result.report_markdown)
            db = Database(db_path)
            search = KnowledgeSearchService(db)
            coding_events = search.search_events(topic="Coding Agent")
            self.assertTrue(coding_events)
            reports = search.search_reports(query="软件工程")
            self.assertTrue(reports)
            deep_dive = DeepDiveService(db).generate_deep_dive(coding_events[0].id)
            self.assertIn("专题深挖", deep_dive)
            db.close()


if __name__ == "__main__":
    unittest.main()
