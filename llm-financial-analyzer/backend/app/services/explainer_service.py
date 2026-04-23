from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncGenerator

from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "你是一个高级资深财务分析研究员。"
    "在给定的量化结果数据和（如果存在的）10-K原文上下文信息基础上，写一段 180 到 300 字左右的投资判断（Data-to-Text）。"
    "内容要通俗易懂，结构化地提炼出盈利能力、异常财务指标、投资机会与核心风险。"
    "不要编造不存在的数据，不要下绝对的投资建议结论。适当地对用户传来的量化标的进行假设性反问。"
)

async def _fetch_rag_context(symbol: str) -> str:
    """ Future Feature: RAG integration for SEC 10-K/10-Q context searching.
    We would use LangChain or LlamaIndex here to query Milvus/Qdrant 
    for recent management discussions on anomalous metrics.
    """
    return ""

async def generate_qwen_summary(payload: str, symbol: str = "") -> dict[str, Any]:
    if not settings.QWEN_API_KEY:
        return {
            "status": "disabled",
            "provider": "qwen",
            "model": settings.QWEN_MODEL,
            "summary": None,
            "error": "QWEN_API_KEY not configured",
        }

    rag_summary = await _fetch_rag_context(symbol)
    augmented_payload = payload
    if rag_summary:
        augmented_payload = f"【最新财报/研报引述上下文】:\n{rag_summary}\n\n【实时计算系统数据】:\n{payload}"
        
    try:
        client = AsyncOpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
        )
        completion = await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.QWEN_MODEL,
                temperature=0.2,
                max_tokens=700,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": augmented_payload},
                ],
            ),
            timeout=settings.REQUEST_TIMEOUT,
        )
        text = completion.choices[0].message.content or ""
        return {
            "status": "completed",
            "provider": "qwen",
            "model": settings.QWEN_MODEL,
            "summary": text.strip(),
            "error": None,
        }
    except Exception as exc:
        return {
            "status": "error",
            "provider": "qwen",
            "model": settings.QWEN_MODEL,
            "summary": None,
            "error": str(exc),
        }


async def generate_qwen_summary_stream(payload: str) -> AsyncGenerator[str, None]:
    """Yield SSE-formatted events with streaming Qwen tokens.

    Event types:
        token  — a text chunk from the model
        done   — generation finished, includes full text
        error  — something went wrong
    """
    if not settings.QWEN_API_KEY:
        yield f"data: {json.dumps({'type': 'error', 'content': 'QWEN_API_KEY not configured'})}\n\n"
        return

    try:
        client = AsyncOpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
        )
        stream = await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.QWEN_MODEL,
                temperature=0.2,
                max_tokens=700,
                stream=True,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": payload},
                ],
            ),
            timeout=settings.REQUEST_TIMEOUT,
        )

        full_text = ""
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content
                full_text += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'content': full_text.strip()})}\n\n"

    except asyncio.CancelledError:
        logger.info("Qwen streaming cancelled by client")
        return
    except Exception as exc:
        logger.error("Qwen streaming failed: %s", exc)
        yield f"data: {json.dumps({'type': 'error', 'content': str(exc)})}\n\n"
