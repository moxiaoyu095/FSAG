"""Serverless function: Voting"""

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from app.services.vote_service import get_votes, submit_vote

router = APIRouter()


class VoteIn(BaseModel):
    symbol: str
    score: float


def _get_username(request: Request) -> str:
    username = getattr(request.state, "username", None)
    if not username:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return username


@router.get("/{symbol}")
def handle_get_votes(request: Request, symbol: str):
    return get_votes(_get_username(request), symbol.upper())


@router.post("")
def handle_submit_vote(request: Request, body: VoteIn):
    return submit_vote(_get_username(request), body.symbol.upper(), body.score)
