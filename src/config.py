from __future__ import annotations

import copy
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, set_key


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"

DEFAULT_RSS_FEEDS = [
    {"url": "https://github.blog/feed/", "name": "GitHub Blog"},
    {"url": "https://dev.to/feed/tag/ai", "name": "Dev.to AI"},
    {"url": "https://thenewstack.io/ai/feed/", "name": "The New Stack AI"},
    {"url": "https://www.theregister.com/software/ai_ml/headlines.atom", "name": "The Register AI"},
    {"url": "https://feeds.dzone.com/ai-ml", "name": "DZone AI/ML"},
    {"url": "https://feed.infoq.com/", "name": "InfoQ"},
    {"url": "https://techcrunch.com/category/artificial-intelligence/feed/", "name": "TechCrunch AI"},
    {"url": "https://feeds.arstechnica.com/arstechnica/index", "name": "Ars Technica"},
    {"url": "https://venturebeat.com/category/ai/feed/", "name": "VentureBeat AI"},
    {"url": "https://blog.research.google/feeds/posts/default?alt=rss", "name": "Google Research Blog"},
    {"url": "https://openai.com/blog/rss.xml", "name": "OpenAI Blog"},
    {"url": "https://engineering.fb.com/feed/", "name": "Meta Engineering"},
    {"url": "https://martinfowler.com/feed.atom", "name": "Martin Fowler"},
    {"url": "https://blog.pragmaticengineer.com/feed", "name": "Pragmatic Engineer"},
    {"url": "https://thenextweb.com/feed", "name": "TNW"},
]

DEFAULT_ARXIV_CATEGORIES = ["cs.AI", "cs.CL", "cs.LG", "cs.CV", "cs.MA", "cs.RO", "stat.ML"]

DEFAULT_HACKERNEWS_QUERIES = [
    "AI",
    "LLM",
    "Copilot",
    "code generation",
    "software engineering",
    "developer tool",
    "RAG",
    "agent",
]
DEFAULT_SEARCH_QUERIES = DEFAULT_HACKERNEWS_QUERIES


def _clone(value: Any) -> Any:
    return copy.deepcopy(value)


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_json(name: str, default: Any) -> Any:
    value = os.getenv(name)
    if value is None or value == "":
        return _clone(default)
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return _clone(default)


