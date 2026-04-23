"""HTTP client for invoking serverless functions with HMAC-SHA256 signing.

Every outgoing request is signed so the serverless layer can verify it
originated from the BFF and has not been tampered with.
"""

from __future__ import annotations

import hashlib
import hmac
import json as json_mod
import time
import uuid
from typing import Any, AsyncGenerator

import httpx

from ..config import settings


class FunctionClient:
    """Async HTTP client that transparently signs requests for the function layer."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.FUNCTION_BASE_URL,
            timeout=httpx.Timeout(settings.FUNCTION_TIMEOUT),
        )

    # ------------------------------------------------------------------
    # HMAC signing
    # ------------------------------------------------------------------
    @staticmethod
    def _sign(path: str, body: str) -> dict[str, str]:
        timestamp = str(int(time.time()))
        nonce = uuid.uuid4().hex
        message = f"{timestamp}.{nonce}.{path}.{body}"
        signature = hmac.new(
            settings.FUNCTION_SECRET.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()
        return {
            "X-Function-Timestamp": timestamp,
            "X-Function-Nonce": nonce,
            "X-Function-Signature": signature,
        }

    # ------------------------------------------------------------------
    # Generic call
    # ------------------------------------------------------------------
    async def call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any | None = None,
        token: str | None = None,
    ) -> dict:
        """Send a signed request to a serverless function and return the JSON response."""

        # Build body bytes (must be identical on both sides for HMAC)
        body_str = ""
        body_bytes: bytes | None = None
        headers: dict[str, str] = {}
        
        if token:
            headers["Authorization"] = f"Bearer {token}"

        if json_body is not None:
            body_str = json_mod.dumps(json_body, ensure_ascii=False, separators=(",", ":"))
            body_bytes = body_str.encode("utf-8")
            headers["Content-Type"] = "application/json"

        # Reconstruct full path including query string for signing
        full_path = path
        if params:
            # httpx will send the params in the order they are in the dict.
            # We must sign the exact same string that httpx generates.
            # We rely on dict order preservation.
            import urllib.parse
            qs = urllib.parse.urlencode(params, doseq=True)
            full_path = f"{path}?{qs}"

        headers.update(self._sign(full_path, body_str))

        resp = await self._client.request(
            method,
            full_path,
            content=body_bytes,
            headers=headers,
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Streaming call (SSE passthrough)
    # ------------------------------------------------------------------
    async def call_stream(
        self,
        method: str,
        path: str,
        *,
        json_body: Any | None = None,
        token: str | None = None,
    ) -> AsyncGenerator[bytes, None]:
        """Send a signed request and yield raw SSE bytes from the response stream."""

        body_str = ""
        body_bytes: bytes | None = None
        headers: dict[str, str] = {}
        
        if token:
            headers["Authorization"] = f"Bearer {token}"

        if json_body is not None:
            body_str = json_mod.dumps(json_body, ensure_ascii=False, separators=(",", ":"))
            body_bytes = body_str.encode("utf-8")
            headers["Content-Type"] = "application/json"

        headers.update(self._sign(path, body_str))

        async with self._client.stream(
            method,
            path,
            content=body_bytes,
            headers=headers,
        ) as resp:
            resp.raise_for_status()
            async for chunk in resp.aiter_bytes():
                yield chunk

    # ------------------------------------------------------------------
    # Convenience methods
    # ------------------------------------------------------------------
    async def get(self, path: str, *, params: dict[str, Any] | None = None, token: str | None = None) -> dict:
        return await self.call("GET", path, params=params, token=token)

    async def post(self, path: str, *, json_body: Any = None, token: str | None = None) -> dict:
        return await self.call("POST", path, json_body=json_body, token=token)

    async def post_stream(self, path: str, *, json_body: Any = None, token: str | None = None) -> AsyncGenerator[bytes, None]:
        async for chunk in self.call_stream("POST", path, json_body=json_body, token=token):
            yield chunk

    async def put(self, path: str, *, json_body: Any = None, token: str | None = None) -> dict:
        return await self.call("PUT", path, json_body=json_body, token=token)

    async def delete(self, path: str, *, token: str | None = None) -> dict:
        return await self.call("DELETE", path, token=token)


# Module-level singleton
fn_client = FunctionClient()
