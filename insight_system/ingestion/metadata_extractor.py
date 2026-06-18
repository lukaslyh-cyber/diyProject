from __future__ import annotations

from urllib.parse import urlparse


def infer_source_type(source_name: str = "", url: str = "") -> str:
    text = f"{source_name} {url}".lower()
    host = urlparse(url).netloc.lower()
    if "github.blog" in host or "openai.com" in host or "anthropic.com" in host:
        return "official_blog"
    if "docs" in host:
        return "official_docs"
    if "github.com" in host and "/releases" in url.lower():
        return "github_release"
    if "github.com" in host:
        return "github_repo"
    if "arxiv.org" in host:
        return "paper"
    if "benchmark" in text or "swe-bench" in text:
        return "benchmark"
    if "hacker news" in text or "hn" == source_name.lower():
        return "community"
    if "blog" in text or "developer" in text:
        return "developer_blog"
    if any(name in host for name in ["infoq", "techcrunch", "thenewstack", "theregister", "dzone"]):
        return "tech_media"
    return "unknown"