def normalize_rss_feeds(feeds: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for feed in feeds:
        name = str(feed.get("name", "")).strip()
        url = str(feed.get("url", "")).strip()
        if not name or not url:
            continue
        normalized.append(
            {
                "name": name,
                "url": url,
                "insight_enabled": _as_bool(feed.get("insight_enabled", True), True),
                "insight_source_type": str(feed.get("insight_source_type") or _default_insight_source_type(name, url)),
            }
        )
    return normalized


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _default_insight_source_type(name: str, url: str) -> str:
    text = f"{name} {url}".lower()
    if any(term in text for term in ["github.blog", "openai.com", "anthropic.com", "google research"]):
        return "official_blog"
    if "docs" in text:
        return "official_docs"
    if any(term in text for term in ["arxiv", "paper", "research"]):
        return "paper"
    if any(term in text for term in ["developer", "engineering", "dev.to", "martinfowler", "pragmatic"]):
        return "developer_blog"
    if any(term in text for term in ["infoq", "techcrunch", "thenewstack", "register", "dzone", "ars technica", "venturebeat"]):
        return "tech_media"
    return "unknown"


@dataclass
class Config:
    # Model API. Internal field names stay Claude/Anthropic-compatible for the existing client.
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""
    claude_model: str = "claude-sonnet-4-6"

    # Email (SMTP)
    smtp_host: str = "smtp.qq.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = ""
    email_to: str = ""

    # Digest settings
    days_back: int = 2
    max_news_per_category: int = 30
    max_total_news: int = 150

    # Source switches
    enable_hackernews: bool = True
    enable_arxiv: bool = True
    enable_rss: bool = True

    # Source settings
    search_queries: list[str] = field(default_factory=lambda: _clone(DEFAULT_SEARCH_QUERIES))
    rss_feeds: list[dict[str, Any]] = field(default_factory=lambda: normalize_rss_feeds(_clone(DEFAULT_RSS_FEEDS)))
    arxiv_categories: list[str] = field(default_factory=lambda: _clone(DEFAULT_ARXIV_CATEGORIES))
    arxiv_max_results: int = 80
    hackernews_min_points: int = 3
    hackernews_top_min_points: int = 20
    hackernews_hits_per_query: int = 50

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            anthropic_api_key=_env_first("MODEL_API_KEY", "ANTHROPIC_API_KEY"),
            anthropic_base_url=_env_first("MODEL_BASE_URL", "ANTHROPIC_BASE_URL"),
            claude_model=_env_first("MODEL_NAME", "CLAUDE_MODEL", default="claude-sonnet-4-6"),
            smtp_host=_env("SMTP_HOST", "smtp.qq.com"),
            smtp_port=_env_int("SMTP_PORT", 587),
            smtp_user=_env("SMTP_USER"),
            smtp_password=_env("SMTP_PASSWORD"),
            email_from=_env("EMAIL_FROM"),
            email_to=_env("EMAIL_TO"),
            days_back=_env_int("DAYS_BACK", 2),
            max_news_per_category=_env_int("MAX_NEWS_PER_CATEGORY", 30),
            max_total_news=_env_int("MAX_TOTAL_NEWS", 150),
            enable_hackernews=_env_bool("ENABLE_HACKERNEWS", True),
            enable_arxiv=_env_bool("ENABLE_ARXIV", True),
            enable_rss=_env_bool("ENABLE_RSS", True),
            search_queries=_env_json("SEARCH_QUERIES", _env_json("HACKERNEWS_QUERIES", DEFAULT_SEARCH_QUERIES)),
            rss_feeds=normalize_rss_feeds(_env_json("RSS_FEEDS", DEFAULT_RSS_FEEDS)),
            arxiv_categories=_env_json("ARXIV_CATEGORIES", DEFAULT_ARXIV_CATEGORIES),
            arxiv_max_results=_env_int("ARXIV_MAX_RESULTS", 80),
            hackernews_min_points=_env_int("HACKERNEWS_MIN_POINTS", 3),
            hackernews_top_min_points=_env_int("HACKERNEWS_TOP_MIN_POINTS", 20),
            hackernews_hits_per_query=_env_int("HACKERNEWS_HITS_PER_QUERY", 50),
        )

    def to_env(self) -> dict[str, str]:
        return {
            "MODEL_API_KEY": self.anthropic_api_key,
            "MODEL_BASE_URL": self.anthropic_base_url,
            "MODEL_NAME": self.claude_model,
            "ANTHROPIC_API_KEY": self.anthropic_api_key,
            "ANTHROPIC_BASE_URL": self.anthropic_base_url,
            "CLAUDE_MODEL": self.claude_model,
            "SMTP_HOST": self.smtp_host,
            "SMTP_PORT": str(self.smtp_port),
            "SMTP_USER": self.smtp_user,
            "SMTP_PASSWORD": self.smtp_password,
            "EMAIL_FROM": self.email_from,
            "EMAIL_TO": self.email_to,
            "DAYS_BACK": str(self.days_back),
            "MAX_NEWS_PER_CATEGORY": str(self.max_news_per_category),
            "MAX_TOTAL_NEWS": str(self.max_total_news),
            "ENABLE_HACKERNEWS": _bool_to_env(self.enable_hackernews),
            "ENABLE_ARXIV": _bool_to_env(self.enable_arxiv),
            "ENABLE_RSS": _bool_to_env(self.enable_rss),
            "SEARCH_QUERIES": _json_to_env(self.search_queries),
            "RSS_FEEDS": _json_to_env(self.rss_feeds),
            "ARXIV_CATEGORIES": _json_to_env(self.arxiv_categories),
            "ARXIV_MAX_RESULTS": str(self.arxiv_max_results),
            "HACKERNEWS_MIN_POINTS": str(self.hackernews_min_points),
            "HACKERNEWS_TOP_MIN_POINTS": str(self.hackernews_top_min_points),
            "HACKERNEWS_HITS_PER_QUERY": str(self.hackernews_hits_per_query),
        }


def read_env_file() -> dict[str, str]:
    if not ENV_PATH.exists():
        return {}
    return {k: v or "" for k, v in dotenv_values(ENV_PATH).items()}


def save_env(values: dict[str, str]) -> None:
    ENV_PATH.touch(exist_ok=True)
    for key, value in values.items():
        set_key(str(ENV_PATH), key, value)


def _bool_to_env(value: bool) -> str:
    return "true" if value else "false"


def _json_to_env(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)
