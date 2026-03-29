from typing import Dict, List

_VOTE_DB: Dict[str, List[float]] = {}


def get_votes(symbol: str) -> dict:
    votes = _VOTE_DB.get(symbol, [])
    if not votes:
        return {"symbol": symbol, "count": 0, "average": None, "votes": []}
    avg = round(sum(votes) / len(votes), 1)
    return {"symbol": symbol, "count": len(votes), "average": avg, "votes": votes}


def submit_vote(symbol: str, score: float) -> dict:
    if not (0 <= score <= 100):
        return {"error": "Score must be between 0 and 100"}
    if symbol not in _VOTE_DB:
        _VOTE_DB[symbol] = []
    _VOTE_DB[symbol].append(score)
    return get_votes(symbol)