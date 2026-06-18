from __future__ import annotations

import io
import json
import os
import re
import html as html_tools
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, Response, flash, redirect, render_template, request, send_from_directory, url_for

from insight_system.api import create_insight_blueprint
from insight_system.db import Database
from insight_system.deep_dive import DeepDiveService
from insight_system.ingestion.metadata_extractor import infer_source_type
from insight_system.localization import (
    localize_alert_title,
    localize_event_summary,
    localize_health,
    localize_report_line,
    localize_severity,
    localize_source_type,
    localize_stage,
    localize_title,
    localize_topic,
)
from insight_system.knowledge_base import KnowledgeSearchService
from insight_system.pipeline import InsightPipeline
from src.config import ENV_PATH, PROJECT_ROOT, Config, save_env
from src.main import generate_digest
from src.sources import rss as rss_source


OUTPUT_DIR = PROJECT_ROOT / "output"
INSIGHT_DB_PATH = PROJECT_ROOT / "data" / "insights.db"
MOCK_ARTICLES_PATH = PROJECT_ROOT / "insight_system" / "mock_articles.json"
INSIGHT_SOURCE_TYPES = [
    ("official_blog", "官方博客"),
    ("official_docs", "官方文档"),
    ("github_release", "GitHub Release"),
    ("github_repo", "GitHub 仓库"),
    ("paper", "论文/研究"),
    ("benchmark", "基准测试"),
    ("developer_blog", "开发者博客"),
    ("tech_media", "技术媒体"),
    ("community", "社区"),
    ("unknown", "未知"),
]

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "ai-weekly-digest-local")
app.register_blueprint(create_insight_blueprint(str(INSIGHT_DB_PATH)))


@app.get("/")
def dashboard():
    cfg = _load_config()
    reports = _list_reports()
    digest_reports = [report for report in reports if report["kind"] == "洞察报告"]
    insight = _load_insight_dashboard()
    active_tab = request.args.get("tab", "insights")
    if active_tab not in {"insights", "settings"}:
        active_tab = "insights"
    return render_template(
        "dashboard.html",
        cfg=cfg,
        reports=reports,
        latest_reports=digest_reports[:2],
        active_tab=active_tab,
        insight=insight,
        insight_source_types=INSIGHT_SOURCE_TYPES,
        env_path=ENV_PATH,
        rss_feeds=cfg.rss_feeds,
        arxiv_text="\n".join(cfg.arxiv_categories),
        search_text="\n".join(cfg.search_queries),
        has_model_api_key=bool(cfg.anthropic_api_key),
        has_smtp_password=bool(cfg.smtp_password),
    )


@app.post("/config")
def update_config():
    current = _load_config()
    form = request.form

    cfg = Config(
        anthropic_api_key=_secret_value_any(form, ("model_api_key", "anthropic_api_key"), current.anthropic_api_key),
        anthropic_base_url=_text_value_any(form, ("model_base_url", "anthropic_base_url")),
        claude_model=_text_value_any(form, ("model_name", "claude_model"), current.claude_model) or current.claude_model,
        smtp_host=form.get("smtp_host", "").strip() or current.smtp_host,
        smtp_port=_int_value(form, "smtp_port", current.smtp_port),
        smtp_user=form.get("smtp_user", "").strip(),
        smtp_password=_secret_value(form, "smtp_password", current.smtp_password),
        email_from=form.get("email_from", "").strip(),
        email_to=form.get("email_to", "").strip(),
        days_back=_int_value(form, "days_back", current.days_back),
        max_news_per_category=_int_value(form, "max_news_per_category", current.max_news_per_category),
        max_total_news=_int_value(form, "max_total_news", current.max_total_news),
        enable_hackernews="enable_hackernews" in form,
        enable_arxiv="enable_arxiv" in form,
        enable_rss="enable_rss" in form,
        search_queries=_parse_lines(form.get("search_queries", "")),
        rss_feeds=_parse_rss_feed_rows(form),
        arxiv_categories=_parse_lines(form.get("arxiv_categories", "")),
        arxiv_max_results=_int_value(form, "arxiv_max_results", current.arxiv_max_results),
        hackernews_min_points=_int_value(form, "hackernews_min_points", current.hackernews_min_points),
        hackernews_top_min_points=_int_value(form, "hackernews_top_min_points", current.hackernews_top_min_points),
        hackernews_hits_per_query=_int_value(form, "hackernews_hits_per_query", current.hackernews_hits_per_query),
    )

    save_env(cfg.to_env())
    flash("配置已保存")
    return redirect(url_for("dashboard", tab="settings"))


