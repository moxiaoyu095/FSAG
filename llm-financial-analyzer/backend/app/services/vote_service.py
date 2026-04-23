from typing import Dict, List
from collections import defaultdict

_USER_VOTES: Dict[str, Dict[str, List[float]]] = defaultdict(dict)


def get_votes(username: str, symbol: str) -> dict:
    if not username:
        return {"symbol": symbol, "count": 0, "average": None, "votes": []}
    votes = _USER_VOTES[username].get(symbol, [])
    if not votes:
        return {"symbol": symbol, "count": 0, "average": None, "votes": []}
    avg = round(sum(votes) / len(votes), 1)
    return {"symbol": symbol, "count": len(votes), "average": avg, "votes": votes}


def submit_vote(username: str, symbol: str, score: float) -> dict:
    if not username:
        return {"error": "Username required"}
    if not (0 <= score <= 100):
        return {"error": "Score must be between 0 and 100"}
    if symbol not in _USER_VOTES[username]:
        _USER_VOTES[username][symbol] = []
    _USER_VOTES[username][symbol].append(score)
    return get_votes(username, symbol)