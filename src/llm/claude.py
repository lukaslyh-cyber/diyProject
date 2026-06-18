import json
import re
from anthropic import Anthropic
from src.sources import NewsItem
from src.config import Config

SYSTEM_PROMPT = """你是一个专注 AI+软件工程领域的科技编辑，擅长用中文撰写高质量的 AI 技术洞察报告。
你的读者是软件工程师和研发管理者，他们关心 AI 如何改变软件开发和研发流程。

要求：
- 用简洁、专业的中文写摘要，每条 60-120 字，包含具体的技术亮点或工程影响
- 观点客观，有具体技术细节/数据支撑
- 英文专有名词保留原文（如 GitHub Copilot、Claude Code、Cursor、Devin）
- 按重要性排序，优先保留有明确信息来源和工程实践价值的内容
- 每个子专栏内容越多越好，宁多勿缺
- 完全不要包含 AI 安全、隐私、监管合规、红队测试、对齐研究等内容"""


def _build_prompt(items: list[NewsItem], max_per_cat: int) -> str:
    news_lines = []
    for i, item in enumerate(items):
        desc = (item.description or "")[:500].replace("\n", " ")
        published_at = _format_published_at(item)
        news_lines.append(
            f"[{i+1}] {item.title}\n"
            f"    来源: {item.source_name} | 链接: {item.url}\n"
            f"    发布时间: {published_at}\n"
            f"    摘要: {desc}\n"
        )

    news_text = "\n".join(news_lines)

    return f"""分析以下近两日 AI 新闻，整理成结构化中文日报，围绕"AI 赋能软件工程"和"AI 研发新范式"两大主题。

内容分为两大板块：

**板块一：AI 赋能软件工程**
聚焦 AI 如何改变软件开发流程，子专栏（按实际情况动态出现，无内容则不显示）：
- AI 编程工具与代码生成 — AI IDE/编辑器插件、代码补全/生成工具、Copilot 类产品新功能
- AI 测试与代码质量 — AI 驱动的自动化测试、代码审查、Bug 检测、安全扫描
- AI DevOps 与工程效能 — AI 在 CI/CD、可观测性、运维、项目管理中的应用
- LLM 应用开发 — RAG、Agent、Prompt Engineering、模型微调、向量数据库等开发者关心的技术
- 开源模型与工具 — 新发布的开源 LLM、AI 开发框架、工具链更新

**板块二：AI 研发新范式**
聚焦 AI 如何改变研发和工程组织的运作方式，子专栏动态命名：
- 根据实际内容创建子专栏，例如但不限于：
  AI 驱动的实验与迭代、研发效能度量、AI 辅助架构设计、
  AI 原生开发流程、工程师与 AI 协作模式、内部平台与工具、
  AI 研究工程化（MLOps/LLMOps）、新语言/框架/范式

子专栏名根据本周实际新闻来命名，不要用固定标题。

要求：
- 每条新闻写 60-120 字中文描述，包含具体技术细节、数据或工程影响
- 保留原文链接，不要改写 URL，方便后续进行来源校验
- 合并来自不同源的重复报道（保留信息最完整的版本）
- 子专栏有内容才显示，无内容就整个省略
- 删除 AI 安全/隐私/监管合规/红队测试/对齐研究相关内容
- 删除不相关或价值低的内容
- 每个子专栏最多 {max_per_cat} 条
- 只输出 JSON，不要其他内容

输出 JSON 格式：
{{"overview": "本期概览（3-4句话中文概述近两日 AI+软件工程领域最重要的动态）",
"sections": [
  {{"name": "AI 赋能软件工程",
    "columns": [
      {{"name": "AI 编程工具与代码生成",
        "items": [
          {{"title": "原标题或中文翻译",
           "summary": "60-120字中文描述，包含具体技术细节和工程影响",
           "url": "原文链接",
           "source": "来源名称"}}
        ]}}
    ]}},
  {{"name": "AI 研发新范式",
    "columns": [
      {{"name": "根据内容动态命名的专栏名",
        "items": [...]}}
    ]}}
]}}

以下是近两日 AI 新闻：
{news_text}"""


def refine(config: Config, items: list[NewsItem]) -> dict:
    if not items:
        return {
            "overview": "近两日未收集到足够的 AI 新闻数据。",
            "sections": [],
        }

    client_kwargs = {"api_key": config.anthropic_api_key}
    if config.anthropic_base_url:
        client_kwargs["base_url"] = config.anthropic_base_url

    client = Anthropic(**client_kwargs)
    prompt = _build_prompt(items, config.max_news_per_category)

    response = client.messages.create(
        model=config.claude_model,
        max_tokens=16384,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    text_blocks = [b for b in response.content if b.type == "text"]
    if not text_blocks:
        raise ValueError("No text block in Claude response")
    content = text_blocks[0].text
    return _parse_json(content)


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    # Remove trailing commas before ] and } (common LLM JSON error)
    text = re.sub(r",\s*([\]}])", r"\1", text)
    # Remove trailing commas in empty arrays/objects
    text = re.sub(r",\s*,", ",", text)
    return json.loads(text)


def _format_published_at(item: NewsItem) -> str:
    if not item.published_at:
        return "未知"
    return item.published_at.isoformat()
