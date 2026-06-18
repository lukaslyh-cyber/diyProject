from __future__ import annotations

import re
from typing import Iterable


TOPIC_LABELS = {
    "AI Coding": "AI 编程",
    "Code Generation": "代码生成",
    "Coding Agent": "编码智能体",
    "Repo-level Coding": "仓库级代码生成",
    "AI IDE / Developer Tools": "AI IDE / 开发者工具",
    "IDE Agent": "IDE 智能体",
    "MCP": "MCP 工具生态",
    "Tool Use": "工具调用",
    "AI Testing": "AI 测试",
    "Unit Test Generation": "单元测试生成",
    "AI DevOps": "AI DevOps",
    "Code Review": "代码审查",
    "General AI Model": "通用 AI 模型",
    "Unknown": "未知",
}

STAGE_LABELS = {
    "discussion": "讨论阶段",
    "research": "研究阶段",
    "demo": "演示阶段",
    "open_source": "开源阶段",
    "product_feature": "产品功能",
    "platform_feature": "平台能力",
    "enterprise_flow": "企业流程",
}

SOURCE_TYPE_LABELS = {
    "official_blog": "官方博客",
    "official_docs": "官方文档",
    "github_release": "GitHub Release",
    "github_repo": "GitHub 仓库",
    "paper": "论文/研究",
    "benchmark": "基准测试",
    "developer_blog": "开发者博客",
    "tech_media": "技术媒体",
    "community": "社区",
    "social_media": "社交媒体",
    "unknown": "未知来源",
    "content_farm": "低质内容源",
}

HEALTH_LABELS = {
    "healthy": "健康",
    "degraded": "不稳定",
    "failed": "失败",
    "unknown": "未知",
}

SEVERITY_LABELS = {
    "high": "高",
    "medium": "中",
    "low": "低",
}

TREND_LABELS = {
    "new": "新增",
    "rising": "升温",
    "falling": "降温",
    "flat": "持平",
}

TERM_LABELS = {
    "github copilot cli for beginners: overview of common slash commands": "GitHub Copilot 命令行工具入门：常见斜杠命令概览",
    "overview of common slash commands": "常见斜杠命令概览",
    "context handling and model routing": "上下文处理与模型路由",
    "ai coding agent": "AI 编码智能体",
    "near-autonomous": "接近自主的",
    "for beginners": "入门",
    "common": "常见",
    "coding agent": "编码智能体",
    "code generation": "代码生成",
    "code": "代码",
    "generation": "生成",
    "context handling": "上下文处理",
    "model routing": "模型路由",
    "developer workflow": "研发工作流",
    "developer": "开发者",
    "tool": "工具",
    "tools": "工具",
    "cli": "命令行工具",
    "slash commands": "斜杠命令",
    "overview": "概览",
    "software engineering": "软件工程",
    "unit test generation": "单元测试生成",
    "unit tests": "单元测试",
    "test generation": "测试生成",
    "code review": "代码审查",
    "pull request": "PR",
    "requirements": "需求",
    "repository": "代码仓库",
    "issue": "任务/Issue",
    "issues": "任务/Issue",
    "debugging": "调试",
    "bug fixing": "缺陷修复",
    "fine tuning": "微调",
    "open source": "开源",
    "benchmark": "基准测试",
    "model": "模型",
    "models": "模型",
    "agent": "智能体",
    "agents": "智能体",
    "copilot": "Copilot",
    "github": "GitHub",
    "beginners": "入门用户",
    "devops": "DevOps",
    "testing": "测试",
    "coding": "编程",
}


def has_chinese(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text or ""))


def localize_topic(value: str) -> str:
    return TOPIC_LABELS.get(value or "", value or "未知")


def localize_stage(value: str) -> str:
    return STAGE_LABELS.get(value or "", value or "未知阶段")


def localize_source_type(value: str) -> str:
    return SOURCE_TYPE_LABELS.get(value or "", value or "未知来源")


def localize_health(value: str) -> str:
    return HEALTH_LABELS.get(value or "", value or "未知")


def localize_severity(value: str) -> str:
    return SEVERITY_LABELS.get(value or "", value or "未知")


