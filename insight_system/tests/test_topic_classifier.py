import unittest

from insight_system.topics import TopicClassifier


class TopicClassifierTest(unittest.TestCase):
    def test_coding_agent_classification(self):
        topic, subtopic, confidence = TopicClassifier().classify("Coding agent fixes issue and opens PR", "", [], [])
        self.assertEqual(subtopic, "Coding Agent")
        self.assertGreater(confidence, 0.5)

    def test_ai_testing_classification(self):
        topic, subtopic, _ = TopicClassifier().classify("AI test generation creates unit test cases", "", [], [])
        self.assertEqual(topic, "AI Testing")
        self.assertEqual(subtopic, "Unit Test Generation")

    def test_devops_classification(self):
        topic, subtopic, _ = TopicClassifier().classify("Agent diagnoses CI failure and build fix", "", [], [])
        self.assertEqual(topic, "AI DevOps")
        self.assertEqual(subtopic, "CI Failure Analysis")


if __name__ == "__main__":
    unittest.main()
