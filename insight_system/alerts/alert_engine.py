from __future__ import annotations

from insight_system.models.alert import Alert
from insight_system.models.event import Event
from insight_system.models.source import Source
from insight_system.localization import localize_title, localize_topic


class AlertEngine:
    def __init__(
        self,
        high_score_threshold: float = 85,
        tracked_topics: set[str] | None = None,
        tracked_topic_score_threshold: float = 70,
        topic_spike_change_rate: float = 0.5,
        source_failure_threshold: int = 5,
    ) -> None:
        self.high_score_threshold = high_score_threshold
        self.tracked_topics = tracked_topics or {"Coding Agent", "AI Testing", "AI DevOps"}
        self.tracked_topic_score_threshold = tracked_topic_score_threshold
        self.topic_spike_change_rate = topic_spike_change_rate
        self.source_failure_threshold = source_failure_threshold

    def evaluate_event(self, event: Event) -> list[Alert]:
        alerts: list[Alert] = []
        title = localize_title(event.title)
        if event.total_score >= self.high_score_threshold or event.grade == "S":
            alerts.append(Alert("high_score_event", f"S 级事件：{title}", "该事件评分达到必须关注阈值。", "high", event.id))
        if (event.subtopic in self.tracked_topics or event.topic in self.tracked_topics) and event.total_score >= self.tracked_topic_score_threshold:
            alerts.append(Alert("tracked_topic_event", f"重点主题更新：{title}", "重点关注主题出现 A 级以上事件。", "medium", event.id))
        if event.primary_article_id and event.credibility_score >= 85:
            alerts.append(Alert("official_source_update", f"官方来源事件：{title}", "高可信事件可能来自官方或代码仓库来源。", "medium", event.id))
        return alerts

    def evaluate_trends(self, trend_result: dict) -> list[Alert]:
        alerts: list[Alert] = []
        for item in trend_result.get("topic_changes", []):
            if item.get("trend") in {"rising", "new"} and item.get("change_rate", 0) >= self.topic_spike_change_rate:
                topic = localize_topic(item["topic"])
                alerts.append(
                    Alert(
                        "topic_spike",
                        f"主题升温：{topic}",
                        f"{topic} 本周期事件数增长 {item['change_rate']:.0%}。",
                        "medium",
                    )
                )
        return alerts

    def evaluate_source_health(self, source: Source) -> list[Alert]:
        if source.failure_count >= self.source_failure_threshold or source.health_status == "failed":
            return [Alert("source_failure", f"来源失败：{source.name}", source.last_error or "来源连续抓取失败。", "high")]
        return []
