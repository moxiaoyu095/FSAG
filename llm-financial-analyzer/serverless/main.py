"""Serverless Functions — Local Development Runner

In production each function under functions/ is deployed independently
to a serverless platform (Alibaba Cloud FC, AWS Lambda, etc.).
This runner mounts them all in a single FastAPI process for local dev.

IMPORTANT: This service binds to 127.0.0.1 only — it must NEVER be
exposed to the public internet. The BFF gateway is the sole entry point.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Load environment BEFORE any backend module touches pydantic settings
# ---------------------------------------------------------------------------
from dotenv import load_dotenv

_env_file = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_file, override=True)

# ---------------------------------------------------------------------------
# 2. Add the backend package to sys.path so functions can import app.*
# ---------------------------------------------------------------------------
_backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# ---------------------------------------------------------------------------
# 3. Build the application
# ---------------------------------------------------------------------------
from fastapi import FastAPI  # noqa: E402

from shared.auth_guard import HMACAuthMiddleware  # noqa: E402
from functions import (  # noqa: E402
    analysis_func,
    auth_func,
    llm_func,
    news_func,
    prompt_func,
    vote_func,
)

app = FastAPI(
    title="FSAG Serverless Functions (Local Dev)",
    docs_url=None,       # No public docs — internal only
    redoc_url=None,
)

# HMAC authentication — every request must be signed by the BFF
app.add_middleware(HMACAuthMiddleware, secret=os.environ.get("FUNCTION_SECRET", ""))

# Mount function routers
app.include_router(analysis_func.router, prefix="/fn/analysis", tags=["analysis"])
app.include_router(auth_func.router,     prefix="/fn/auth",     tags=["auth"])
app.include_router(vote_func.router,     prefix="/fn/vote",     tags=["vote"])
app.include_router(prompt_func.router,   prefix="/fn/prompt",   tags=["prompt"])
app.include_router(llm_func.router,      prefix="/fn/llm",      tags=["llm"])
app.include_router(news_func.router,     prefix="/fn/news",     tags=["news"])


@app.get("/health")
def health():
    return {"status": "healthy", "service": "serverless-functions"}
