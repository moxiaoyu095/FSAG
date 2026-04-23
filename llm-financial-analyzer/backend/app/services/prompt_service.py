import uuid
from datetime import datetime, timezone
from typing import Dict, Optional
from collections import defaultdict

_USER_PROMPTS: Dict[str, Dict[str, dict]] = defaultdict(dict)

def _init_default(username: str):
    if "default" not in _USER_PROMPTS[username]:
        _USER_PROMPTS[username]["default"] = {
            "id": "default",
            "name": "Default Financial Analysis",
            "content": "Analyze the following financial report. Evaluate profitability, liquidity, solvency, growth trends, risk factors, and provide an investment recommendation. Be concise and structured.",
            "created_at": "2026-01-01T00:00:00+00:00",
        }

def get_prompts(username: str) -> list:
    if not username:
        return []
    _init_default(username)
    return list(_USER_PROMPTS[username].values())


def create_prompt(username: str, name: str, content: str) -> dict:
    if not username:
        raise ValueError("Username required")
    _init_default(username)
    pid = str(uuid.uuid4())[:8]
    item = {"id": pid, "name": name, "content": content, "created_at": datetime.now(timezone.utc).isoformat()}
    _USER_PROMPTS[username][pid] = item
    return item


def update_prompt(username: str, pid: str, name: Optional[str], content: Optional[str]) -> Optional[dict]:
    if not username or pid not in _USER_PROMPTS[username]:
        return None
    if name: _USER_PROMPTS[username][pid]["name"] = name
    if content: _USER_PROMPTS[username][pid]["content"] = content
    return _USER_PROMPTS[username][pid]


def delete_prompt(username: str, pid: str) -> bool:
    if not username or pid not in _USER_PROMPTS[username]:
        return False
    del _USER_PROMPTS[username][pid]
    return True