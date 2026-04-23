"""News aggregation service — fetches flash news from 财联社 (CLS).

The CLS telegraph API is publicly accessible and returns real-time
financial news. We normalize responses into a consistent schema
and optionally attach LLM interpretations.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from typing import Any

import httpx

from app.core.config import settings
from app.services.explainer_service import generate_qwen_summary

logger = logging.getLogger(__name__)

# ── CLS (财联社) telegraph API ──────────────────────────────────

_CLS_BASE = "https://www.cls.cn/nodeapi/telegraphList"
_CLS_HEADERS = {
    "Referer": "https://www.cls.cn/telegraph",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
}

# Simple in-memory cache to avoid rapid re-fetching
_cache: dict[str, Any] = {"items": [], "ts": 0.0}
_CACHE_TTL = 30  # seconds


def _parse_cls_item(raw: dict[str, Any]) -> dict[str, Any]:
    content: str = raw.get("content") or raw.get("title") or ""
    clean = re.sub(r"<[^>]+>", "", content).strip()

    subjects = raw.get("subjects") or []
    tags = [s.get("subject_name", "") for s in subjects if s.get("subject_name")]

    raw_level = raw.get("level", "")
    if raw_level in ("A", "red"):
        level = "red"
    elif raw_level in ("B", "orange"):
        level = "orange"
    else:
        level = "normal"

    return {
        "id": str(raw.get("id", "")),
        "source": "cls",
        "source_name": "财联社",
        "title": raw.get("title") or clean[:60],
        "content": clean,
        "tags": tags,
        "level": level,
        "timestamp": raw.get("ctime", 0),
        "url": f"https://www.cls.cn/detail/{raw.get('id', '')}",
    }


async def fetch_cls_news(limit: int = 30) -> list[dict[str, Any]]:
    now = time.time()
    if _cache["items"] and now - _cache["ts"] < _CACHE_TTL:
        return _cache["items"][:limit]

    params = {
        "app": "CailianpressWeb",
        "os": "web",
        "sv": "8.4.6",
        "rn": str(min(limit, 50)),
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(_CLS_BASE, params=params, headers=_CLS_HEADERS)
            resp.raise_for_status()
            data = resp.json()

        rolls = data.get("data", {}).get("roll_data") or []
        items = [_parse_cls_item(r) for r in rolls if r.get("content") or r.get("title")]

        _cache["items"] = items
        _cache["ts"] = now
        return items[:limit]

    except Exception as exc:
        logger.warning("Failed to fetch CLS news: %s", exc)
        return _cache["items"][:limit] if _cache["items"] else []


# ── LLM interpretation ──────────────────────────────────────────

_NEWS_PROMPT = (
    "你是一位专业的金融市场分析师。"
    "请基于以下新闻快讯，用中文给出 80 到 150 字的简明解读，"
    "包括：对哪些市场/板块可能产生影响、影响方向（利好/利空/中性）、"
    "以及投资者应关注的关键点。不要复述原文。\n\n"
    "新闻原文：\n{content}"
)


async def interpret_news(content: str) -> dict[str, Any]:
    if not content.strip():
        return {"status": "error", "interpretation": None, "error": "Empty content"}

    prompt = _NEWS_PROMPT.format(content=content[:2000])
    result = await generate_qwen_summary(prompt)

    return {
        "status": result.get("status", "error"),
        "interpretation": result.get("summary"),
        "model": result.get("model"),
        "error": result.get("error"),
    }
