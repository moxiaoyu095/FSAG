# -*- coding: utf-8 -*-
from fastapi import APIRouter, HTTPException
from app.services.weather_service import analyze_weather_commodity

router = APIRouter()


@router.get("/{symbol}")
async def get_weather_analysis(symbol: str):
    try:
        result = await analyze_weather_commodity(symbol.upper())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Weather analysis failed: {str(e)}")
