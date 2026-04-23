"""BFF (Backend For Frontend) Gateway

Public-facing API server that sits between the frontend and the serverless
function layer. It provides:

  1. Rate limiting          — per-IP token bucket
  2. Response sanitisation  — strips secrets, redacts API keys, masks errors
  3. HMAC request signing   — authenticates calls to serverless functions
  4. CORS management        — restricts origins

The BFF holds NO LLM API keys and NO database credentials.
All sensitive operations are delegated to the serverless function layer.
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

# Load BFF env before importing config
load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.config import settings  # noqa: E402
from app.middleware.rate_limiter import RateLimiterMiddleware  # noqa: E402
from app.routes import analysis, auth, news, prompt, vote  # noqa: E402

app = FastAPI(
    title="FSAG Investability Lab — BFF Gateway",
    version="2.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url=None,
)

# -- Middleware (applied bottom-up: last added = first executed) --

# CORS
origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting
app.add_middleware(
    RateLimiterMiddleware,
    rate_per_minute=settings.RATE_LIMIT_PER_MINUTE,
    burst=settings.RATE_LIMIT_BURST,
)

# -- Routes (same paths as the original backend for frontend compatibility) --
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(auth.router,     prefix="/api/auth",     tags=["auth"])
app.include_router(vote.router,     prefix="/api/vote",     tags=["vote"])
app.include_router(prompt.router,   prefix="/api/prompt",   tags=["prompt"])
app.include_router(news.router,     prefix="/api/news",     tags=["news"])


@app.get("/")
def root():
    return {"status": "ok", "message": "FSAG BFF Gateway"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "bff-gateway"}
