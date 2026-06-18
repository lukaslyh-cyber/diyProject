#!/usr/bin/env python3
"""
AI 技术洞察报告 — collect, summarize, verify, and output AI news HTML reports.
"""

import sys
import os

# Allow running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from src.config import Config
from src.sources import hackernews, arxiv, rss
from src.llm.claude import refine
from src.mailer.template import build_html, build_raw_html
from src.mailer.sender import send
from src.verifier import enrich_digest_with_source_metadata


def collect_news(cfg: Config) -> list:
    """Collect news from all configured sources."""
    all_items = []

    if cfg.enable_hackernews:
        all_items.extend(hackernews.fetch(
            days_back=cfg.days_back,
            queries=cfg.search_queries,
            min_points=cfg.hackernews_min_points,
            top_min_points=cfg.hackernews_top_min_points,
            hits_per_query=cfg.hackernews_hits_per_query,
        ))

    if cfg.enable_arxiv:
        all_items.extend(arxiv.fetch(
            days_back=cfg.days_back,
            max_results=cfg.arxiv_max_results,
            categories=cfg.arxiv_categories,
            query_terms=cfg.search_queries,
        ))

    if cfg.enable_rss:
        all_items.extend(rss.fetch(days_back=cfg.days_back, feeds=cfg.rss_feeds, query_terms=cfg.search_queries))

    # Limit total items to avoid excessive Claude API usage
    if len(all_items) > cfg.max_total_news:
        print(f"[Main] trimming from {len(all_items)} to {cfg.max_total_news}")
        all_items = all_items[: cfg.max_total_news]

    print(f"[Main] total news items collected: {len(all_items)}")
    return all_items


def generate_digest(cfg: Config | None = None, send_email: bool = False) -> dict:
    cfg = cfg or Config.from_env()

    print(f"[Main] model_name={cfg.claude_model}")
    print(f"[Main] model_base_url={cfg.anthropic_base_url}")

    if not cfg.anthropic_api_key:
        raise RuntimeError("missing required config: MODEL_API_KEY")

    from datetime import datetime, timezone, timedelta
    beijing = datetime.now(timezone.utc) + timedelta(hours=8)
    date_str = beijing.strftime("%Y-%m-%d")
    date_str_cn = beijing.strftime("%Y 年 %m 月 %d 日")

    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Collect news
    print("=" * 60)
    print("Step 1/4: Collecting news...")
    items = collect_news(cfg)

    if not items:
        raise RuntimeError("no news collected")

    # Step 2: Save raw data dump (all collected items before AI refinement)
    print("Step 2/4: Saving raw data dump...")
    raw_html = build_raw_html(items, date_str_cn)
    raw_path = os.path.join(output_dir, f"ai_weekly_digest_raw_{date_str}.html")
    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(raw_html)
    print(f"[Main] Raw dump saved: {raw_path}")

    # Step 3: Refine with the configured model API
    print("Step 3/4: Refining with configured model API...")
    digest = refine(cfg, items)
    print("Step 3.5/4: Verifying source URLs in child processes...")
    digest = enrich_digest_with_source_metadata(digest, items)

    # Step 4: Build curated HTML and save
    print("Step 4/4: Building curated HTML report...")
    html = build_html(digest, date_str_cn)
    curated_path = os.path.join(output_dir, f"ai_weekly_digest_{date_str}.html")
    with open(curated_path, "w", encoding="utf-8") as f:
        f.write(html)

    sections = digest.get("sections", [])
    columns_count = sum(len(s.get("columns", [])) for s in sections)
    total_items = sum(
        sum(len(c.get("items", [])) for c in s.get("columns", []))
        for s in sections
    )
    print(f"[Main] Curated report saved! Sections: {len(sections)}, Columns: {columns_count}, Items: {total_items}")
    print(f"[Main] Output:")
    print(f"       精选摘要: {curated_path}")
    print(f"       全量采集: {raw_path}")

    if send_email:
        send(cfg, f"AI 技术洞察报告 - {date_str_cn}", html)

    print("Done.")
    return {
        "curated_path": curated_path,
        "raw_path": raw_path,
        "sections": len(sections),
        "columns": columns_count,
        "items": total_items,
    }


def main():
    try:
        generate_digest(Config.from_env())
    except Exception as exc:
        print(f"[Main] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
