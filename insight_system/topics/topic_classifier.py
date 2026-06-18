from __future__ import annotations

from insight_system.topics.topic_graph import TOPIC_TREE


class TopicClassifier:
    def __init__(self, topic_tree: dict[str, dict[str, list[str]]] | None = None) -> None:
        self.topic_tree = topic_tree or TOPIC_TREE

    def classify(
        self,
        title: str,
        summary: str = "",
        keywords: list[str] | None = None,
        entities: list[str] | None = None,
    ) -> tuple[str, str, float]:
        text = " ".join([title or "", summary or "", " ".join(keywords or []), " ".join(entities or [])]).lower()
        best_topic = "General AI Model"
        best_subtopic = "General AI Model"
        best_score = 0.0
        for topic, subtopics in self.topic_tree.items():
            for subtopic, terms in subtopics.items():
                score = 0.0
                for term in terms:
                    term_l = term.lower()
                    if term_l in text:
                        score += 2.0 if term_l in (title or "").lower() else 1.0
                if subtopic.lower() in text:
                    score += 1.0
                if topic.lower() in text:
                    score += 0.5
                if score > best_score:
                    best_topic = topic
                    best_subtopic = subtopic
                    best_score = score
        confidence = min(1.0, best_score / 4.0) if best_score else 0.2
        return best_topic, best_subtopic, confidence
