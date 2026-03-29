from fastapi import APIRouter
from pydantic import BaseModel
from app.services.vote_service import get_votes, submit_vote

router = APIRouter()


class VoteIn(BaseModel):
    symbol: str
    score: float


@router.get("/{symbol}")
def get_vote(symbol: str):
    return get_votes(symbol.upper())


@router.post("")
def post_vote(body: VoteIn):
    return submit_vote(body.symbol.upper(), body.score)