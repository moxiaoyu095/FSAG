"""BFF route: Voting"""

from fastapi import APIRouter, HTTPException, Request
from httpx import HTTPStatusError
from pydantic import BaseModel

from ..gateway.function_client import fn_client
from ..middleware.sanitizer import mask_error, sanitize

router = APIRouter()

def _get_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    return None

class VoteIn(BaseModel):
    symbol: str
    score: float


@router.get("/{symbol}")
async def get_votes(request: Request, symbol: str):
    try:
        data = await fn_client.get(f"/fn/vote/{symbol}", token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(exc))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Vote service unavailable")


@router.post("")
async def submit_vote(request: Request, body: VoteIn):
    try:
        data = await fn_client.post("/fn/vote", json_body=body.model_dump(), token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(exc))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Vote service unavailable")
