from __future__ import annotations

import hashlib
from copy import deepcopy
from typing import Any

PRICE_DATES = [
    "2025-05-30",
    "2025-06-27",
    "2025-07-25",
    "2025-08-29",
    "2025-09-26",
    "2025-10-31",
    "2025-11-28",
    "2025-12-26",
]

VALUE_DATES = [
    "2024-03-29",
    "2024-06-28",
    "2024-09-30",
    "2024-12-31",
    "2025-03-31",
    "2025-06-30",
    "2025-09-30",
]

EQUITY_SECTORS = [
    ("Technology", "Software - Infrastructure"),
    ("Healthcare", "Drug Manufacturers"),
    ("Financial Services", "Capital Markets"),
    ("Industrials", "Specialty Industrial Machinery"),
    ("Consumer Cyclical", "Internet Retail"),
    ("Communication Services", "Internet Content & Information"),
]

PRESET_PROFILES: dict[str, dict[str, Any]] = {
    "AAPL": {
        "name": "Apple Inc.",
        "asset_class": "equity",
        "quote_type": "EQUITY",
        "exchange": "NMS",
        "currency": "USD",
        "sector": "Technology",
        "industry": "Consumer Electronics",
        "country": "United States",
        "website": "https://www.apple.com",
        "employees": 161000,
        "price": 214.5,
    },
    "MSFT": {
        "name": "Microsoft Corporation",
        "asset_class": "equity",
        "quote_type": "EQUITY",
        "exchange": "NMS",
        "currency": "USD",
        "sector": "Technology",
        "industry": "Software - Infrastructure",
        "country": "United States",
        "website": "https://www.microsoft.com",
        "employees": 221000,
        "price": 427.8,
    },
    "TSLA": {
        "name": "Tesla, Inc.",
        "asset_class": "equity",
        "quote_type": "EQUITY",
        "exchange": "NMS",
        "currency": "USD",
        "sector": "Consumer Cyclical",
        "industry": "Auto Manufacturers",
        "country": "United States",
        "website": "https://www.tesla.com",
        "employees": 140473,
        "price": 178.4,
    },
    "SPY": {
        "name": "SPDR S&P 500 ETF Trust",
        "asset_class": "index",
        "quote_type": "ETF",
        "exchange": "PCX",
        "currency": "USD",
        "sector": "Index ETF",
        "industry": "Large Blend",
        "country": "United States",
        "website": "https://www.ssga.com",
        "employees": None,
        "price": 523.2,
    },
    "^GSPC": {
        "name": "S&P 500 Index",
        "asset_class": "index",
        "quote_type": "INDEX",
        "exchange": "SNP",
        "currency": "USD",
        "sector": "Broad Market",
        "industry": "Equity Index",
        "country": "United States",
        "website": None,
        "employees": None,
        "price": 5281.4,
    },
    "BTC-USD": {
        "name": "Bitcoin",
        "asset_class": "crypto",
        "quote_type": "CRYPTOCURRENCY",
        "exchange": "CCC",
        "currency": "USD",
        "sector": None,
        "industry": "Store of Value",
        "country": None,
        "website": "https://bitcoin.org",
        "employees": None,
        "price": 84200.0,
    },
    "ETH-USD": {
        "name": "Ethereum",
        "asset_class": "crypto",
        "quote_type": "CRYPTOCURRENCY",
        "exchange": "CCC",
        "currency": "USD",
        "sector": None,
        "industry": "Smart Contract Platform",
        "country": None,
        "website": "https://ethereum.org",
        "employees": None,
        "price": 3680.0,
    },
    "GC=F": {
        "name": "Gold Futures",
        "asset_class": "future",
        "quote_type": "FUTURE",
        "exchange": "CMX",
        "currency": "USD",
        "sector": None,
        "industry": "Precious Metals",
        "country": None,
        "website": None,
        "employees": None,
        "price": 2368.4,
    },
    "CL=F": {
        "name": "Crude Oil Futures",
        "asset_class": "future",
        "quote_type": "FUTURE",
        "exchange": "NYM",
        "currency": "USD",
        "sector": None,
        "industry": "Energy",
        "country": None,
        "website": None,
        "employees": None,
        "price": 81.3,
    },
    "EURUSD=X": {
        "name": "EUR/USD",
        "asset_class": "forex",
        "quote_type": "CURRENCY",
        "exchange": "CCY",
        "currency": "USD",
        "sector": None,
        "industry": "FX Major",
        "country": None,
        "website": None,
        "employees": None,
        "price": 1.084,
    },
}


