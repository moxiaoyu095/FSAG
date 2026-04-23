"""HMAC-SHA256 request verification for inter-service authentication.

The BFF gateway signs every request with a shared secret. This module
verifies that signature so that only the BFF can invoke serverless functions.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from app.core.security import verify_jwt

FUNCTION_SECRET: str = os.environ.get("FUNCTION_SECRET", "")
MAX_TIMESTAMP_DRIFT: int = 300  # 5 minutes — anti-replay window

_SKIP_PATHS = {"/health", "/docs", "/openapi.json"}


def _compute_signature(secret: str, timestamp: str, nonce: str, path: str, body: str) -> str:
    message = f"{timestamp}.{nonce}.{path}.{body}"
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


class HMACAuthMiddleware(BaseHTTPMiddleware):
    """Starlette middleware that rejects requests without a valid HMAC signature."""

    def __init__(self, app: ASGIApp, secret: str | None = None) -> None:
        super().__init__(app)
        self.secret = secret or FUNCTION_SECRET

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        if request.url.path in _SKIP_PATHS:
            return await call_next(request)

        if not self.secret:
            return JSONResponse(status_code=500, content={"error": "FUNCTION_SECRET not configured"})

        timestamp = request.headers.get("X-Function-Timestamp", "")
        nonce = request.headers.get("X-Function-Nonce", "")
        signature = request.headers.get("X-Function-Signature", "")

        if not all([timestamp, nonce, signature]):
            return JSONResponse(status_code=403, content={"error": "Missing authentication headers"})

        # Anti-replay: reject stale requests
        try:
            ts = int(timestamp)
        except ValueError:
            return JSONResponse(status_code=403, content={"error": "Invalid timestamp"})

        if abs(time.time() - ts) > MAX_TIMESTAMP_DRIFT:
            return JSONResponse(status_code=403, content={"error": "Request expired"})

        # Read body (FastAPI caches it so route handlers can still read it)
        body_bytes = await request.body()
        body_str = body_bytes.decode("utf-8", errors="replace")

        # Include path + query in signature for endpoint binding
        full_path = request.url.path
        if request.url.query:
            full_path += "?" + request.url.query

        expected = _compute_signature(self.secret, timestamp, nonce, full_path, body_str)

        if not hmac.compare_digest(signature, expected):
            return JSONResponse(status_code=403, content={"error": "Invalid signature"})

        # Pass parsed JWT claims
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            payload = verify_jwt(token)
            if payload:
                request.state.username = payload.get("sub")
        else:
            request.state.username = None

        return await call_next(request)
