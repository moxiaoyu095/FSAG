"""BFF route: Financial News Feed

Proxies news requests to the serverless news function.
"""

from fastapi import APIRouter, HTTPException, Query
from httpx import HTTPStatusError
from pydantic import BaseModel, Field

from ..gateway.function_client import fn_client
from ..middleware.sanitizer import mask_error, sanitize

router = APIRouter()


@router.get("/feed")
async def get_news_feed(limit: int = Query(20, ge=1, le=50)):
    try:
        data = await fn_client.get("/fn/news/feed", params={"limit": str(limit)})
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=mask_error("News feed error"),
        ) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="News service unavailable")


class InterpretRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)


@router.post("/interpret")
async def interpret_news(body: InterpretRequest):
    try:
        data = await fn_client.call(
            "POST", "/fn/news/interpret",
            json_body={"content": body.content},
        )
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=mask_error("Interpretation error"),
        ) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Interpretation service unavailable")
