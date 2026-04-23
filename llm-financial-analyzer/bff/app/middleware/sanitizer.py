"""Response sanitizer — strips sensitive data before it reaches the frontend.

Applied automatically by the BFF so that even if a serverless function
accidentally includes secrets in its response, they never leave the gateway.
"""

from __future__ import annotations

import re
from typing import Any

# Keys whose values must be removed (case-insensitive substring match)
_SENSITIVE_PATTERNS = {
    "api_key", "api_secret", "secret_key", "private_key",
    "password", "credential", "authorization",
}

# Keys that look sensitive but are intentionally returned to the frontend
_ALLOWED_KEYS = {"access_token", "token_type", "public_key", "client_public_key"}

# Regex patterns for accidental secret leaks inside string values
_REDACT_PATTERNS = [
    re.compile(r"\b(sk-[a-zA-Z0-9]{20,})\b"),          # OpenAI-style keys
    re.compile(r"\b(key-[a-zA-Z0-9]{20,})\b"),          # generic key-xxx
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),              # AWS access key IDs
    re.compile(r"\b(ghp_[a-zA-Z0-9]{36,})\b"),          # GitHub PATs
    re.compile(r"-----BEGIN (?:RSA )?PRIVATE KEY-----"), # PEM private keys
]


def _is_sensitive_key(key: str) -> bool:
    lower = key.lower()
    if lower in _ALLOWED_KEYS:
        return False
    return any(p in lower for p in _SENSITIVE_PATTERNS)


def _redact_string(value: str) -> str:
    for pattern in _REDACT_PATTERNS:
        value = pattern.sub("***REDACTED***", value)
    return value


def sanitize(data: Any) -> Any:
    """Recursively sanitize a response payload.

    - Removes dict keys that match sensitive patterns
    - Redacts accidental API-key strings embedded in values
    """
    if isinstance(data, dict):
        return {
            k: sanitize(v)
            for k, v in data.items()
            if not _is_sensitive_key(k)
        }
    if isinstance(data, list):
        return [sanitize(item) for item in data]
    if isinstance(data, str):
        return _redact_string(data)
    return data


def mask_error(detail: str) -> str:
    """Return a safe error message that does not expose internal paths or stack traces."""
    # Remove file paths (Windows & Unix)
    detail = re.sub(r"[A-Za-z]:\\[^\s\"']+", "[path]", detail)
    detail = re.sub(r"/[\w./-]+\.py", "[path]", detail)
    # Remove line numbers
    detail = re.sub(r"line \d+", "", detail, flags=re.IGNORECASE)
    # Truncate
    if len(detail) > 300:
        detail = detail[:300] + "…"
    return detail
