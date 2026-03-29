import uuid
from datetime import datetime
from typing import Dict, Optional

_PROMPTS: Dict[str, dict] = {
    "default": {
        "id": "default",
        "name": "Default Financial Analysis",
        "content": "Analyze the following financial report. Evaluate profitability, liquidity, solvency, growth trends, risk factors, and provide an investment recommendation. Be concise and structured.",
        "created_at": "2026-01-01T00:00:00",
    }
}


def get_prompts() -> list:
    return list(_PROMPTS.values())


def create_prompt(name: str, content: str) -> dict:
    pid = str(uuid.uuid4())[:8]
    item = {"id": pid, "name": name, "content": content, "created_at": datetime.utcnow().isoformat()}
    _PROMPTS[pid] = item
    return item


def update_prompt(pid: str, name: Optional[str], content: Optional[str]) -> Optional[dict]:
    if pid not in _PROMPTS:
        return None
    if name: _PROMPTS[pid]["name"] = name
    if content: _PROMPTS[pid]["content"] = content
    return _PROMPTS[pid]


def delete_prompt(pid: str) -> bool:
    if pid not in _PROMPTS:
        return False
    del _PROMPTS[pid]
    return True