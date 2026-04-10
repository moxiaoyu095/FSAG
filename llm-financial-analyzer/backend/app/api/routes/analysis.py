from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from app.services.analysis_service import analyze_symbol

router = APIRouter()


class DCFParams(BaseModel):
    symbol: str
    dcf_growth: float = 0.10
    dcf_terminal: float = 0.03
    dcf_discount: float = 0.10
    dcf_years: int = 10


@router.get("/{symbol}")
async def get_analysis(
    symbol: str,
    dcf_growth: float = Query(0.10),
    dcf_terminal: float = Query(0.03),
    dcf_discount: float = Query(0.10),
    dcf_years: int = Query(10),
):
    try:
        result = await analyze_symbol(
            symbol.upper(), dcf_growth, dcf_terminal, dcf_discount, dcf_years
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")