from __future__ import annotations

from datetime import datetime

from insight_system.models.event import Event


class TrendAnalyzer:
    def __init__(self, events: list[Event] | None = None) -> None:
        self.events = events or []

    def compare_periods(self, current_start, current_end, previous_start, previous_end) -> dict:
        current_start = _to_dt(current_start)
        current_end = _to_dt(current_end)
        previous_start = _to_dt(previous_start)
        previous_end = _to_dt(previous_end)
        current = [event for event in self.events if _in_period(event.first_seen_at, current_start, current_end)]
        previous = [event for event in self.events if _in_period(event.first_seen_at, previous_start, previous_end)]
        current_topics = _topic_counts(current)
        previous_topics = _topic_counts(previous)
        topic_changes = []
        for topic in sorted(set(current_topics) | set(previous_topics)):
            curr = current_topics.get(topic, 0)
            prev = previous_topics.get(topic, 0)
            if prev == 0 and curr > 0:
                trend = "new"
                change_rate = 1.0
            elif prev == 0:
                trend = "stable"
                change_rate = 0.0
            else:
                change_rate = (curr - prev) / prev
                if change_rate >= 0.5:
                    trend = "rising"
                elif change_rate <= -0.3:
                    trend = "falling"
                else:
                    trend = "stable"
            topic_changes.append(
                {
                    "topic": topic,
                    "current_event_count": curr,
                    "previous_event_count": prev,
                    "change_rate": round(change_rate, 2),
                    "trend": trend,
                }
            )
        rising = [item["topic"] for item in topic_changes if item["trend"] in {"rising", "new"}]
        summary = "、".join(rising[:3]) + " 升温。" if rising else "本周期主题变化较平稳。"
        return {
            "period": "custom",
            "current": _period_stats(current, current_start, current_end),
            "previous": _period_stats(previous, previous_start, previous_end),
            "topic_changes": topic_changes,
            "summary": summary,
        }


def _period_stats(events: list[Event], start: datetime, end: datetime) -> dict:
    return {
        "start": start.date().isoformat(),
        "end": end.date().isoformat(),
        "event_count": len(events),
        "article_count": sum(event.article_count for event in events),
        "avg_total_score": round(sum(event.total_score for event in events) / len(events), 2) if events else 0,
        "s_or_a_event_count": sum(1 for event in events if event.grade in {"S", "A"}),
        "topic_event_count": _topic_counts(events),
        "topic_score_sum": _topic_scores(events),
    }


def _topic_counts(events: list[Event]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for event in events:
        topic = event.subtopic or event.topic or "Unknown"
        counts[topic] = counts.get(topic, 0) + 1
    return counts


def _topic_scores(events: list[Event]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for event in events:
        topic = event.subtopic or event.topic or "Unknown"
        scores[topic] = round(scores.get(topic, 0) + event.total_score, 2)
    return scores


def _in_period(value: str, start: datetime, end: datetime) -> bool:
    parsed = _to_dt(value)
    return start <= parsed < end


def _to_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
