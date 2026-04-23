from dataclasses import dataclass


@dataclass(slots=True)
class AnalysisRecord:
    symbol: str
    score: float
