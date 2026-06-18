from __future__ import annotations

import re
import time
from multiprocessing import get_context
from queue import Empty
from dataclasses import asdict
from datetime import datetime, timezone
from html import unescape
from typing import Any

import requests

from src.sources import NewsItem


VERIFY_TIMEOUT = 18
VERIFY_MAX_PROCESSES = 12
VERIFY_PROCESS_GRACE = 6


def enrich_digest_with_source_metadata(digest: dict, raw_items: list[NewsItem]) -> dict:
    """Attach source publish time and per-item verification status to a digest."""
    raw_by_url = {_normalise_url(item.url): item for item in raw_items if item.url}
    digest_items = list(_iter_digest_items(digest))
    verify_jobs = []

    for item in digest_items:
        raw_item = raw_by_url.get(_normalise_url(item.get("url", "")))
        if raw_item:
            item["_raw_item"] = raw_item
            item["published_at"] = _format_published_at(raw_item.published_at)
        else:
            item["published_at"] = "未知"
            item["verification"] = {
                "status": "warning",
                "label": "待核验",
                "detail": "未在原始采集数据中找到对应 URL",
            }

    for index, item in enumerate(digest_items):
        raw_item = item.get("_raw_item")
        if not raw_item:
            continue
        verify_jobs.append((
            index,
            {
                "url": item.get("url", ""),
                "digest_title": item.get("title", ""),
                "source": item.get("source", ""),
                "raw_item": asdict(raw_item),
            },
        ))

    if verify_jobs:
        for index, result in _run_verify_jobs(verify_jobs):
            digest_items[index]["verification"] = result

    for item in digest_items:
        item.pop("_raw_item", None)
        item.setdefault("verification", {
            "status": "warning",
            "label": "待核验",
            "detail": "未执行来源校验",
        })

    return digest


def _iter_digest_items(digest: dict):
    for section in digest.get("sections", []):
        for column in section.get("columns", []):
            for item in column.get("items", []):
                yield item


def _run_verify_jobs(verify_jobs: list[tuple[int, dict[str, Any]]]) -> list[tuple[int, dict[str, str]]]:
    """Run each source verification in its own child process."""
    context = get_context("spawn")
    pending = list(verify_jobs)
    running = []
    results = []

    while pending or running:
        while pending and len(running) < VERIFY_MAX_PROCESSES:
            index, payload = pending.pop(0)
            queue = context.Queue(maxsize=1)
            process = context.Process(target=_verify_process_entry, args=(payload, queue))
            try:
                process.start()
            except Exception as exc:
                _close_queue(queue)
                results.append((index, _warning(f"来源校验进程启动失败：{exc}")))
                continue
            running.append((index, process, queue, time.monotonic()))

        next_running = []
        for index, process, queue, started_at in running:
            process.join(timeout=0.05)
            if process.is_alive():
                if time.monotonic() - started_at > VERIFY_TIMEOUT + VERIFY_PROCESS_GRACE:
                    process.terminate()
                    process.join(timeout=1)
                    _close_queue(queue)
                    results.append((index, _warning("来源校验超时")))
                else:
                    next_running.append((index, process, queue, started_at))
                continue

            try:
                result = queue.get_nowait()
            except Empty:
                result = _warning("来源校验进程未返回结果")
            finally:
                _close_queue(queue)
            results.append((index, result))

        running = next_running

    return results


def _verify_process_entry(payload: dict[str, Any], queue) -> None:
    try:
        queue.put(_verify_one_source(payload))
    except Exception as exc:
        queue.put(_warning(f"来源校验进程异常：{exc}"))


def _verify_one_source(payload: dict[str, Any]) -> dict[str, str]:
    raw_item = payload["raw_item"]
    url = payload.get("url") or raw_item.get("url", "")
    original_title = raw_item.get("title", "")

    if not url:
        return _warning("缺少原文 URL")

    try:
        response = requests.get(
            url,
            timeout=VERIFY_TIMEOUT,
            allow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AI-Digest-Verifier/1.0)"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        return _warning(f"原文无法访问：{exc}")

    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type and "xml" not in content_type and "text/plain" not in content_type:
        return _verified("原文 URL 可访问")

    page_text = _html_to_text(response.text[:250000])
    if _title_matches(page_text, original_title):
        return _verified("原文可访问，标题与原始采集数据匹配")

    return _warning("原文可访问，但标题与原始采集数据匹配度不足")


def _title_matches(page_text: str, title: str) -> bool:
    tokens = _title_tokens(title)
    if not tokens:
        return True
    haystack = page_text.lower()
    matched = sum(1 for token in tokens if token in haystack)
    required = max(1, min(4, len(tokens) // 2))
    return matched >= required


def _title_tokens(title: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9][a-zA-Z0-9+\-.]{2,}", title.lower())
    stop_words = {"the", "and", "for", "with", "from", "that", "this", "into", "your", "using"}
    return [word for word in words if word not in stop_words]


def _html_to_text(html: str) -> str:
    text = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", html)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    return re.sub(r"\s+", " ", text)


def _normalise_url(url: str) -> str:
    return (url or "").strip().rstrip("/")


def _format_published_at(value: datetime | None) -> str:
    if not value:
        return "未知"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%d %H:%M UTC")


def _close_queue(queue) -> None:
    try:
        queue.close()
        queue.join_thread()
    except Exception:
        pass


def _verified(detail: str) -> dict[str, str]:
    return {"status": "verified", "label": "已验证", "detail": detail}


def _warning(detail: str) -> dict[str, str]:
    return {"status": "warning", "label": "待核验", "detail": detail}
