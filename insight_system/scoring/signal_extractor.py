from __future__ import annotations

from insight_system.models.article import Article
from insight_system.models.event import Event


def extract_engineering_stage(event: Event, articles: list[Article]) -> str:
    text = _event_text(event, articles)
    if any(term in text for term in ["enterprise", "workflow", "platform", "ga"]):
        return "enterprise_flow"
    if any(term in text for term in ["platform feature", "integration", "ide"]):
        return "platform_feature"
    if any(term in text for term in ["product", "release", "launched", "adds"]):
        return "product_feature"
    if any(term in text for term in ["open source", "github"]):
        return "open_source"
    if any(term in text for term in ["demo", "preview", "prototype"]):
        return "demo"
    if any(term in text for term in ["paper", "arxiv", "research"]):
        return "research"
    return "discussion"


def extract_automation_level(event: Event, articles: list[Article]) -> str:
    text = _event_text(event, articles)
    if all(term in text for term in ["requirement", "code", "test", "pull request"]):
        return "L5"
    if any(term in text for term in ["workflow", "multi-agent", "ci/cd", "deployment"]):
        return "L4"
    if any(term in text for term in ["pull request", "ci failure", "review", "test generation"]):
        return "L3"
    if any(term in text for term in ["agent", "generate", "fix", "run tests"]):
        return "L2"
    return "L1"


def _event_text(event: Event, articles: list[Article]) -> str:
    return " ".join(
        [event.title, event.summary, event.topic, event.subtopic]
        + [article.title + " " + article.summary + " " + article.content for article in articles]
    ).lower()
