from __future__ import annotations

from datetime import datetime, timezone

from insight_system.evidence.evidence_builder import OFFICIAL_TYPES
from insight_system.models import Article, Event, ScoreDetail
from insight_system.models.common import now_iso
from insight_system.scoring.signal_extractor import extract_automation_level, extract_engineering_stage


DEFAULT_SOURCE_TRUST = {
    "official_blog": 95,
    "official_docs": 95,
    "github_release": 90,
    "github_repo": 88,
    "paper": 82,
    "benchmark": 82,
    "developer_blog": 72,
    "tech_media": 65,
    "community": 55,
    "social_media": 45,
    "unknown": 40,
    "content_farm": 20,
}


class InsightScorer:
    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or {"novelty": 0.25, "credibility": 0.25, "impact": 0.30, "relevance": 0.20}

    def score_event(self, event: Event, articles: list[Article], evidence: dict | None = None) -> tuple[Event, list[ScoreDetail]]:
        evidence = evidence or {}
        event.engineering_stage = event.engineering_stage or extract_engineering_stage(event, articles)
        event.automation_level = event.automation_level or extract_automation_level(event, articles)

        novelty, novelty_signals, novelty_reason = self._novelty(event, articles)
        credibility, credibility_signals, credibility_reason = self._credibility(articles, evidence)
        impact, impact_signals, impact_reason = self._impact(event, articles)
        relevance, relevance_signals, relevance_reason = self._relevance(event, articles)

        total = (
            self.weights["novelty"] * novelty
            + self.weights["credibility"] * credibility
            + self.weights["impact"] * impact
            + self.weights["relevance"] * relevance
        )
        event.novelty_score = round(novelty, 1)
        event.credibility_score = round(credibility, 1)
        event.impact_score = round(impact, 1)
        event.relevance_score = round(relevance, 1)
        event.total_score = round(total, 1)
        event.grade = grade_for_score(event.total_score)
        event.score_reason = "；".join([novelty_reason, credibility_reason, impact_reason, relevance_reason])
        event.scored_at = now_iso()

        details = [
            ScoreDetail(event.id, "novelty", event.novelty_score, novelty_signals, novelty_reason),
            ScoreDetail(event.id, "credibility", event.credibility_score, credibility_signals, credibility_reason),
            ScoreDetail(event.id, "impact", event.impact_score, impact_signals, impact_reason),
            ScoreDetail(event.id, "relevance", event.relevance_score, relevance_signals, relevance_reason),
        ]
        return event, details

    def _novelty(self, event: Event, articles: list[Article]) -> tuple[float, dict, str]:
        text = _text(event, articles)
        has_new_capability = any(term in text for term in ["adds", "new", "introduces", "launch", "release", "version"])
        has_stage_transition = event.engineering_stage in {"product_feature", "platform_feature", "enterprise_flow"}
        days = _days_since(event.first_seen_at)
        score = 55 + (18 if has_new_capability else 0) + (12 if has_stage_transition else 0) + (8 if days <= 7 else 0)
        return min(100, score), {"days_since_first_seen": days, "has_new_capability": has_new_capability}, "新能力或阶段变化越明确，新颖性越高"

    def _credibility(self, articles: list[Article], evidence: dict) -> tuple[float, dict, str]:
        source_scores = [DEFAULT_SOURCE_TRUST.get(article.source_type or "unknown", 40) for article in articles] or [40]
        independent_count = len({article.source_name or article.url for article in articles})
        has_official = bool(evidence.get("has_official_source")) or any(article.source_type in OFFICIAL_TYPES for article in articles)
        score = sum(source_scores) / len(source_scores) + min(15, independent_count * 4) + (10 if has_official else 0)
        text = " ".join(article.title + " " + article.summary for article in articles).lower()
        if any(term in text for term in ["shocking", "secret", "you won't believe", "爆炸"]):
            score -= 15
        return max(0, min(100, score)), {"independent_source_count": independent_count, "has_official_source": has_official}, "来源类型、多源验证和官方证据决定可信度"

    def _impact(self, event: Event, articles: list[Article]) -> tuple[float, dict, str]:
        level_scores = {"L1": 45, "L2": 60, "L3": 74, "L4": 84, "L5": 94}
        stage_bonus = {
            "discussion": 0,
            "research": 5,
            "demo": 8,
            "open_source": 12,
            "product_feature": 16,
            "platform_feature": 20,
            "enterprise_flow": 24,
        }
        score = level_scores.get(event.automation_level, 45) + stage_bonus.get(event.engineering_stage, 0)
        return min(100, score), {"automation_level": event.automation_level, "engineering_stage": event.engineering_stage}, "自动化等级和工程落地阶段决定影响力"

    def _relevance(self, event: Event, articles: list[Article]) -> tuple[float, dict, str]:
        text = _text(event, articles)
        core_terms = [
            "coding agent",
            "software engineering",
            "code review",
            "test generation",
            "ci/cd",
            "developer workflow",
            "ide",
            "pull request",
            "bug fixing",
            "swe-bench",
            "mcp",
        ]
        negative_engineering_terms = ["no software engineering", "without software engineering", "lacks software engineering"]
        if event.topic == "General AI Model" and any(term in text for term in negative_engineering_terms):
            return 35, {"hits": [], "topic": event.topic}, "General AI news explicitly lacks software engineering signals, so relevance is low"
        hits = [term for term in core_terms if term in text]
        if event.topic == "General AI Model" and not hits:
            return 35, {"hits": hits, "topic": event.topic}, "通用 AI 新闻缺少软件工程信号，相关度较低"
        score = 50 + min(40, len(hits) * 10) + (10 if event.topic and event.topic != "General AI Model" else 0)
        return min(100, score), {"hits": hits, "topic": event.topic, "subtopic": event.subtopic}, "命中 AI for 软件工程核心主题越多，相关度越高"


def grade_for_score(score: float) -> str:
    if score >= 85:
        return "S"
    if score >= 70:
        return "A"
    if score >= 55:
        return "B"
    if score >= 40:
        return "C"
    return "D"


def _text(event: Event, articles: list[Article]) -> str:
    return " ".join([event.title, event.summary, event.topic, event.subtopic] + [a.title + " " + a.summary + " " + a.content for a in articles]).lower()


def _days_since(value: str) -> int:
    if not value:
        return 999
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return 999
    if not parsed.tzinfo:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return max(0, (datetime.now(timezone.utc) - parsed).days)