def localize_trend(value: str) -> str:
    return TREND_LABELS.get(value or "", value or "未知")


def localize_title(title: str) -> str:
    if not title:
        return "未命名事件"
    if has_chinese(title):
        return title
    return _replace_terms(title)


def localize_event_summary(
    title: str,
    summary: str = "",
    topic: str = "",
    subtopic: str = "",
    keywords: Iterable[str] | None = None,
    source_count: int = 0,
) -> str:
    if summary and has_chinese(summary):
        return summary

    title_cn = localize_title(title)
    topic_cn = localize_topic(subtopic or topic or "General AI Model")
    signals = _localized_terms(keywords or [])
    signal_text = f"已命中的关键信号包括：{'、'.join(signals)}。" if signals else "当前需要继续从原文中确认更细的技术信号。"
    source_text = f"目前聚合了 {source_count} 个独立来源。" if source_count else "目前来源数量较少，需要继续观察。"
    impact_text = _impact_sentence(subtopic or topic)

    return f"该事件关注「{title_cn}」，属于{topic_cn}方向。{signal_text}{source_text}{impact_text}"


def localize_report_line(text: str) -> str:
    if has_chinese(text):
        return _replace_terms(text)
    return _localize_english_line(text)


def localize_alert_title(title: str) -> str:
    if not title:
        return ""
    for prefix in ["S 级事件：", "重点主题更新：", "官方来源事件：", "主题升温：", "来源失败："]:
        if title.startswith(prefix):
            return prefix + localize_title(title[len(prefix) :])
    return localize_title(title)


def _localized_terms(values: Iterable[str], limit: int = 6) -> list[str]:
    terms = []
    for value in values:
        value = (value or "").strip()
        if not value:
            continue
        terms.append(TERM_LABELS.get(value.lower(), localize_topic(value)))
    return list(dict.fromkeys(terms))[:limit]


def _localize_english_line(text: str) -> str:
    if not text:
        return text
    marker = ""
    body = text
    if text.startswith("- "):
        marker = "- "
        body = text[2:]

    replaced = _replace_terms(body)
    if _looks_like_short_title(body):
        return marker + replaced

    signals = _signals_from_text(body)
    if signals:
        return marker + f"该信息主要关注{signals[0]}方向，关键信号包括：{'、'.join(signals)}。建议结合原始来源继续核验具体细节。"
    return marker + replaced


def _looks_like_short_title(text: str) -> bool:
    words = re.findall(r"[A-Za-z0-9]+", text)
    return len(words) <= 12 and not text.endswith(".")


def _signals_from_text(text: str) -> list[str]:
    text_l = text.lower()
    weak_labels = {"接近自主的", "常见", "入门", "入门用户"}
    values = [label for term, label in TERM_LABELS.items() if term in text_l and len(term) >= 4 and label not in weak_labels]
    return list(dict.fromkeys(values))[:6]


def _impact_sentence(topic: str) -> str:
    topic_cn = localize_topic(topic)
    if topic in {"Coding Agent", "AI Coding"}:
        return "它可能影响需求理解、代码修改、测试执行和 PR 提交流程。"
    if topic in {"Unit Test Generation", "AI Testing"}:
        return "它可能提升测试用例生成、回归验证和质量保障效率。"
    if topic == "AI DevOps":
        return "它可能影响 CI/CD、发布、运维和研发平台自动化。"
    if topic == "Code Review":
        return "它可能改变代码审查、缺陷发现和团队协作方式。"
    return f"它与{topic_cn}相关，后续应重点观察是否进入真实研发流程。"


def _replace_terms(text: str) -> str:
    result = text
    for english, chinese in sorted(TERM_LABELS.items(), key=lambda item: len(item[0]), reverse=True):
        result = re.sub(rf"(?i)(?<![a-z0-9]){re.escape(english)}(?![a-z0-9])", chinese, result)
    return _replace_topic_labels(result)


def _replace_topic_labels(text: str) -> str:
    result = text
    for english, chinese in sorted(TOPIC_LABELS.items(), key=lambda item: len(item[0]), reverse=True):
        result = result.replace(english, chinese)
    for english, chinese in TREND_LABELS.items():
        result = result.replace(f"：{english}", f"：{chinese}")
    return result
