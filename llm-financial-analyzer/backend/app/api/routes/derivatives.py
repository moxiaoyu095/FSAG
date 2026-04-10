# -*- coding: utf-8 -*-
from fastapi import APIRouter, HTTPException, Query
from app.services.derivatives_service import analyze_derivatives

router = APIRouter()


@router.get("/{symbol}")
async def get_derivatives_analysis(
    symbol: str,
    risk_free_rate: float = Query(0.05, ge=0, le=0.20),
):
    try:
        result = await analyze_derivatives(symbol.upper(), risk_free_rate)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Derivatives analysis failed: {str(e)}")
