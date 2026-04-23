"""Serverless function: Financial News Feed

Fetches real-time news from 财联社 and provides LLM interpretation.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.news_service import fetch_cls_news, interpret_news

router = APIRouter()


@router.get("/feed")
async def get_news_feed(limit: int = Query(20, ge=1, le=50)):
    try:
        items = await fetch_cls_news(limit)
        return {"items": items, "count": len(items)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="News service unavailable") from exc


class InterpretRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)


@router.post("/interpret")
async def post_interpret(body: InterpretRequest):
    try:
        result = await interpret_news(body.content)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Interpretation failed") from exc