@app.post("/run")
def run_digest():
    cfg = _load_config()
    send_email = "send_email" in request.form
    buffer = io.StringIO()

    try:
        with redirect_stdout(buffer), redirect_stderr(buffer):
            result = generate_digest(cfg, send_email=send_email)
    except Exception as exc:
        run_log = buffer.getvalue()
        flash(_friendly_generation_error(exc, run_log))
        app.logger.exception("digest generation failed")
        reports = _list_reports()
        digest_reports = [report for report in reports if report["kind"] == "洞察报告"]
        insight = _load_insight_dashboard()
        return render_template(
            "dashboard.html",
            cfg=cfg,
            reports=reports,
            latest_reports=digest_reports[:2],
            active_tab="insights",
            insight=insight,
            insight_source_types=INSIGHT_SOURCE_TYPES,
            env_path=ENV_PATH,
            rss_feeds=cfg.rss_feeds,
            arxiv_text="\n".join(cfg.arxiv_categories),
            search_text="\n".join(cfg.search_queries),
            has_model_api_key=bool(cfg.anthropic_api_key),
            has_smtp_password=bool(cfg.smtp_password),
            run_log=run_log,
        ), 500

    curated_name = Path(result["curated_path"]).name
    flash(f"报告已生成：{curated_name}")
    return redirect(url_for("dashboard", tab="insights"))


@app.post("/insights/refresh")
def refresh_insights():
    cfg = _load_config()
    records, source_label = _load_insight_records(cfg)
    pipeline = InsightPipeline(INSIGHT_DB_PATH)
    try:
        result = pipeline.refresh(records)
    finally:
        pipeline.close()
    flash(
        "洞察系统已刷新："
        f"数据源 {source_label}，采集 {result.fetched_articles} 条，新增事件 {result.new_events} 个，"
        f"更新事件 {result.updated_events} 个，预警 {result.alerts} 条。"
    )
    return redirect(url_for("dashboard", tab="insights"))


@app.get("/run")
def run_digest_get():
    return redirect(url_for("dashboard", tab="insights"))


@app.get("/reports/<path:filename>")
def report(filename: str):
    return send_from_directory(OUTPUT_DIR, filename)


