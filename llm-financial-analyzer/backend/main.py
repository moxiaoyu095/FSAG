# -*- coding: utf-8 -*-
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import analysis, vote, prompt, auth
from app.api.routes import derivatives, weather

app = FastAPI(title="FSAG Financial Analyzer API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis.router,    prefix="/api/analysis",    tags=["analysis"])
app.include_router(derivatives.router, prefix="/api/derivatives", tags=["derivatives"])
app.include_router(weather.router,     prefix="/api/weather",     tags=["weather"])
app.include_router(vote.router,        prefix="/api/vote",        tags=["vote"])
app.include_router(prompt.router,      prefix="/api/prompt",      tags=["prompt"])
app.include_router(auth.router,        prefix="/api/auth",        tags=["auth"])


@app.get("/")
def root():
    return {"status": "ok", "message": "FSAG Financial Analyzer API v2.0"}


@app.get("/health")
def health():
    return {"status": "healthy"}