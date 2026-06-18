from datetime import datetime, timezone, timedelta
from html import escape
from src.sources import NewsItem

FONT_FAMILY = "'Microsoft YaHei', '微软雅黑', sans-serif"
FONT_LINK = "'Microsoft YaHei', '微软雅黑', sans-serif"
BASE = "10pt"
SMALL = "8.5pt"
TITLE = "12pt"
SECTION = "13pt"

BLUE = "#2b6cb0"
GREEN = "#276749"
GREEN_ACCENT = "#2f855a"
GREEN_LIGHT = "#f0fff4"
YELLOW = "#b7791f"
YELLOW_LIGHT = "#fffbeb"
TEAL = "#285e61"
TEAL_ACCENT = "#2c7a7b"
TEAL_LIGHT = "#e6fffa"
DARK = "#1a1a2e"
BODY = "#2d3748"
LIGHT = "#a0aec0"
BG = "#f7fafc"
WHITE = "#ffffff"


def build_html(digest: dict, date_str_cn: str = None) -> str:
    """Build curated HTML report from AI-refined digest."""
    if date_str_cn is None:
        beijing = datetime.now(timezone.utc) + timedelta(hours=8)
        date_str_cn = beijing.strftime("%Y 年 %m 月 %d 日")

    overview = digest.get("overview", "")
    sections = digest.get("sections", [])

    section_blocks = "\n".join(_build_section(s) for s in sections)

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;background:{BG};font-family:{FONT_FAMILY};font-size:{BASE};color:{BODY};line-height:1.5">
<table width="100%" cellpadding="0" cellspacing="0" style="background:{BG};padding:10px 0">
<tr><td align="center">
<table width="920" cellpadding="0" cellspacing="0" style="background:{WHITE}">
<!-- ======== 头部 ======== -->
<tr><td bgcolor="{DARK}" style="padding:18px 24px;text-align:center;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:18pt;color:{WHITE}"><b>AI技术洞察报告</b></font><br>
<font face="{FONT_FAMILY}" style="font-size:9pt;color:{LIGHT}">{date_str_cn} · 精选摘要</font>
</td></tr>
<!-- ======== 概览 ======== -->
<tr><td style="padding:14px 24px 6px;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:{TITLE};color:{BODY}"><b>📌 本期概览</b></font>
<hr style="border:0;border-top:1px solid #4299e1;margin:6px 0 10px">
<font face="{FONT_FAMILY}" style="font-size:{BASE};color:#4a5568;line-height:1.55">{overview}</font>
</td></tr>
{section_blocks}
<!-- ======== 底部 ======== -->
<tr><td style="padding:14px 24px;border-top:1px solid #e2e8f0;text-align:center;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:{SMALL};color:{LIGHT}">AI技术洞察报告 · 自动生成<br>数据来源: Hacker News · arXiv · RSS Feeds</font>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""


def build_raw_html(items: list[NewsItem], date_str_cn: str) -> str:
    """Build raw dump HTML showing all collected items grouped by source."""
    # Group by source
    sources: dict[str, list[NewsItem]] = {}
    for item in items:
        src = item.source_name or "Other"
        if src not in sources:
            sources[src] = []
        sources[src].append(item)

    source_blocks = []
    for src_name, src_items in sources.items():
        item_rows = []
        for item in src_items:
            desc = (item.description or "")[:300]
            published_at = _format_news_item_published_at(item)
            item_rows.append(f"""<tr>
<td style="padding:6px 0;border-bottom:1px solid #edf2f7;font-family:{FONT_FAMILY}">
<a href="{item.url}" style="font-size:{BASE};color:{BLUE};font-weight:600;text-decoration:none;font-family:{FONT_FAMILY}">{item.title}</a>
<font face="{FONT_FAMILY}" style="font-size:{BASE};color:#4a5568;display:block;margin-top:2px">{desc}</font>
<font face="{FONT_FAMILY}" style="font-size:{SMALL};color:{LIGHT};display:block;margin-top:2px">发布时间: {published_at}</font>
</td>
</tr>""")
        item_rows_html = "\n".join(item_rows)

        source_blocks.append(f"""<!-- 来源：{src_name} -->
<tr><td bgcolor="{GREEN}" style="padding:6px 24px;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:11pt;color:{WHITE}"><b>📂 {src_name}（{len(src_items)} 条）</b></font>
</td></tr>
<tr><td style="padding:0 24px;font-family:{FONT_FAMILY}">
<table width="100%" cellpadding="0" cellspacing="0">
{item_rows_html}
</table>
</td></tr>""")

    all_blocks = "\n".join(source_blocks)

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;background:{BG};font-family:{FONT_FAMILY};font-size:{BASE};color:{BODY};line-height:1.5">
<table width="100%" cellpadding="0" cellspacing="0" style="background:{BG};padding:10px 0">
<tr><td align="center">
<table width="920" cellpadding="0" cellspacing="0" style="background:{WHITE}">
<!-- ======== 头部 ======== -->
<tr><td bgcolor="{DARK}" style="padding:18px 24px;text-align:center;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:18pt;color:{WHITE}"><b>AI技术洞察报告</b></font><br>
<font face="{FONT_FAMILY}" style="font-size:9pt;color:{LIGHT}">{date_str_cn} · 全量采集（共 {len(items)} 条）</font>
</td></tr>
{all_blocks}
<!-- ======== 底部 ======== -->
<tr><td style="padding:14px 24px;border-top:1px solid #e2e8f0;text-align:center;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:{SMALL};color:{LIGHT}">AI技术洞察报告 · 全量采集<br>以上为 AI 精炼前采集到的全部新闻，按来源分组展示</font>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""


