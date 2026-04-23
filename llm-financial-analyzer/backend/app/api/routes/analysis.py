from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.analysis_service import analyze_symbol, normalize_symbol
from app.services.explainer_service import generate_qwen_summary_stream

router = APIRouter()


@router.get("/{symbol}")
async def get_analysis(
    symbol: str,
    include_llm_summary: bool = Query(True, description="Call the configured Qwen model for a Chinese explanation."),
    demo_mode: bool = Query(False, description="Return stable synthetic presentation data instead of live Yahoo data."),
):
    try:
        normalized = normalize_symbol(symbol)
        return await analyze_symbol(
            normalized,
            include_llm_summary=include_llm_summary,
            demo_mode=demo_mode,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc


class ExplainStreamIn(BaseModel):
    payload: str = Field(..., min_length=1, max_length=10000)


@router.post("/explain-stream")
async def explain_stream(body: ExplainStreamIn, request: Request):
    """Stream Qwen LLM explanation as Server-Sent Events."""

    async def event_generator():
        async for event in generate_qwen_summary_stream(body.payload):
            if await request.is_disconnected():
                return
            yield event

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
