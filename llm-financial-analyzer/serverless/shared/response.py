"""Standardised function response helpers."""

from __future__ import annotations

from typing import Any


def ok(data: Any = None, *, message: str = "success") -> dict:
    return {"status": "ok", "message": message, "data": data}


def fail(message: str, *, code: int = 400, detail: Any = None) -> dict:
    return {"status": "error", "message": message, "code": code, "detail": detail}
