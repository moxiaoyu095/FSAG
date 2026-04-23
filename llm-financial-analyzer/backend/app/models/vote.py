from dataclasses import dataclass


@dataclass(slots=True)
class VoteRecord:
    symbol: str
    score: float
