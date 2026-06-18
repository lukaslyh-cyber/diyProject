from __future__ import annotations

from insight_system.db.database import Database
from insight_system.evidence.citation_builder import CitationBuilder
from insight_system.evidence.evidence_builder import EvidenceBuilder
from insight_system.localization import localize_event_summary, localize_stage, localize_title, localize_topic


class DeepDiveService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.evidence_builder = EvidenceBuilder()
        self.citation_builder = CitationBuilder()

    def generate_deep_dive(self, event_id: str) -> str:
        event = self.db.get_event(event_id)
        if not event:
            return "# 专题深挖\n\n未找到对应事件。"
        articles = self.db.get_articles_for_event(event_id)
        evidence = self.evidence_builder.build_event_evidence(event, articles)
        citations = self.citation_builder.to_markdown(evidence)
        facts = "\n".join(f"- {localize_title(article.title)}：{localize_event_summary(article.title, article.summary or article.content[:160], event.topic, event.subtopic, article.keywords, 1)}" for article in articles) or "- 暂无事实。"
        uncertainty = "当前为规则生成的初始深挖，仍需人工检查来源原文与企业落地效果。"
        summary = localize_event_summary(event.title, event.summary, event.topic, event.subtopic, event.main_keywords, event.source_count)
        return f"""# 专题深挖：{localize_title(event.title)}

## 1. 事件概述

{summary}

## 2. 关键事实

{facts}

## 3. 证据链

{citations}

## 4. 与 AI for 软件工程的关系

主题：{localize_topic(event.topic or "Unknown")} / {localize_topic(event.subtopic or "Unknown")}。

## 5. 对研发流程的影响

自动化等级：{event.automation_level or "L1"}；工程阶段：{localize_stage(event.engineering_stage or "discussion")}。

## 6. 相关工具 / 公司 / 产品

{", ".join(event.main_entities) if event.main_entities else "暂无明确实体。"}

## 7. 不确定性

{uncertainty}

## 8. 后续观察指标

- 是否有官方更新或版本发布
- 是否有开发者实测
- 是否接入 IDE、CI/CD、测试或 PR 流程

## 9. 建议行动

- 加入继续跟踪
- 关注企业落地案例、测试生成能力和 CI 接入能力
"""
