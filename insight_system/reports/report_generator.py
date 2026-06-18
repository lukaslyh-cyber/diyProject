from __future__ import annotations

from insight_system.evidence.citation_builder import CitationBuilder
from insight_system.localization import (
    localize_alert_title,
    localize_event_summary,
    localize_health,
    localize_report_line,
    localize_source_type,
    localize_stage,
    localize_title,
    localize_topic,
    localize_trend,
)
from insight_system.models.alert import Alert
from insight_system.models.event import Event
from insight_system.models.source import Source


class ReportGenerator:
    def __init__(self) -> None:
        self.citation_builder = CitationBuilder()

    def generate(
        self,
        events: list[Event],
        evidence_by_event: dict[str, dict] | None = None,
        trend_result: dict | None = None,
        alerts: list[Alert] | None = None,
        sources: list[Source] | None = None,
    ) -> str:
        evidence_by_event = evidence_by_event or {}
        trend_result = trend_result or {"summary": "暂无趋势数据。", "topic_changes": []}
        alerts = alerts or []
        sources = sources or []
        visible_events = [event for event in sorted(events, key=lambda item: item.total_score, reverse=True) if event.grade != "D"]
        lines = [
            "# AI for 软件工程技术洞察报告",
            "",
            "## 1. 本期摘要",
            "",
            self._summary(visible_events),
            "",
            "## 2. 重点洞察",
            "",
            "### 2.1 S 级事件",
            "",
            self._event_list([event for event in visible_events if event.grade == "S"]),
            "",
            "### 2.2 A 级事件",
            "",
            self._event_list([event for event in visible_events if event.grade == "A"]),
            "",
            "## 3. 趋势变化",
            "",
            localize_report_line(trend_result.get("summary", "暂无趋势数据。")),
            "",
            self._trend_lines(trend_result),
            "",
            "## 4. 主题分布",
            "",
            self._topic_distribution(visible_events),
            "",
            "## 5. 重点事件卡片",
            "",
        ]
        for event in visible_events:
            lines.append(self._event_card(event, evidence_by_event.get(event.id, {})))
        lines.extend(
            [
                "",
                "## 6. 来源质量概览",
                "",
                self._source_overview(sources),
                "",
                "## 7. 继续跟踪列表",
                "",
                "- 初始版本通过用户 feedback_type=track 记录继续跟踪项。",
                "",
                "## 8. 本期预警",
                "",
                self._alerts(alerts),
                "",
                "## 9. 附录：全部事件与来源",
                "",
                self._appendix(visible_events, evidence_by_event),
            ]
        )
        return "\n".join(lines).strip() + "\n"

    def _summary(self, events: list[Event]) -> str:
        if not events:
            return "本期暂无可报告事件。"
        top = events[0]
        return f"本期共识别 {len(events)} 个事件，最高优先级为 {top.grade} 级：{localize_title(top.title)}。"

    def _event_list(self, events: list[Event]) -> str:
        return "\n".join(f"- {localize_title(event.title)}（{event.total_score}）" for event in events) or "- 暂无。"

    def _trend_lines(self, trend_result: dict) -> str:
        items = trend_result.get("topic_changes", [])
        return "\n".join(
            f"- {localize_topic(item['topic'])}：{localize_trend(item['trend'])}（{item['current_event_count']} vs {item['previous_event_count']}）"
            for item in items[:8]
        ) or "- 暂无趋势变化。"

    def _topic_distribution(self, events: list[Event]) -> str:
        counts: dict[str, int] = {}
        for event in events:
            topic = event.subtopic or event.topic or "Unknown"
            topic_cn = localize_topic(topic)
            counts[topic_cn] = counts.get(topic_cn, 0) + 1
        return "\n".join(f"- {topic}：{count}" for topic, count in sorted(counts.items())) or "- 暂无。"

    def _event_card(self, event: Event, evidence: dict) -> str:
        citation = self.citation_builder.to_markdown(evidence) if evidence else "**证据链**：暂无。"
        summary = localize_event_summary(
            event.title,
            event.summary,
            event.topic,
            event.subtopic,
            event.main_keywords,
            event.source_count,
        )
        return f"""### 事件：{localize_title(event.title)}

**等级**：{event.grade or "N/A"}  
**总分**：{event.total_score}  
**主题**：{localize_topic(event.topic or "Unknown")} / {localize_topic(event.subtopic or "Unknown")}  
**研发阶段**：{localize_stage(event.engineering_stage)}  
**自动化等级**：{event.automation_level or "L1"}  
**首次发现**：{event.first_seen_at}  
**最近更新**：{event.last_seen_at}  

**洞察结论**：  
{summary}

**评分解释**：
- 新颖性：{event.novelty_score}
- 可信度：{event.credibility_score}
- 影响力：{event.impact_score}
- 相关度：{event.relevance_score}
- 说明：{event.score_reason}

{citation}

**不确定性**：
- MVP 仅基于来源类型、关键词和多源关系做规则判断，仍需人工复核关键事实。

**建议动作**：
- 加入继续跟踪。
- 关注企业落地案例、测试生成能力、CI 接入能力。
"""

    def _source_overview(self, sources: list[Source]) -> str:
        return (
            "\n".join(
                f"- {source.name}：{localize_health(source.health_status)}，类型={localize_source_type(source.source_type)}，可信度={source.trust_score}"
                for source in sources
            )
            or "- 暂无来源状态。"
        )

    def _alerts(self, alerts: list[Alert]) -> str:
        return "\n".join(f"- [{alert.severity}] {localize_alert_title(alert.title)}：{alert.message}" for alert in alerts) or "- 暂无预警。"

    def _appendix(self, events: list[Event], evidence_by_event: dict[str, dict]) -> str:
        lines = []
        for event in events:
            evidence = evidence_by_event.get(event.id, {})
            lines.append(f"- {localize_title(event.title)}：{evidence.get('source_count', 0)} 个来源")
        return "\n".join(lines) or "- 暂无。"