def _build_section(section: dict) -> str:
    name = section.get("name", "")
    columns = section.get("columns", [])

    # Different color schemes for different section types
    if "软件工程" in name or "开发" in name:
        header_bg = BLUE
        accent = BLUE
        light_bg = "#ebf8ff"
    elif "研发" in name or "范式" in name or "工程" in name:
        header_bg = GREEN
        accent = GREEN_ACCENT
        light_bg = GREEN_LIGHT
    elif "安全" in name:
        header_bg = TEAL
        accent = TEAL_ACCENT
        light_bg = TEAL_LIGHT
    else:
        header_bg = BLUE
        accent = BLUE
        light_bg = "#ebf8ff"

    col_blocks = "\n".join(_build_column(c, accent, light_bg) for c in columns if c.get("items"))
    if not col_blocks:
        return ""

    return f"""<!-- 板块：{name} -->
<tr><td bgcolor="{header_bg}" style="padding:7px 24px;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:{SECTION};color:{WHITE}"><b>{name}</b></font>
</td></tr>
{col_blocks}"""


def _build_column(col: dict, accent: str, light_bg: str) -> str:
    name = col.get("name", "")
    items = col.get("items", [])

    items_html = "\n".join(_build_item(i) for i in items)
    if not items_html:
        return ""

    return f"""<tr><td bgcolor="{light_bg}" style="padding:6px 24px 2px;font-family:{FONT_FAMILY}">
<font face="{FONT_FAMILY}" style="font-size:11pt;color:{accent}"><b>✦ {name}（{len(items)} 条）</b></font>
<hr style="border:0;border-top:1px solid {accent};margin:5px 0 6px">
</td></tr>
<tr><td style="padding:0 24px;font-family:{FONT_FAMILY}">
<table width="100%" cellpadding="0" cellspacing="0">
{items_html}
</table>
</td></tr>"""


def _build_item(item: dict) -> str:
    title = item.get("title", "")
    summary = item.get("summary", "")
    url = item.get("url", "#")
    source = item.get("source", "")
    published_at = item.get("published_at", "未知")
    verification = item.get("verification", {})
    badge = _build_verification_badge(verification)

    return f"""<tr>
<td style="padding:7px 0;border-bottom:1px solid #edf2f7;font-family:{FONT_FAMILY}">
<a href="{url}" style="font-size:{BASE};color:{BLUE};font-weight:600;text-decoration:none;font-family:{FONT_FAMILY}">{title}</a><br>
<font face="{FONT_FAMILY}" style="font-size:{BASE};color:#4a5568;line-height:1.5">{summary}</font><br>
<font face="{FONT_FAMILY}" style="font-size:{SMALL};color:{LIGHT}">来源: {source} · 发布时间: {published_at} · {badge}</font>
</td>
</tr>"""


def _build_verification_badge(verification: dict) -> str:
    status = verification.get("status", "warning")
    label = verification.get("label", "待核验")
    detail = escape(verification.get("detail", ""), quote=True)
    color = GREEN_ACCENT if status == "verified" else YELLOW
    bg = GREEN_LIGHT if status == "verified" else YELLOW_LIGHT
    return (
        f'<span title="{detail}" style="display:inline-block;padding:1px 6px;'
        f'border-radius:999px;background:{bg};color:{color};font-size:{SMALL};">'
        f'● {label}</span>'
    )


def _format_news_item_published_at(item: NewsItem) -> str:
    if not item.published_at:
        return "未知"
    value = item.published_at
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
