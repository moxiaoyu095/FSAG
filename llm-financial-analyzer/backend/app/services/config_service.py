import asyncio
from typing import Any, Dict

# In future this would hit a DB/Redis or an external macro data API.
_RUNTIME_SECTOR_MULTIPLES: Dict[str, Dict[str, float]] = {
    "Technology": {"pe": 26.0, "pb": 6.0, "ev_ebitda": 18.0, "ps": 5.5},
    "Healthcare": {"pe": 22.0, "pb": 4.2, "ev_ebitda": 15.0, "ps": 4.0},
    "Financial Services": {"pe": 14.0, "pb": 1.6, "ev_ebitda": 10.0, "ps": 2.8},
    "Energy": {"pe": 12.0, "pb": 1.7, "ev_ebitda": 7.5, "ps": 1.4},
    "Utilities": {"pe": 17.0, "pb": 1.8, "ev_ebitda": 10.0, "ps": 2.2},
    "Real Estate": {"pe": 18.0, "pb": 1.5, "ev_ebitda": 13.0, "ps": 4.8},
    "Industrials": {"pe": 18.0, "pb": 2.8, "ev_ebitda": 12.0, "ps": 1.8},
    "Basic Materials": {"pe": 14.0, "pb": 2.1, "ev_ebitda": 8.5, "ps": 1.3},
    "Communication Services": {"pe": 20.0, "pb": 3.6, "ev_ebitda": 11.0, "ps": 2.6},
    "Consumer Cyclical": {"pe": 19.0, "pb": 3.2, "ev_ebitda": 11.0, "ps": 1.8},
    "Consumer Defensive": {"pe": 20.0, "pb": 4.1, "ev_ebitda": 12.0, "ps": 2.2},
}

_DEFAULT_MULTIPLES: Dict[str, float] = {"pe": 18.0, "pb": 2.5, "ev_ebitda": 11.0, "ps": 2.0}

async def refresh_macro_config():
    """Future: async worker that polls SPY/QQQ sector medians"""
    await asyncio.sleep(0.1)

def get_sector_multiples(sector: str) -> Dict[str, float]:
    """Returns dynamic multiples based on industry"""
    return _RUNTIME_SECTOR_MULTIPLES.get(sector, _DEFAULT_MULTIPLES)