@app.get("/insights/reports/latest.html")
def export_latest_insight_report():
    db = Database(INSIGHT_DB_PATH)
    try:
        reports = KnowledgeSearchService(db).search_reports(limit=1)
        if not reports:
            return Response("暂无可导出的系统报告。", status=404, mimetype="text/plain; charset=utf-8")
        report = reports[0]
        html = _report_html_document(report.title, _markdown_to_html(report.content_markdown))
        filename = f"ai_insight_report_{report.period_end or datetime.now().date().isoformat()}.html"
        return Response(
            html,
            mimetype="text/html; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    finally:
        db.close()


def _load_config() -> Config:
    load_dotenv(ENV_PATH, override=True)
    return Config.from_env()


def _list_reports() -> list[dict[str, str]]:
    OUTPUT_DIR.mkdir(exist_ok=True)
    reports = []
    for path in sorted(OUTPUT_DIR.glob("*.html"), key=lambda p: p.stat().st_mtime, reverse=True):
        stat = path.stat()
        reports.append({
            "name": path.name,
            "kind": "全量采集" if "_raw_" in path.name else "洞察报告",
            "display_name": _format_report_display_name(path.name, stat.st_mtime),
            "url": url_for("report", filename=path.name),
            "size": f"{stat.st_size / 1024:.1f} KB",
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
        })
    return reports


def _secret_value(form, name: str, current: str) -> str:
    value = form.get(name, "")
    return current if value == "" else value.strip()


def _secret_value_any(form, names: tuple[str, ...], current: str) -> str:
    for name in names:
        if name in form:
            return _secret_value(form, name, current)
    return current


def _text_value_any(form, names: tuple[str, ...], default: str = "") -> str:
    for name in names:
        if name in form:
            return form.get(name, "").strip()
    return default


def _int_value(form, name: str, default: int) -> int:
    value = form.get(name, "").strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _parse_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _parse_rss_feed_rows(form) -> list[dict[str, str]]:
    feeds = []
    names = form.getlist("rss_feed_name")
    urls = form.getlist("rss_feed_url")
    insight_enabled_values = form.getlist("rss_feed_insight_enabled")
    source_types = form.getlist("rss_feed_insight_source_type")
    for index, (name, url) in enumerate(zip(names, urls)):
        name = name.strip()
        url = url.strip()
        if name and url:
            source_type = source_types[index].strip() if index < len(source_types) else infer_source_type(name, url)
            enabled_raw = insight_enabled_values[index] if index < len(insight_enabled_values) else "true"
            feeds.append(
                {
                    "name": name,
                    "url": url,
                    "insight_enabled": enabled_raw == "true",
                    "insight_source_type": source_type or infer_source_type(name, url),
                }
            )
    return feeds


def _load_mock_articles() -> list[dict]:
    return json.loads(MOCK_ARTICLES_PATH.read_text(encoding="utf-8"))


def _load_insight_records(cfg: Config) -> tuple[list[dict], str]:
    records: list[dict] = []
    source_label = ""
    if cfg.enable_rss:
        records, source_label = _load_configured_rss_records(cfg)
    if records:
        return records, source_label
    return _load_mock_articles(), "本地 mock 样例（RSS 未采集到内容）"


def _load_configured_rss_records(cfg: Config) -> tuple[list[dict], str]:
    feeds = [feed for feed in cfg.rss_feeds if feed.get("insight_enabled", True)]
    if not feeds:
        return [], ""
    lookback_days = max(cfg.days_back, 14)
    news_items = rss_source.fetch(days_back=lookback_days, feeds=feeds, query_terms=None)
    strict_cutoff = datetime.now(timezone.utc) - timedelta(days=cfg.days_back)
    strict_items = [
        item
        for item in news_items
        if _news_in_cutoff(item, strict_cutoff) and _news_matches_query(item, cfg.search_queries)
    ]
    expanded_query_items = [item for item in news_items if _news_matches_query(item, cfg.search_queries)]

    if len(strict_items) >= min(8, cfg.max_total_news):
        selected_items = strict_items
        mode = f"配置中心 RSS（{cfg.days_back} 天 + 查询词）"
    elif expanded_query_items:
        selected_items = expanded_query_items
        mode = f"配置中心 RSS（扩展到 {lookback_days} 天 + 查询词）"
    else:
        selected_items = news_items
        mode = f"配置中心 RSS（扩展到 {lookback_days} 天，查询词未命中）"

    source_type_by_name = {
        feed["name"]: feed.get("insight_source_type") or infer_source_type(feed.get("name", ""), feed.get("url", ""))
        for feed in feeds
    }
    records = []
    for item in selected_items[: cfg.max_total_news]:
        records.append(
            {
                "title": item.title,
                "url": item.url,
                "source_name": item.source_name,
                "source_type": source_type_by_name.get(item.source_name) or infer_source_type(item.source_name, item.url),
                "published_at": item.published_at.isoformat() if item.published_at else "",
                "summary": item.description,
                "content": item.description,
                "keywords": _matched_query_terms(f"{item.title} {item.description}", cfg.search_queries),
                "entities": [],
            }
        )
    return records, f"{mode}（{len(records)} 条）"


def _matched_query_terms(text: str, query_terms: list[str]) -> list[str]:
    haystack = text.lower()
    return [term for term in _expand_query_terms(query_terms) if _term_matches(haystack, term)][:8]


def _news_in_cutoff(item, cutoff: datetime) -> bool:
    return item.published_at is None or item.published_at >= cutoff


def _news_matches_query(item, query_terms: list[str]) -> bool:
    terms = _expand_query_terms(query_terms)
    if not terms:
        return True
    text = f"{item.title} {item.description}".lower()
    return any(_term_matches(text, term) for term in terms)


def _expand_query_terms(query_terms: list[str]) -> list[str]:
    terms = []
    short_terms = {"ai", "llm", "rag", "ide", "mcp", "ci", "cd", "pr"}
    for query in query_terms:
        for part in re.split(r"[,，;；]+", query):
            part = part.strip().lower()
            if not part:
                continue
            terms.append(part)
            for token in part.split():
                if len(token) >= 3 or token in short_terms:
                    terms.append(token)
    return list(dict.fromkeys(terms))


def _term_matches(text: str, term: str) -> bool:
    if " " in term and term in text:
        return True
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None


def _load_insight_dashboard() -> dict:
    query = request.args.get("insight_query", "").strip()
    topic = request.args.get("insight_topic", "").strip()
    grade = request.args.get("insight_grade", "").strip()
    db = Database(INSIGHT_DB_PATH)
    try:
        search = KnowledgeSearchService(db)
        events = search.search_events(query=query or None, topic=topic or None, grade=grade or None, limit=20)
        reports = search.search_reports(limit=5)
        alerts = [_alert_card(dict(row)) for row in db.query("SELECT * FROM alerts ORDER BY created_at DESC LIMIT 8")]
        sources = [_source_card(dict(row)) for row in db.query("SELECT * FROM sources ORDER BY trust_score DESC, name LIMIT 10")]
        topic_rows = db.query(
            """
            SELECT topic AS name FROM events WHERE topic IS NOT NULL AND topic <> ''
            UNION
            SELECT subtopic AS name FROM events WHERE subtopic IS NOT NULL AND subtopic <> ''
            ORDER BY name
            """
        )
        stats = {
            "events": _scalar_count(db, "events"),
            "articles": _scalar_count(db, "articles"),
            "sources": _scalar_count(db, "sources"),
            "alerts": _scalar_count(db, "alerts"),
            "reports": _scalar_count(db, "reports"),
        }
        return {
            "filters": {"query": query, "topic": topic, "grade": grade},
            "stats": stats,
            "events": [_event_card(event, db) for event in events],
            "reports": [_report_card(report) for report in reports],
            "latest_report_html": _markdown_to_html(reports[0].content_markdown) if reports else "",
            "alerts": alerts,
            "sources": sources,
            "topic_options": [{"value": row["name"], "label": localize_topic(row["name"])} for row in topic_rows],
            "grade_options": ["S", "A", "B", "C", "D"],
        }
    finally:
        db.close()


def _scalar_count(db: Database, table: str) -> int:
    return int(db.query(f"SELECT COUNT(*) AS total FROM {table}")[0]["total"])


def _event_card(event, db: Database) -> dict:
    articles = db.get_articles_for_event(event.id)
    score_rows = db.query(
        """
        SELECT dimension, score, reason FROM event_score_details
        WHERE event_id = ?
        ORDER BY id DESC
        LIMIT 4
        """,
        (event.id,),
    )
    feedback_rows = db.query(
        """
        SELECT feedback_type, COUNT(*) AS total FROM user_feedback
        WHERE target_type = 'event' AND target_id = ?
        GROUP BY feedback_type
        """,
        (event.id,),
    )
    return {
        "id": event.id,
        "title": localize_title(event.title),
        "original_title": event.title,
        "summary": localize_event_summary(event.title, event.summary, event.topic, event.subtopic, event.main_keywords, event.source_count),
        "topic": localize_topic(event.topic),
        "subtopic": localize_topic(event.subtopic),
        "grade": event.grade or "-",
        "total_score": event.total_score,
        "scores": {
            "novelty": event.novelty_score,
            "credibility": event.credibility_score,
            "impact": event.impact_score,
            "relevance": event.relevance_score,
        },
        "score_reason": event.score_reason,
        "automation_level": event.automation_level,
        "engineering_stage": localize_stage(event.engineering_stage),
        "first_seen_at": _short_date(event.first_seen_at),
        "last_seen_at": _short_date(event.last_seen_at),
        "article_count": event.article_count,
        "source_count": event.source_count,
        "keywords": [localize_topic(keyword) for keyword in event.main_keywords[:6]],
        "entities": event.main_entities[:6],
        "articles": [
            {
                "title": localize_title(article.title),
                "url": article.url,
                "source_name": article.source_name,
                "source_type": localize_source_type(article.source_type),
                "published_at": _short_date(article.published_at),
            }
            for article in articles[:4]
        ],
        "score_details": [dict(row) for row in score_rows],
        "feedback": {row["feedback_type"]: row["total"] for row in feedback_rows},
    }


def _report_card(report) -> dict:
    return {
        "id": report.id,
        "title": report.title,
        "period": f"{report.period_start} 至 {report.period_end}",
        "summary": localize_report_line(report.summary),
        "created_at": _short_date(report.created_at),
        "top_events": report.top_events,
    }


def _alert_card(alert: dict) -> dict:
    return {
        **alert,
        "title": localize_alert_title(alert.get("title", "")),
        "message": localize_report_line(alert.get("message", "")),
        "severity_label": localize_severity(alert.get("severity", "")),
    }


def _source_card(source: dict) -> dict:
    return {
        **source,
        "source_type_label": localize_source_type(source.get("source_type", "")),
        "health_label": localize_health(source.get("health_status", "")),
    }


def _short_date(value: str) -> str:
    if not value:
        return "-"
    return value.replace("T", " ")[:16]


def _markdown_to_html(markdown: str) -> str:
    html_lines: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            html_lines.append("</ul>")
            in_list = False

    for raw_line in markdown.splitlines():
        line = localize_report_line(raw_line.strip())
        if not line:
            close_list()
            continue
        if line.startswith("### "):
            close_list()
            html_lines.append(f"<h4>{_inline_markdown(line[4:])}</h4>")
        elif line.startswith("## "):
            close_list()
            html_lines.append(f"<h3>{_inline_markdown(line[3:])}</h3>")
        elif line.startswith("# "):
            close_list()
            html_lines.append(f"<h2>{_inline_markdown(line[2:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            html_lines.append(f"<li>{_inline_markdown(line[2:])}</li>")
        else:
            close_list()
            html_lines.append(f"<p>{_inline_markdown(line)}</p>")
    close_list()
    return "\n".join(html_lines)


def _inline_markdown(text: str) -> str:
    escaped = html_tools.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2" target="_blank" rel="noreferrer">\1</a>',
        escaped,
    )
    return escaped


def _report_html_document(title: str, body_html: str) -> str:
    safe_title = html_tools.escape(title or "AI 技术洞察报告")
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <style>
    body {{
      margin: 0;
      background: #f5f7f6;
      color: #17202a;
      font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
      font-size: 14px;
      line-height: 1.65;
    }}
    main {{
      max-width: 960px;
      margin: 0 auto;
      padding: 28px 20px 44px;
    }}
    header {{
      border-bottom: 1px solid #dde5eb;
      margin-bottom: 18px;
      padding-bottom: 14px;
    }}
    h1, h2, h3, h4 {{ line-height: 1.35; }}
    h1 {{ margin: 0; font-size: 24px; }}
    h2 {{ margin-top: 20px; font-size: 20px; }}
    h3 {{ margin-top: 18px; font-size: 17px; }}
    h4 {{ margin-top: 14px; font-size: 15px; }}
    p {{ margin: 8px 0; }}
    ul {{ padding-left: 22px; }}
    a {{ color: #245b94; }}
    .meta {{ color: #617080; font-size: 12px; }}
    .content {{
      border: 1px solid #dde5eb;
      border-radius: 8px;
      background: #fff;
      padding: 18px;
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>{safe_title}</h1>
      <p class="meta">导出时间：{generated_at}</p>
    </header>
    <article class="content">
      {body_html}
    </article>
  </main>
</body>
</html>
"""


def _friendly_generation_error(exc: Exception, run_log: str) -> str:
    message = str(exc)
    if "missing required config: MODEL_API_KEY" in message or "missing required config: ANTHROPIC_API_KEY" in message:
        return "生成失败：请先在配置中心填写模型 API Key。本地运行时会保存到项目 .env。"
    if "WinError 10013" in run_log:
        return (
            "生成失败：当前运行环境无法访问外网，新闻源采集请求被系统网络权限拦截。"
            "请放行 Python 出站网络，或从本机终端直接运行 web.bat 后再生成。"
        )
    if message == "no news collected":
        return "生成失败：没有采集到新闻。请检查外网连接、数据源开关、RSS URL 和查询词配置。"
    return f"生成失败：{message}"


def _format_report_display_name(filename: str, modified_time: float) -> str:
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", filename)
    date_text = date_match.group(1) if date_match else datetime.fromtimestamp(modified_time).strftime("%Y-%m-%d")
    suffix = "全量采集" if "_raw_" in filename else "洞察报告"
    return f"{date_text} {suffix}"


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
