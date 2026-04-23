# FSAG Investability Lab

FSAG Investability Lab is a public-data investment screening tool.
It does not claim to prove fraud. It scores whether an asset looks investable from the perspective of valuation, financial safety, quality, market regime, macro pressure and option-structure opportunities.

## What It Does

- Equities:
  - DCF, P/E, P/B, EV/EBITDA, P/S, Graham Number, dividend discount where applicable
  - Blended fair value and valuation gap
  - Value curve versus market price
  - Cash-flow quality, leverage, working-capital pressure and Beneish M-Score screening
- Index / ETF / futures / crypto / forex / bonds:
  - Tactical investability scoring from market regime, volatility, liquidity and macro pressure
  - Public-data limitations are surfaced explicitly when intrinsic value cannot be estimated reliably
- Options:
  - Nearest-expiry put-call parity scan
  - Conversion / reverse-conversion hints when a liquid mispricing is detected
- LLM layer:
  - Optional Qwen summary in Chinese
  - Used for explanation, not for the core score

## Stack

- Backend: FastAPI + yfinance + pandas
- Frontend: React + TypeScript + Vite
- Optional explanation layer: Qwen through DashScope OpenAI-compatible endpoint

## Local Run

### Backend

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend defaults to port `3000`.
Backend defaults to port `8000`.

## Docker

Development:

```bash
docker compose up --build
```

Production-style gateway:

```bash
docker compose -f docker-compose.prod.yml up --build
```

Notes:

- On this repo, frontend development mode proxies `/api` through Vite.
- Inside Docker, `BACKEND_URL` is injected as `http://backend:8000`.
- Outside Docker, the frontend defaults to `http://127.0.0.1:8000`.

## Environment

Copy `.env.example` to `.env`.

Important fields:

- `QWEN_API_KEY`
- `QWEN_MODEL`
- `QWEN_BASE_URL`

If `QWEN_API_KEY` is empty, the API still works and returns quantitative analysis, but the LLM explanation section is disabled.

## Main API

```http
GET /api/analysis/{symbol}?include_llm_summary=true
```

Example symbols:

- Stocks: `AAPL`
- ETF: `SPY`
- Index: `^GSPC`
- Futures: `GC=F`, `CL=F`
- Crypto: `BTC-USD`
- Forex: `EURUSD=X`

## Output Shape

The analysis response includes:

- `investability`
- `scores`
- `valuation`
- `fundamentals`
- `financial_risk`
- `macro`
- `arbitrage`
- `data_confidence`
- `llm_explanation`

## Known Limits

- Yahoo Finance can rate-limit requests.
  - The backend now surfaces this clearly as an upstream throttling error instead of pretending the symbol does not exist.
  - For production use, add request caching, mirrors or a local data store.
  - During development, `AAPL`, `BTC-USD` and `GC=F` fall back to demo payloads so the UI remains explorable.
- Equity analysis is the deepest path in the current MVP.
- Bonds and commodity curve/default analysis still need richer data than Yahoo exposes.
- Put-call parity results are indicative only and do not include fees, slippage, borrow cost or early exercise risk.

## Packaging Notes

Before pushing to GitHub:

- keep `.env` out of version control
- add screenshots of the dashboard and analysis page
- consider pinning backend dependency versions for your Python runtime
- if you keep Yahoo as the primary source, add a cache/proxy layer before public release
