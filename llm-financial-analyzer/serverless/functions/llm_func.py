"""Serverless function: Multi-model LLM Aggregated Analysis

Invokes multiple configured LLM adapters concurrently and returns
a weighted-vote aggregation. API keys are injected via environment
variables and never leave this function boundary.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.llm.aggregator import run_analysis
from app.llm.prompt_builder import build_prompt

router = APIRouter()


class LLMAnalyzeIn(BaseModel):
    report_text: str
    prompt_template: Optional[str] = None
    models: Optional[list[str]] = None


@router.post("/analyze")
async def handle_llm_analyze(body: LLMAnalyzeIn):
    prompt = build_prompt(template=body.prompt_template)
    try:
        result = await run_analysis(
            report_text=body.report_text,
            prompt=prompt,
            requested_models=body.models,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception:
        raise HTTPException(status_code=500, detail="LLM analysis processing error")
