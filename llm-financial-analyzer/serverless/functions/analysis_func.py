"""Serverless function: Financial Analysis

Wraps the core analysis_service to provide market data analysis for a given symbol.
All data-fetching (yfinance) and optional LLM explanation happen here, keeping
API keys isolated inside the serverless environment.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.analysis_service import analyze_symbol, normalize_symbol
from app.services.explainer_service import generate_qwen_summary_stream

router = APIRouter()


@router.get("/{symbol}")
async def handle_analysis(
    symbol: str,
    include_llm_summary: bool = Query(True),
    demo_mode: bool = Query(False),
    override_wacc: float | None = Query(None),
    override_growth_rate: float | None = Query(None),
):
    try:
        normalized = normalize_symbol(symbol)
        return await analyze_symbol(
            normalized,
            include_llm_summary=include_llm_summary,
            demo_mode=demo_mode,
            override_wacc=override_wacc,
            override_growth_rate=override_growth_rate,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Analysis processing error") from exc


class ExplainStreamIn(BaseModel):
    payload: str = Field(..., min_length=1, max_length=10000)


@router.post("/explain-stream")
async def handle_explain_stream(body: ExplainStreamIn, request: Request):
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