def _score_block(score: float, rating: str, thesis: str) -> dict[str, Any]:
    return {"score": score, "rating": rating, "thesis": thesis}


def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _unit(symbol: str, salt: str) -> float:
    digest = hashlib.sha256(f"{symbol}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:12], 16) / float(16**12 - 1)


def _span(symbol: str, salt: str, low: float, high: float) -> float:
    return low + (high - low) * _unit(symbol, salt)


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


def _copy_profile(profile: dict[str, Any]) -> dict[str, Any]:
    return deepcopy(profile)


def _infer_profile(symbol: str) -> dict[str, Any]:
    key = symbol.upper()
    if key.startswith("^"):
        return {
            "name": f"{key} Index",
            "asset_class": "index",
            "quote_type": "INDEX",
            "exchange": "INDX",
            "currency": "USD",
            "sector": "Broad Market",
            "industry": "Equity Index",
            "country": "United States",
            "website": None,
            "employees": None,
            "price": _round(_span(key, "price", 1800.0, 8500.0), 1),
        }
    if key.endswith("=F"):
        return {
            "name": f"{key} Futures",
            "asset_class": "future",
            "quote_type": "FUTURE",
            "exchange": "CMX",
            "currency": "USD",
            "sector": None,
            "industry": "Commodity Future",
            "country": None,
            "website": None,
            "employees": None,
            "price": _round(_span(key, "price", 42.0, 2450.0), 2),
        }
    if key.endswith("=X"):
        return {
            "name": key.replace("=X", ""),
            "asset_class": "forex",
            "quote_type": "CURRENCY",
            "exchange": "CCY",
            "currency": "USD",
            "sector": None,
            "industry": "FX Cross",
            "country": None,
            "website": None,
            "employees": None,
            "price": _round(_span(key, "price", 0.61, 1.42), 4),
        }
    if key.endswith("-USD"):
        return {
            "name": key.replace("-USD", ""),
            "asset_class": "crypto",
            "quote_type": "CRYPTOCURRENCY",
            "exchange": "CCC",
            "currency": "USD",
            "sector": None,
            "industry": "Digital Asset",
            "country": None,
            "website": None,
            "employees": None,
            "price": _round(_span(key, "price", 0.18, 92000.0), 2),
        }

    sector, industry = EQUITY_SECTORS[int(_span(key, "sector", 0, len(EQUITY_SECTORS) - 0.0001))]
    return {
        "name": f"{key} Holdings",
        "asset_class": "equity",
        "quote_type": "EQUITY",
        "exchange": "NMS",
        "currency": "USD",
        "sector": sector,
        "industry": industry,
        "country": "United States",
        "website": f"https://www.{key.lower()}.com",
        "employees": int(_span(key, "employees", 4500, 160000)),
        "price": _round(_span(key, "price", 18.0, 460.0), 2),
    }


def _price_curve(symbol: str, current: float, asset_class: str) -> list[dict[str, Any]]:
    if asset_class == "crypto":
        start_ratio = _span(symbol, "curve_start", 0.58, 0.78)
        noise_scale = 0.05
    elif asset_class in {"future", "forex"}:
        start_ratio = _span(symbol, "curve_start", 0.82, 0.97)
        noise_scale = 0.018
    else:
        start_ratio = _span(symbol, "curve_start", 0.72, 0.94)
        noise_scale = 0.03

    start = current * start_ratio
    points: list[dict[str, Any]] = []
    count = len(PRICE_DATES)
    for index, date in enumerate(PRICE_DATES):
        progress = index / max(count - 1, 1)
        noise = (_span(symbol, f"price_noise_{index}", -1.0, 1.0)) * current * noise_scale
        value = start + (current - start) * progress + noise
        if index == count - 1:
            value = current
        points.append({"date": date, "price": _round(max(value, current * 0.2), 2)})
    return points


def _returns_from_curve(curve: list[dict[str, Any]]) -> dict[str, float]:
    prices = [float(point["price"]) for point in curve]
    current = prices[-1]
    return {
        "1m": _round((current / prices[-2] - 1) * 100, 2),
        "3m": _round((current / prices[-4] - 1) * 100, 2),
        "6m": _round((current / prices[1] - 1) * 100, 2),
        "1y": _round((current / prices[0] - 1) * 100, 2),
    }


def _summary_text(symbol: str, rating: str, asset_class: str, gap_pct: float | None, safety_score: float) -> str:
    if asset_class == "equity" and gap_pct is not None:
        return (
            f"Demo mode summary for {symbol}. The engine treats the name as {rating.lower()}, "
            f"with a fair value gap of {gap_pct:+.1f}% and a financial safety score of {safety_score:.0f}. "
            "Use it as a presentation sample, not as a live investment recommendation."
        )
    return (
        f"Demo mode summary for {symbol}. The setup is scored from market regime, macro pressure and "
        f"tradability signals, and currently screens as {rating.lower()}. Use it as a presentation sample."
    )


def _valuation_curve(symbol: str, current: float, base_value: float) -> list[dict[str, Any]]:
    current_start = current * _span(symbol, "market_start_ratio", 0.76, 0.94)
    value_start = base_value * _span(symbol, "intrinsic_start_ratio", 0.82, 0.96)
    bear_discount = _span(symbol, "bear_discount", 0.1, 0.16)
    bull_premium = _span(symbol, "bull_premium", 0.08, 0.15)
    points: list[dict[str, Any]] = []
    count = len(VALUE_DATES)
    for index, date in enumerate(VALUE_DATES):
        progress = index / max(count - 1, 1)
        market_price = current_start + (current - current_start) * progress
        intrinsic_value = value_start + (base_value - value_start) * progress
        market_price += (_span(symbol, f"value_market_noise_{index}", -0.018, 0.018)) * current
        intrinsic_value += (_span(symbol, f"value_noise_{index}", -0.012, 0.012)) * base_value
        if index == count - 1:
            market_price = current
            intrinsic_value = base_value
        points.append(
            {
                "date": date,
                "intrinsic_value": _round(intrinsic_value, 2),
                "market_price": _round(market_price, 2),
                "bear_value": _round(intrinsic_value * (1 - bear_discount), 2),
                "bull_value": _round(intrinsic_value * (1 + bull_premium), 2),
            }
        )
    return points


def _recommendation(score: float, asset_class: str) -> str:
    if asset_class == "equity":
        if score >= 78:
            return "High conviction"
        if score >= 65:
            return "Selective buy"
        if score >= 50:
            return "Watchlist"
        return "Avoid / deep due diligence"
    if score >= 75:
        return "Tactical long bias"
    if score >= 60:
        return "Selective"
    if score >= 45:
        return "Watchlist"
    return "Avoid / hedge"


def _build_equity_demo(symbol: str, profile: dict[str, Any]) -> dict[str, Any]:
    current = float(profile["price"])
    curve = _price_curve(symbol, current, "equity")
    returns = _returns_from_curve(curve)
    shares = int(_span(symbol, "shares", 900_000_000, 7_200_000_000))
    revenue = current * shares * _span(symbol, "revenue_multiple", 1.2, 3.6)
    ocf_margin = _span(symbol, "ocf_margin", 0.17, 0.34)
    fcf_margin = _clip(ocf_margin - _span(symbol, "capex_gap", 0.04, 0.1), 0.08, 0.28)
    operating_cashflow = revenue * ocf_margin
    free_cashflow = revenue * fcf_margin
    capex = free_cashflow - operating_cashflow
    investing_cashflow = capex * _span(symbol, "investing_scale", 0.9, 1.45)
    financing_cashflow = -free_cashflow * _span(symbol, "financing_scale", 0.8, 1.45)
    valuation_gap_pct = _round(_span(symbol, "valuation_gap", -14.0, 18.0), 2)
    blended_fair_value = current * (1 + valuation_gap_pct / 100)
    quality = _round(_span(symbol, "quality", 60.0, 90.0), 1)
    safety = _round(_span(symbol, "safety", 52.0, 88.0), 1)
    market = _round(_span(symbol, "market", 54.0, 84.0), 1)
    macro = _round(_span(symbol, "macro", 26.0, 60.0), 1)
    arbitrage = _round(_span(symbol, "arbitrage", 34.0, 66.0), 1)
    valuation_score = _round(55 + valuation_gap_pct * 1.1, 1)
    confidence = _round(_span(symbol, "confidence", 72.0, 88.0), 1)
    total_score = _round(
        valuation_score * 0.30
        + quality * 0.22
        + safety * 0.22
        + market * 0.12
        + macro * 0.08
        + arbitrage * 0.06,
        1,
    )
    rating = _recommendation(total_score, "equity")
    thesis = (
        f"Current price {current:.2f}; blended fair value gap {valuation_gap_pct:+.1f}%. "
        f"Quality and balance-sheet signals keep the name in {rating.lower()} territory."
    )

    dcf_value = blended_fair_value * _span(symbol, "method_dcf", 1.02, 1.08)
    pe_value = blended_fair_value * _span(symbol, "method_pe", 0.95, 1.03)
    pb_value = blended_fair_value * _span(symbol, "method_pb", 0.88, 0.97)
    ev_value = blended_fair_value * _span(symbol, "method_ev", 0.99, 1.06)
    graham_value = blended_fair_value * _span(symbol, "method_graham", 0.9, 1.02)
    comparison_curve = _valuation_curve(symbol, current, blended_fair_value)
    ma50 = current * _span(symbol, "ma50", 0.94, 1.03)
    ma200 = current * _span(symbol, "ma200", 0.82, 0.99)
    vol = _round(_span(symbol, "vol", 18.0, 42.0), 2)
    drawdown = _round(-_span(symbol, "drawdown", 8.0, 28.0), 2)
    day_change_pct = _round(_span(symbol, "day_change", -2.4, 2.9), 2)
    prev_close = current / (1 + day_change_pct / 100)

    risk_signals = [
        {
            "title": "Cash conversion checked",
            "detail": "Operating cash flow remains the main anchor in demo mode and still covers reported profit quality.",
            "severity": "low" if safety >= 72 else "moderate",
            "category": "cash-flow",
        },
        {
            "title": "Working-capital drift worth tracking",
            "detail": "Receivable and inventory assumptions are normalized, so any real deployment still needs statement-level verification.",
            "severity": "moderate",
            "category": "working-capital",
        },
        {
            "title": "Presentation mode only",
            "detail": "This payload is synthetic and designed to demonstrate the scoring surface, not to replace diligence.",
            "severity": "moderate",
            "category": "scope",
        },
    ]

    return {
        "symbol": symbol,
        "name": profile["name"],
        "asset_class": "equity",
        "quote_type": profile["quote_type"],
        "exchange": profile["exchange"],
        "currency": profile["currency"],
        "snapshot": {
            "sector": profile["sector"],
            "industry": profile["industry"],
            "country": profile["country"],
            "website": profile["website"],
            "employees": profile["employees"],
            "summary": "Synthetic demo payload for product presentation and UI validation.",
        },
        "market": {
            "current": _round(current, 2),
            "change": _round(current - prev_close, 2),
            "change_pct": day_change_pct,
            "open": _round(prev_close * _span(symbol, "open", 0.993, 1.01), 2),
            "prev_close": _round(prev_close, 2),
            "day_high": _round(current * _span(symbol, "high", 1.004, 1.018), 2),
            "day_low": _round(current * _span(symbol, "low", 0.982, 0.997), 2),
            "week52_high": _round(current * _span(symbol, "yhigh", 1.06, 1.2), 2),
            "week52_low": _round(current * _span(symbol, "ylow", 0.66, 0.84), 2),
            "volume": int(_span(symbol, "volume", 6_000_000, 88_000_000)),
            "avg_volume_30d": int(_span(symbol, "avg_volume", 7_000_000, 72_000_000)),
            "currency": profile["currency"],
            "returns_pct": returns,
            "annualized_volatility_pct": vol,
            "max_drawdown_pct": drawdown,
            "ma50": _round(ma50, 2),
            "ma200": _round(ma200, 2),
            "regime": "constructive" if market >= 60 else "neutral",
            "price_curve": curve,
        },
        "scores": {
            "valuation": _round(valuation_score, 1),
            "quality": quality,
            "financial_safety": safety,
            "market": market,
            "macro": macro,
            "arbitrage": arbitrage,
            "confidence": confidence,
        },
        "investability": _score_block(total_score, rating, thesis),
        "valuation": {
            "score": _round(valuation_score, 1),
            "blended_fair_value": _round(blended_fair_value, 2),
            "valuation_gap_pct": valuation_gap_pct,
            "bands": {
                "bear": _round(blended_fair_value * 0.9, 2),
                "base": _round(blended_fair_value, 2),
                "bull": _round(blended_fair_value * 1.11, 2),
            },
            "methods": [
                {
                    "key": "dcf",
                    "label": "DCF",
                    "fair_value": _round(dcf_value, 2),
                    "weight": 0.32,
                    "detail": "Free cash flow discounted with a normalized presentation discount rate.",
                    "inputs": {
                        "growth_rate": _round(_span(symbol, "dcf_growth", 0.04, 0.11), 3),
                        "discount_rate": _round(_span(symbol, "dcf_discount", 0.086, 0.12), 3),
                        "terminal_rate": _round(_span(symbol, "dcf_terminal", 0.02, 0.033), 3),
                    },
                },
                {
                    "key": "pe",
                    "label": "P/E Relative Value",
                    "fair_value": _round(pe_value, 2),
                    "weight": 0.2,
                    "detail": "Sector-normalized earnings multiple.",
                    "inputs": {
                        "eps": _round(_span(symbol, "eps", 2.2, 14.0), 2),
                        "sector_pe": _round(_span(symbol, "sector_pe", 14.0, 29.0), 1),
                    },
                },
                {
                    "key": "pb",
                    "label": "P/B Relative Value",
                    "fair_value": _round(pb_value, 2),
                    "weight": 0.14,
                    "detail": "Book-value anchored fair price.",
                    "inputs": {
                        "book_value_per_share": _round(_span(symbol, "bvps", 8.0, 58.0), 2),
                        "sector_pb": _round(_span(symbol, "sector_pb", 1.4, 7.0), 1),
                    },
                },
                {
                    "key": "ev_ebitda",
                    "label": "EV/EBITDA",
                    "fair_value": _round(ev_value, 2),
                    "weight": 0.2,
                    "detail": "Enterprise-value framework with normalized sector multiples.",
                    "inputs": {
                        "ebitda": int(revenue * _span(symbol, "ebitda_margin", 0.16, 0.34)),
                        "sector_multiple": _round(_span(symbol, "sector_ev", 8.0, 18.0), 1),
                    },
                },
                {
                    "key": "graham",
                    "label": "Graham Formula",
                    "fair_value": _round(graham_value, 2),
                    "weight": 0.14,
                    "detail": "Conservative value anchor used as a downside cross-check.",
                    "inputs": {
                        "eps": _round(_span(symbol, "graham_eps", 2.0, 13.0), 2),
                        "growth": _round(_span(symbol, "graham_growth", 0.04, 0.12), 3),
                    },
                },
            ],
            "comparison_curve": comparison_curve,
        },
        "fundamentals": {
            "ratios": [
                {"label": "Current ratio", "value": _round(_span(symbol, "current_ratio", 0.92, 2.3), 2)},
                {"label": "Quick ratio", "value": _round(_span(symbol, "quick_ratio", 0.84, 2.0), 2)},
                {"label": "Cash ratio", "value": _round(_span(symbol, "cash_ratio", 0.18, 0.82), 2)},
                {"label": "Debt / Assets", "value": _round(_span(symbol, "debt_assets", 0.12, 0.54), 2)},
                {"label": "Debt / Equity", "value": _round(_span(symbol, "debt_equity", 0.2, 1.85), 2)},
                {"label": "Net debt / EBITDA", "value": _round(_span(symbol, "net_debt_ebitda", -0.4, 2.6), 2)},
                {"label": "Gross margin", "value": _round(_span(symbol, "gross_margin", 26.0, 72.0), 2), "suffix": "%"},
                {"label": "Profit margin", "value": _round(_span(symbol, "profit_margin", 7.0, 31.0), 2), "suffix": "%"},
                {"label": "OCF margin", "value": _round(ocf_margin * 100, 2), "suffix": "%"},
                {"label": "FCF margin", "value": _round(fcf_margin * 100, 2), "suffix": "%"},
                {"label": "OCF / Net income", "value": _round(_span(symbol, "ocf_income", 0.86, 1.28), 2)},
                {"label": "Accrual ratio", "value": _round(_span(symbol, "accrual_ratio", -0.08, 0.06), 3)},
                {"label": "Receivable days", "value": _round(_span(symbol, "receivable_days", 22.0, 88.0), 1)},
                {"label": "Inventory days", "value": _round(_span(symbol, "inventory_days", 8.0, 92.0), 1)},
                {"label": "Beneish M-score", "value": _round(_span(symbol, "beneish", -2.8, -1.7), 2)},
            ],
            "cash_flows": {
                "operating_cashflow": int(operating_cashflow),
                "investing_cashflow": int(investing_cashflow),
                "financing_cashflow": int(financing_cashflow),
                "capital_expenditure": int(capex),
                "free_cashflow": int(free_cashflow),
            },
        },
        "financial_risk": {
            "score": safety,
            "level": "low" if safety >= 72 else "moderate" if safety >= 55 else "high",
            "signals": risk_signals,
        },
        "macro": {
            "score": macro,
            "pressures": [
                {"factor": "Rates", "pressure": _round(_span(symbol, "macro_rates", 42.0, 82.0), 1), "note": "Normalized rate sensitivity for demo mode."},
                {"factor": "Regulation", "pressure": _round(_span(symbol, "macro_reg", 28.0, 76.0), 1), "note": "Sector-level policy exposure in demo mode."},
                {"factor": "Supply Chain", "pressure": _round(_span(symbol, "macro_supply", 24.0, 78.0), 1), "note": "Operational dependence normalized from sector template."},
                {"factor": "Geopolitics", "pressure": _round(_span(symbol, "macro_geo", 30.0, 82.0), 1), "note": "Cross-border exposure estimate for presentation."},
            ],
        },
        "arbitrage": {
            "score": arbitrage,
            "status": "available" if arbitrage >= 45 else "limited",
            "note": "Indicative parity scan on synthetic option snapshots.",
            "opportunities": [
                {
                    "strategy": "reverse conversion" if _unit(symbol, "arb_dir") > 0.5 else "conversion",
                    "expiry": "2026-04-17",
                    "strike": _round(current * _span(symbol, "arb_strike", 0.94, 1.04), 2),
                    "market_gap": _round(_span(symbol, "arb_gap_abs", -1.6, 1.9), 2),
                    "gap_pct_of_spot": _round(_span(symbol, "arb_gap_pct", -0.82, 0.91), 2),
                    "liquidity_proxy": int(_span(symbol, "arb_liq", 2400, 18000)),
                    "detail": "Indicative put-call parity gap before fees, carry and dividend adjustments.",
                }
            ],
        },
        "data_confidence": {
            "score": confidence,
            "detail": {
                "info_depth": 6,
                "history_points": len(curve),
                "valuation_methods": 5,
                "arbitrage_signals": 1,
            },
        },
        "options": ["2026-04-17", "2026-05-15"],
        "llm_explanation": {
            "status": "completed",
            "provider": "qwen",
            "model": "demo",
            "summary": _summary_text(symbol, rating, "equity", valuation_gap_pct, safety),
            "error": None,
        },
    }


def _build_generic_demo(symbol: str, profile: dict[str, Any]) -> dict[str, Any]:
    asset_class = profile["asset_class"]
    current = float(profile["price"])
    curve = _price_curve(symbol, current, asset_class)
    returns = _returns_from_curve(curve)
    vol_ranges = {
        "index": (12.0, 26.0),
        "crypto": (38.0, 72.0),
        "future": (14.0, 34.0),
        "forex": (6.0, 18.0),
        "bond": (4.0, 14.0),
    }
    drawdown_ranges = {
        "index": (6.0, 18.0),
        "crypto": (18.0, 38.0),
        "future": (6.0, 16.0),
        "forex": (2.0, 10.0),
        "bond": (2.0, 8.0),
    }
    vol_low, vol_high = vol_ranges.get(asset_class, (12.0, 30.0))
    dd_low, dd_high = drawdown_ranges.get(asset_class, (5.0, 18.0))
    volatility = _round(_span(symbol, "volatility", vol_low, vol_high), 2)
    drawdown = _round(-_span(symbol, "drawdown", dd_low, dd_high), 2)
    market_score = _round(_span(symbol, "market", 48.0, 86.0), 1)
    macro_score = _round(_span(symbol, "macro", 18.0, 52.0), 1)
    quality_score = _round(_span(symbol, "quality", 45.0, 76.0), 1)
    safety_score = _round(_span(symbol, "safety", 34.0, 74.0), 1)
    arbitrage_score = _round(_span(symbol, "arbitrage", 22.0, 55.0), 1)
    confidence = _round(_span(symbol, "confidence", 58.0, 78.0), 1)
    total_score = _round(
        quality_score * 0.22
        + safety_score * 0.25
        + market_score * 0.25
        + macro_score * 0.18
        + arbitrage_score * 0.10,
        1,
    )
    rating = _recommendation(total_score, asset_class)
    thesis = (
        "The engine scores this setup mainly from market regime, macro pressure and tradability. "
        f"In demo mode it currently ranks as {rating.lower()}."
    )
    prev_close = current / (1 + _span(symbol, "day_move", -1.8, 1.8) / 100)
    regime = "trend-supported" if market_score >= 72 else "constructive" if market_score >= 58 else "neutral"

    signals = [
        {
            "title": "Scope note",
            "detail": "This asset class is scored from market structure and macro pressure rather than a full intrinsic value stack.",
            "severity": "moderate",
            "category": "scope",
        }
    ]

    ratios = [
        {"label": "Annualized volatility", "value": volatility, "suffix": "%"},
        {"label": "Max drawdown", "value": drawdown, "suffix": "%"},
        {"label": "1M return", "value": returns["1m"], "suffix": "%"},
        {"label": "3M return", "value": returns["3m"], "suffix": "%"},
        {"label": "6M return", "value": returns["6m"], "suffix": "%"},
        {"label": "1Y return", "value": returns["1y"], "suffix": "%"},
    ]

    note_by_asset = {
        "crypto": "No intrinsic value anchor is produced in demo mode; this path is tactical and liquidity-driven.",
        "future": "Curve, roll yield and basis risk need exchange-grade curve data beyond the MVP source.",
        "forex": "Carry, macro policy and liquidity dominate this scoring path.",
        "index": "This path is a broad market regime screen, not a company-specific due diligence model.",
    }
    summary = note_by_asset.get(asset_class, "This path is tactical and market-structure driven.")
    signals.append(
        {
            "title": "Presentation mode only",
            "detail": summary,
            "severity": "moderate",
            "category": "scope",
        }
    )

    arbitrage_opps: list[dict[str, Any]] = []
    if asset_class == "index":
        arbitrage_opps.append(
            {
                "strategy": "index-option parity scan",
                "expiry": "2026-04-17",
                "strike": _round(current * _span(symbol, "arb_strike", 0.96, 1.03), 2),
                "market_gap": _round(_span(symbol, "arb_gap", -3.2, 3.4), 2),
                "gap_pct_of_spot": _round(_span(symbol, "arb_gap_pct", -0.42, 0.44), 2),
                "liquidity_proxy": int(_span(symbol, "arb_liq", 8000, 24000)),
                "detail": "Indicative listed-derivative parity deviation on synthetic option snapshots.",
            }
        )

    return {
        "symbol": symbol,
        "name": profile["name"],
        "asset_class": asset_class,
        "quote_type": profile["quote_type"],
        "exchange": profile["exchange"],
        "currency": profile["currency"],
        "snapshot": {
            "sector": profile["sector"],
            "industry": profile["industry"],
            "country": profile["country"],
            "website": profile["website"],
            "employees": profile["employees"],
            "summary": "Synthetic demo payload for product presentation and UI validation.",
        },
        "market": {
            "current": _round(current, 4 if asset_class == "forex" else 2),
            "change": _round(current - prev_close, 4 if asset_class == "forex" else 2),
            "change_pct": _round((current / prev_close - 1) * 100, 2),
            "open": _round(prev_close * _span(symbol, "open", 0.995, 1.005), 4 if asset_class == "forex" else 2),
            "prev_close": _round(prev_close, 4 if asset_class == "forex" else 2),
            "day_high": _round(current * _span(symbol, "high", 1.002, 1.016), 4 if asset_class == "forex" else 2),
            "day_low": _round(current * _span(symbol, "low", 0.984, 0.998), 4 if asset_class == "forex" else 2),
            "week52_high": _round(current * _span(symbol, "yhigh", 1.06, 1.22), 4 if asset_class == "forex" else 2),
            "week52_low": _round(current * _span(symbol, "ylow", 0.66, 0.88), 4 if asset_class == "forex" else 2),
            "volume": int(_span(symbol, "volume", 180_000, 32_000_000_000)),
            "avg_volume_30d": int(_span(symbol, "avg_volume", 200_000, 28_000_000_000)),
            "currency": profile["currency"],
            "returns_pct": returns,
            "annualized_volatility_pct": volatility,
            "max_drawdown_pct": drawdown,
            "ma50": _round(current * _span(symbol, "ma50", 0.94, 1.02), 4 if asset_class == "forex" else 2),
            "ma200": _round(current * _span(symbol, "ma200", 0.86, 0.99), 4 if asset_class == "forex" else 2),
            "regime": regime,
            "price_curve": curve,
        },
        "scores": {
            "valuation": 50.0,
            "quality": quality_score,
            "financial_safety": safety_score,
            "market": market_score,
            "macro": macro_score,
            "arbitrage": arbitrage_score,
            "confidence": confidence,
        },
        "investability": _score_block(total_score, rating, thesis),
        "valuation": {
            "score": 50.0,
            "blended_fair_value": None,
            "valuation_gap_pct": None,
            "methods": [],
            "comparison_curve": [],
            "bands": {"bear": None, "base": None, "bull": None},
        },
        "fundamentals": {"ratios": ratios, "cash_flows": {}},
        "financial_risk": {
            "score": safety_score,
            "level": "low" if safety_score >= 72 else "moderate" if safety_score >= 55 else "high",
            "signals": signals,
        },
        "macro": {
            "score": macro_score,
            "pressures": [
                {"factor": "Rates" if asset_class != "crypto" else "Liquidity", "pressure": _round(_span(symbol, "macro_1", 34.0, 84.0), 1), "note": "Primary macro driver in demo mode."},
                {"factor": "Policy Regime" if asset_class != "future" else "Geopolitics", "pressure": _round(_span(symbol, "macro_2", 28.0, 88.0), 1), "note": "Normalized policy or geopolitical sensitivity."},
                {"factor": "Volatility" if asset_class in {"index", "crypto"} else "Carry/Curve", "pressure": _round(_span(symbol, "macro_3", 24.0, 82.0), 1), "note": "Normalized market-structure pressure."},
                {"factor": "Liquidity" if asset_class != "forex" else "Rate Differentials", "pressure": _round(_span(symbol, "macro_4", 18.0, 76.0), 1), "note": "Execution and funding pressure in demo mode."},
            ],
        },
        "arbitrage": {
            "score": arbitrage_score,
            "status": "available" if arbitrage_opps else "limited",
            "note": "Derivative opportunity scan is limited in demo mode for non-equity assets.",
            "opportunities": arbitrage_opps,
        },
        "data_confidence": {
            "score": confidence,
            "detail": {
                "info_depth": 4,
                "history_points": len(curve),
                "valuation_methods": 0,
                "arbitrage_signals": len(arbitrage_opps),
            },
        },
        "options": ["2026-04-17"] if arbitrage_opps else [],
        "llm_explanation": {
            "status": "completed",
            "provider": "qwen",
            "model": "demo",
            "summary": _summary_text(symbol, rating, asset_class, None, safety_score),
            "error": None,
        },
    }


def _attach_meta(payload: dict[str, Any], reason: str, force_demo: bool) -> dict[str, Any]:
    meta = payload.setdefault("meta", {})
    meta["data_source"] = "demo_fallback"
    meta["reason"] = reason
    meta["demo_mode"] = force_demo
    return payload


def get_demo_analysis(
    symbol: str,
    *,
    force_demo: bool = False,
    reason: str | None = None,
) -> dict[str, Any] | None:
    key = symbol.upper()
    profile = PRESET_PROFILES.get(key)
    if profile is None:
        return None

    resolved = _copy_profile(profile)
    if resolved["asset_class"] == "equity":
        payload = _build_equity_demo(key, resolved)
    else:
        payload = _build_generic_demo(key, resolved)

    final_reason = reason or (
        "Forced demo mode for presentation."
        if force_demo
        else "Upstream market data temporarily unavailable during development."
    )
    return _attach_meta(payload, final_reason, force_demo)
