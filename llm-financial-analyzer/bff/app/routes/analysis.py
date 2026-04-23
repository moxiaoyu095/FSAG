"""BFF route: Financial Analysis

Proxies analysis requests to the serverless analysis function,
sanitises the response, and forwards it to the frontend.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from httpx import HTTPStatusError
from pydantic import BaseModel, Field

from ..gateway.function_client import fn_client
from ..middleware.sanitizer import mask_error, sanitize

router = APIRouter()

def _get_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    return None


@router.get("/{symbol}")
async def get_analysis(
    request: Request,
    symbol: str,
    include_llm_summary: bool = Query(True),
    demo_mode: bool = Query(False),
    override_wacc: float | None = Query(None),
    override_growth_rate: float | None = Query(None),
):
    try:
        params: dict[str, str | float] = {
            "include_llm_summary": str(include_llm_summary).lower(),
            "demo_mode": str(demo_mode).lower(),
        }
        if override_wacc is not None:
            params["override_wacc"] = override_wacc
        if override_growth_rate is not None:
            params["override_growth_rate"] = override_growth_rate
            
        data = await fn_client.get(
            f"/fn/analysis/{symbol}",
            params=params,
            token=_get_token(request)
        )
        return sanitize(data)
    except HTTPStatusError as exc:
        detail = exc.response.json().get("detail", "Analysis error")
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=mask_error(str(detail)),
        ) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Analysis service unavailable")


class ExplainStreamIn(BaseModel):
    payload: str = Field(..., min_length=1, max_length=10000)


@router.post("/explain-stream")
async def explain_stream(body: ExplainStreamIn, request: Request):
    """Proxy streaming Qwen explanation from the serverless layer."""
    try:
        async def event_proxy():
            async for chunk in fn_client.post_stream(
                "/fn/analysis/explain-stream",
                json_body={"payload": body.payload},
                token=_get_token(request)
            ):
                if await request.is_disconnected():
                    return
                yield chunk

        return StreamingResponse(
            event_proxy(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )
    except HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=mask_error("Explanation stream failed"),
        ) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Explanation stream unavailable")
