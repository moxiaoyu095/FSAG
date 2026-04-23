from __future__ import annotations

import asyncio
import logging
import math
from typing import Any, Iterable

import pandas as pd
import yfinance as yf

from app.services.demo_data import get_demo_analysis
from app.services.explainer_service import generate_qwen_summary
from app.services.live_market_data import fetch_live_symbol_payload
from app.services.market_provider import DataProviderRouter, YFinanceProvider, AlphaVantageProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize the fallback router
data_router = DataProviderRouter([
    YFinanceProvider(),
    AlphaVantageProvider(api_key=settings.ALPHA_VANTAGE_API_KEY) # Added cache & AlphaVantage fallback
])

RISK_FREE_RATE = 0.04

ASSET_CLASS_MAP = {
    "EQUITY": "equity",
    "ETF": "equity",
    "MUTUALFUND": "equity",
    "INDEX": "index",
    "CRYPTOCURRENCY": "crypto",
    "CURRENCY": "forex",
    "FOREX": "forex",
    "FUTURE": "future",
    "OPTION": "option",
    "BOND": "bond",
}

SH_PREFIXES = ("5", "6", "9")
SZ_PREFIXES = ("0", "1", "2", "3")
BJ_PREFIXES = ("4", "8")

STATEMENT_ALIASES = {
    "revenue": ["Total Revenue", "Operating Revenue", "Revenue"],
    "net_income": [
        "Net Income Common Stockholders",
        "Net Income Including Noncontrolling Interests",
        "Net Income",
    ],
    "operating_income": ["Operating Income", "EBIT", "Normalized EBIT"],
    "ebitda": ["EBITDA", "Normalized EBITDA"],
    "cost_of_revenue": ["Cost Of Revenue", "Cost Of Goods Sold", "Cost Of Sales"],
    "sga": [
        "Selling General And Administration",
        "Selling And Marketing Expense",
        "General And Administrative Expense",
    ],
    "current_assets": ["Current Assets", "Total Current Assets"],
    "current_liabilities": ["Current Liabilities", "Total Current Liabilities"],
    "inventory": ["Inventory"],
    "receivables": ["Accounts Receivable", "Net Receivables", "Receivables"],
    "cash": [
        "Cash And Cash Equivalents",
        "Cash Cash Equivalents And Short Term Investments",
        "Cash Equivalents",
    ],
    "total_assets": ["Total Assets"],
    "total_debt": [
        "Total Debt",
        "Total Liabilities Net Minority Interest",
        "Long Term Debt And Capital Lease Obligation",
    ],
    "total_liabilities": ["Total Liabilities Net Minority Interest", "Total Liabilities"],
    "long_term_debt": ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"],
    "equity": [
        "Stockholders Equity",
        "Total Equity Gross Minority Interest",
        "Common Stock Equity",
    ],
    "ppe": ["Net PPE", "Gross PPE", "Properties"],
    "depreciation": [
        "Depreciation",
        "Depreciation And Amortization",
        "Reconciled Depreciation",
    ],
    "operating_cash_flow": [
        "Operating Cash Flow",
        "Cash Flow From Continuing Operating Activities",
    ],
    "capital_expenditure": ["Capital Expenditure", "Capital Expenditures", "Purchase Of PPE"],
    "investing_cash_flow": [
        "Investing Cash Flow",
        "Cash Flow From Continuing Investing Activities",
    ],
    "financing_cash_flow": [
        "Financing Cash Flow",
        "Cash Flow From Continuing Financing Activities",
    ],
    "retained_earnings": ["Retained Earnings"],
}

EQUITY_MACRO_BASE = {
    "Technology": {"Rates": 72, "Regulation": 56, "Supply Chain": 58, "Geopolitics": 60},
    "Energy": {"Rates": 45, "Regulation": 68, "Supply Chain": 82, "Geopolitics": 90},
    "Financial Services": {"Rates": 84, "Regulation": 78, "Supply Chain": 32, "Geopolitics": 45},
    "Basic Materials": {"Rates": 48, "Regulation": 58, "Supply Chain": 74, "Geopolitics": 76},
}

GENERIC_MACRO_BASE = {
    "equity": {"Rates": 58, "Regulation": 52, "Supply Chain": 55, "Geopolitics": 50},
    "index": {"Rates": 66, "Policy Regime": 72, "Volatility Spillover": 68, "Liquidity": 42},
    "crypto": {"Regulation": 84, "Liquidity": 78, "Risk Appetite": 88, "Technology/Protocol": 62},
    "future": {"Geopolitics": 78, "Logistics": 72, "Carry/Curve": 66, "Seasonality": 64},
    "bond": {"Rates": 84, "Credit Spread": 64, "Liquidity": 48, "Policy Regime": 72},
    "forex": {"Rate Differentials": 82, "Policy Regime": 76, "Risk Appetite": 64, "Liquidity": 42},
    "option": {"Volatility": 84, "Rates": 64, "Liquidity": 58, "Gap Risk": 76},
}


def _safe_float(value: Any) -> float | None:
    if value is None or value == "N/A":
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(result) or math.isinf(result):
        return None
    return result


def normalize_symbol(symbol: str) -> str:
    value = symbol.strip().upper()
    if "." in value or "=" in value or "-" in value or value.startswith("^"):
        return value
    if len(value) == 6 and value.isdigit():
        if value.startswith(SH_PREFIXES):
            return f"{value}.SS"
        if value.startswith(SZ_PREFIXES):
            return f"{value}.SZ"
        if value.startswith(BJ_PREFIXES):
            return f"{value}.BJ"
    return value


def _clip(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def _mean(values: Iterable[float]) -> float | None:
    clean = [float(v) for v in values if v is not None]
    return sum(clean) / len(clean) if clean else None


def _normalize_linear(value: float | None, low: float, high: float, *, inverse: bool = False) -> float | None:
    if value is None:
        return None
    if math.isclose(high, low):
        return 50.0
    ratio = (value - low) / (high - low)
    ratio = _clip(ratio, 0.0, 1.0)
    if inverse:
        ratio = 1.0 - ratio
    return round(ratio * 100, 1)


def _label_key(value: Any) -> str:
    return "".join(ch for ch in str(value).lower() if ch.isalnum())


def _find_row(frame: pd.DataFrame, aliases: list[str]) -> str | None:
    if frame is None or frame.empty:
        return None
    wanted = [_label_key(alias) for alias in aliases]
    for label in frame.index:
        normalized = _label_key(label)
        if any(
            normalized == candidate
            or candidate in normalized
            or normalized in candidate
            for candidate in wanted
        ):
            return str(label)
    return None


def _collect_series(frames: list[pd.DataFrame], metric: str, *, limit: int = 8) -> list[tuple[pd.Timestamp, float]]:
    aliases = STATEMENT_ALIASES[metric]
    points: dict[pd.Timestamp, float] = {}
    for frame in frames:
        if frame is None or frame.empty:
            continue
        row = _find_row(frame, aliases)
        if not row:
            continue
        values = frame.loc[row]
        if isinstance(values, pd.DataFrame):
            continue
        for column, raw in values.items():
            value = _safe_float(raw)
            if value is None:
                continue
            points[pd.to_datetime(column, utc=True)] = value
    ordered = sorted(points.items(), key=lambda item: item[0])
    return ordered[-limit:]


def _latest_value(series: list[tuple[pd.Timestamp, float]]) -> float | None:
    return series[-1][1] if series else None


def _previous_value(series: list[tuple[pd.Timestamp, float]]) -> float | None:
    return series[-2][1] if len(series) >= 2 else None


def _safe_div(numerator: float | None, denominator: float | None, default: float | None = None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return default
    return numerator / denominator


def _history_stats(history: pd.DataFrame) -> dict[str, Any]:
    if history is None or history.empty:
        return {
            "price_curve": [],
            "current_price": None,
            "annualized_volatility_pct": None,
            "max_drawdown_pct": None,
            "returns_pct": {},
            "ma50": None,
            "ma200": None,
            "avg_volume_30d": None,
            "avg_dollar_volume_30d": None,
            "market_score": 45.0,
            "regime": "insufficient data",
        }

    close = history["Close"].dropna()
    if close.empty:
        return {
            "price_curve": [],
            "current_price": None,
            "annualized_volatility_pct": None,
            "max_drawdown_pct": None,
            "returns_pct": {},
            "ma50": None,
            "ma200": None,
            "avg_volume_30d": None,
            "avg_dollar_volume_30d": None,
            "market_score": 45.0,
            "regime": "insufficient data",
        }

    volume = history["Volume"].fillna(0) if "Volume" in history else pd.Series(dtype=float)
    returns = close.pct_change().dropna()
    rolling_max = close.cummax()
    drawdown = close / rolling_max - 1
    current_price = float(close.iloc[-1])
    ma50 = float(close.tail(50).mean()) if len(close) >= 20 else None
    ma200 = float(close.tail(200).mean()) if len(close) >= 80 else None
    avg_volume = float(volume.tail(30).mean()) if not volume.empty else None
    avg_dollar_volume = current_price * avg_volume if avg_volume else None

    returns_pct = {}
    windows = {"1m": 21, "3m": 63, "6m": 126, "1y": 252}
    for label, window in windows.items():
        if len(close) > window:
            base = float(close.iloc[-window - 1])
            if base:
                returns_pct[label] = round((current_price / base - 1) * 100, 2)

    score_parts = [
        _normalize_linear(_safe_div(current_price, ma50), 0.9, 1.1) if ma50 else None,
        _normalize_linear(_safe_div(current_price, ma200), 0.85, 1.15) if ma200 else None,
        _normalize_linear(returns_pct.get("6m"), -25, 35),
        _normalize_linear(returns_pct.get("1y"), -35, 45),
        _normalize_linear(returns.std() * math.sqrt(252) * 100 if not returns.empty else None, 15, 70, inverse=True),
        _normalize_linear(drawdown.min() * 100 if not drawdown.empty else None, -55, -5),
    ]
    market_score = round(_mean([part for part in score_parts if part is not None]) or 50.0, 1)

    if market_score >= 75:
        regime = "trend-supported"
    elif market_score >= 60:
        regime = "constructive"
    elif market_score >= 45:
        regime = "neutral"
    else:
        regime = "fragile"

    weekly_curve = close.resample("W-FRI").last().dropna().tail(78)
    price_curve = [
        {"date": stamp.strftime("%Y-%m-%d"), "price": round(float(value), 2)}
        for stamp, value in weekly_curve.items()
    ]

    return {
        "price_curve": price_curve,
        "current_price": round(current_price, 4),
        "annualized_volatility_pct": round(float(returns.std() * math.sqrt(252) * 100), 2) if not returns.empty else None,
        "max_drawdown_pct": round(float(drawdown.min() * 100), 2) if not drawdown.empty else None,
        "returns_pct": returns_pct,
        "ma50": round(ma50, 4) if ma50 else None,
        "ma200": round(ma200, 4) if ma200 else None,
        "avg_volume_30d": round(avg_volume, 2) if avg_volume else None,
        "avg_dollar_volume_30d": round(avg_dollar_volume, 2) if avg_dollar_volume else None,
        "market_score": market_score,
        "regime": regime,
    }


def _statement_price_on_or_before(history: pd.DataFrame, when: pd.Timestamp) -> float | None:
    if history is None or history.empty:
        return None
    subset = history[history.index <= when]
    if subset.empty:
        return None
    return _safe_float(subset["Close"].iloc[-1])


def _severity_from_score(score: float) -> str:
    if score >= 75:
        return "low"
    if score >= 55:
        return "moderate"
    return "high"


def _signal(title: str, detail: str, severity: str, category: str, metric: float | None = None) -> dict[str, Any]:
    payload = {
        "title": title,
        "detail": detail,
        "severity": severity,
        "category": category,
    }
    if metric is not None:
        payload["metric"] = round(metric, 4)
    return payload


def _compute_beneish(series_map: dict[str, list[tuple[pd.Timestamp, float]]]) -> tuple[float | None, float | None]:
    revenue_t = _latest_value(series_map["revenue"])
    revenue_p = _previous_value(series_map["revenue"])
    receivables_t = _latest_value(series_map["receivables"])
    receivables_p = _previous_value(series_map["receivables"])
    cogs_t = _latest_value(series_map["cost_of_revenue"])
    cogs_p = _previous_value(series_map["cost_of_revenue"])
    current_assets_t = _latest_value(series_map["current_assets"])
    current_assets_p = _previous_value(series_map["current_assets"])
    ppe_t = _latest_value(series_map["ppe"])
    ppe_p = _previous_value(series_map["ppe"])
    total_assets_t = _latest_value(series_map["total_assets"])
    total_assets_p = _previous_value(series_map["total_assets"])
    depreciation_t = _latest_value(series_map["depreciation"])
    depreciation_p = _previous_value(series_map["depreciation"])
    sga_t = _latest_value(series_map["sga"])
    sga_p = _previous_value(series_map["sga"])
    debt_t = _latest_value(series_map["total_debt"])
    debt_p = _previous_value(series_map["total_debt"])
    net_income_t = _latest_value(series_map["net_income"])
    ocf_t = _latest_value(series_map["operating_cash_flow"])

    if revenue_t in (None, 0) or revenue_p in (None, 0) or total_assets_t in (None, 0) or total_assets_p in (None, 0):
        return None, None

    dsri = _safe_div(_safe_div(receivables_t, revenue_t, 0.0), _safe_div(receivables_p, revenue_p, 0.0), 1.0)
    gm_t = _safe_div((revenue_t - (cogs_t or 0.0)), revenue_t, 0.0)
    gm_p = _safe_div((revenue_p - (cogs_p or 0.0)), revenue_p, 0.0)
    gmi = _safe_div(gm_p, gm_t, 1.0)
    aq_t = 1 - _safe_div((current_assets_t or 0.0) + (ppe_t or 0.0), total_assets_t, 0.0)
    aq_p = 1 - _safe_div((current_assets_p or 0.0) + (ppe_p or 0.0), total_assets_p, 0.0)
    aqi = _safe_div(aq_t, aq_p, 1.0)
    sgi = _safe_div(revenue_t, revenue_p, 1.0)
    dep_rate_t = _safe_div(depreciation_t, (depreciation_t or 0.0) + (ppe_t or 0.0), 0.0)
    dep_rate_p = _safe_div(depreciation_p, (depreciation_p or 0.0) + (ppe_p or 0.0), 0.0)
    depi = _safe_div(dep_rate_p, dep_rate_t, 1.0)
    sgai = _safe_div(_safe_div(sga_t, revenue_t, 0.0), _safe_div(sga_p, revenue_p, 0.0), 1.0)
    lvgi = _safe_div(_safe_div(debt_t, total_assets_t, 0.0), _safe_div(debt_p, total_assets_p, 0.0), 1.0)
    tata = _safe_div((net_income_t or 0.0) - (ocf_t or 0.0), total_assets_t, 0.0)

    m_score = (
        -4.84
        + 0.92 * dsri
        + 0.528 * gmi
        + 0.404 * aqi
        + 0.892 * sgi
        + 0.115 * depi
        - 0.172 * sgai
        + 4.679 * tata
        - 0.327 * lvgi
    )

    if m_score <= -2.6:
        safety = 84.0
    elif m_score <= -2.22:
        safety = 68.0
    elif m_score <= -1.8:
        safety = 45.0
    else:
        safety = 22.0
    return round(m_score, 3), safety


def _build_macro_pressures(asset_class: str, info: dict[str, Any], market_score: float) -> dict[str, Any]:
    sector = info.get("sector") or ""
    base = EQUITY_MACRO_BASE.get(sector) if asset_class == "equity" else None
    if base is None:
        base = GENERIC_MACRO_BASE.get(asset_class, GENERIC_MACRO_BASE["equity"])

    beta = _safe_float(info.get("beta")) or 1.0
    country = (info.get("country") or "").lower()
    pressures = []
    for factor, raw in base.items():
        value = float(raw)
        if factor in {"Rates", "Rate Differentials"}:
            value += (beta - 1.0) * 8
        if factor == "Geopolitics" and country not in {"united states", "usa", "us", ""}:
            value += 6
        if factor == "Liquidity" and market_score < 50:
            value += 8
        value = round(_clip(value, 5, 95), 1)
        pressures.append(
            {
                "factor": factor,
                "pressure": value,
                "note": f"{factor} sensitivity normalized from asset class, sector and market regime.",
            }
        )
    resilience = round(100 - (_mean(item["pressure"] for item in pressures) or 50.0), 1)
    return {"score": resilience, "pressures": pressures}


def _valuation_method(
    key: str,
    label: str,
    fair_value: float | None,
    weight: float,
    detail: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    return {
        "key": key,
        "label": label,
        "fair_value": round(fair_value, 2) if fair_value is not None else None,
        "weight": weight,
        "detail": detail,
        "inputs": inputs,
    }


def _dcf_value(
    fcf: float | None,
    shares: float | None,
    cash: float | None,
    debt: float | None,
    growth: float,
    discount: float,
    terminal: float,
    years: int,
) -> float | None:
    if fcf in (None, 0) or shares in (None, 0) or discount <= terminal:
        return None
    running_fcf = fcf
    present_value = 0.0
    for year in range(1, years + 1):
        running_fcf *= 1 + growth
        present_value += running_fcf / ((1 + discount) ** year)
    terminal_value = running_fcf * (1 + terminal) / (discount - terminal)
    present_value += terminal_value / ((1 + discount) ** years)
    equity_value = present_value + (cash or 0.0) - (debt or 0.0)
    return equity_value / shares if shares else None


def _adaptive_dcf_range(
    fcf: float | None,
    shares: float | None,
    cash: float | None,
    debt: float | None,
    base_growth: float,
    base_discount: float,
    years: int = 10,
) -> dict[str, Any] | None:
    """Build an adaptive DCF valuation range across multiple WACC and terminal
    growth rate scenarios.  Handles edge cases like zero perpetual growth,
    very low or negative near-term growth, and varying WACC levels."""
    if fcf in (None, 0) or shares in (None, 0):
        return None

    # --- WACC scenarios ---
    wacc_low = max(base_discount - 0.02, 0.06)
    wacc_mid = base_discount
    wacc_high = min(base_discount + 0.02, 0.20)
    wacc_scenarios = [
        ("low_wacc",  round(wacc_low, 4)),
        ("base_wacc", round(wacc_mid, 4)),
        ("high_wacc", round(wacc_high, 4)),
    ]

    # --- Terminal growth scenarios (including 0%) ---
    tg_zero = 0.0
    tg_low  = _clip(base_growth * 0.2, 0.005, 0.015)
    tg_base = _clip(base_growth * 0.35, 0.01, 0.04)
    tg_high = _clip(base_growth * 0.5, 0.02, 0.05)
    tg_scenarios = [
        ("zero_perpetuity", round(tg_zero, 4)),
        ("low_terminal",    round(tg_low, 4)),
        ("base_terminal",   round(tg_base, 4)),
        ("high_terminal",   round(tg_high, 4)),
    ]

    # --- Near-term growth scenarios ---
    growth_bear = max(base_growth - 0.03, -0.05)
    growth_base = base_growth
    growth_bull = min(base_growth + 0.03, 0.25)
    growth_scenarios = [
        ("bear_growth", round(growth_bear, 4)),
        ("base_growth", round(growth_base, 4)),
        ("bull_growth", round(growth_bull, 4)),
    ]

    matrix: list[dict[str, Any]] = []
    all_values: list[float] = []

    for g_label, g in growth_scenarios:
        for w_label, w in wacc_scenarios:
            for t_label, t in tg_scenarios:
                if w <= t:
                    continue
                val = _dcf_value(fcf, shares, cash, debt, g, w, t, years)
                if val is not None and val > 0:
                    entry = {
                        "growth": g,
                        "wacc": w,
                        "terminal_growth": t,
                        "value_per_share": round(val, 2),
                        "scenario": f"{g_label}/{w_label}/{t_label}",
                    }
                    matrix.append(entry)
                    all_values.append(val)

    if not all_values:
        return None

    all_values.sort()
    n = len(all_values)
    p10 = all_values[max(int(n * 0.10) - 1, 0)]
    p25 = all_values[max(int(n * 0.25) - 1, 0)]
    p50 = all_values[max(int(n * 0.50) - 1, 0)]
    p75 = all_values[min(int(n * 0.75), n - 1)]
    p90 = all_values[min(int(n * 0.90), n - 1)]

    # Primary valuation: base_growth / base_wacc / base_terminal
    primary = _dcf_value(fcf, shares, cash, debt, growth_base, wacc_mid, tg_base, years)

    # Zero-perpetuity special case — effectively treats the company as a no-growth annuity
    zero_perp = _dcf_value(fcf, shares, cash, debt, growth_base, wacc_mid, tg_zero, years)

    return {
        "primary_value": round(primary, 2) if primary else None,
        "zero_perpetuity_value": round(zero_perp, 2) if zero_perp else None,
        "range_p10": round(p10, 2),
        "range_p25": round(p25, 2),
        "range_p50": round(p50, 2),
        "range_p75": round(p75, 2),
        "range_p90": round(p90, 2),
        "min_value": round(all_values[0], 2),
        "max_value": round(all_values[-1], 2),
        "scenario_count": n,
        "parameters": {
            "growth_scenarios": [g for _, g in growth_scenarios],
            "wacc_scenarios": [w for _, w in wacc_scenarios],
            "terminal_growth_scenarios": [t for _, t in tg_scenarios],
            "projection_years": years,
        },
        "matrix": matrix,
    }


def _build_equity_valuation(
    info: dict[str, Any],
    series_map: dict[str, list[tuple[pd.Timestamp, float]]],
    history: pd.DataFrame,
    override_wacc: float | None = None,
    override_growth_rate: float | None = None,
) -> dict[str, Any]:
    from app.services.config_service import get_sector_multiples
    sector = info.get("sector") or ""
    multiples = get_sector_multiples(sector)

    shares = _safe_float(info.get("sharesOutstanding") or info.get("impliedSharesOutstanding"))
    price = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
    cash = _safe_float(info.get("totalCash")) or _latest_value(series_map["cash"])
    debt = _safe_float(info.get("totalDebt")) or _latest_value(series_map["total_debt"])
    revenue = _safe_float(info.get("totalRevenue")) or _latest_value(series_map["revenue"])
    net_income = _safe_float(info.get("netIncomeToCommon")) or _latest_value(series_map["net_income"])
    ebitda = _safe_float(info.get("ebitda")) or _latest_value(series_map["ebitda"])
    equity = _latest_value(series_map["equity"])
    ocf = _safe_float(info.get("operatingCashflow")) or _latest_value(series_map["operating_cash_flow"])
    capex = _safe_float(info.get("capitalExpenditures")) or _latest_value(series_map["capital_expenditure"])
    fcf = _safe_float(info.get("freeCashflow"))
    if fcf is None and ocf is not None and capex is not None:
        fcf = ocf - abs(capex)

    revenue_growth = _safe_float(info.get("revenueGrowth"))
    earnings_growth = _safe_float(info.get("earningsGrowth"))
    beta = _safe_float(info.get("beta")) or 1.0
    discount = override_wacc if override_wacc is not None else _clip(0.085 + max(beta - 1.0, -0.3) * 0.025, 0.08, 0.16)
    
    if override_growth_rate is not None:
        growth = override_growth_rate
    else:
        growth = revenue_growth if revenue_growth is not None else earnings_growth
        growth = _clip((growth or 0.08), -0.02, 0.16)
        
    terminal = _clip(growth * 0.35, 0.01, 0.04)

    eps = _safe_float(info.get("trailingEps") or info.get("forwardEps"))
    if eps is None and shares and net_income is not None:
        eps = net_income / shares
    bvps = _safe_float(info.get("bookValue"))
    if bvps is None and shares and equity is not None:
        bvps = equity / shares
    revenue_per_share = revenue / shares if revenue is not None and shares else None

    methods = []
    dcf_range = _adaptive_dcf_range(fcf, shares, cash, debt, growth, discount, 10)
    dcf_base = dcf_range["primary_value"] if dcf_range else None
    dcf_bear = dcf_range["range_p10"] if dcf_range else None
    dcf_bull = dcf_range["range_p90"] if dcf_range else None
    if dcf_base is not None and dcf_range is not None:
        methods.append(
            _valuation_method(
                "dcf",
                "DCF",
                dcf_base,
                0.35,
                "Adaptive multi-scenario DCF across varying WACC, terminal growth (including 0%), and near-term growth rates.",
                {
                    "growth_rate": round(growth, 4),
                    "discount_rate": round(discount, 4),
                    "terminal_rate": round(_clip(growth * 0.35, 0.01, 0.04), 4),
                    "bear_value": round(dcf_bear, 2) if dcf_bear is not None else None,
                    "bull_value": round(dcf_bull, 2) if dcf_bull is not None else None,
                    "zero_perpetuity_value": dcf_range.get("zero_perpetuity_value"),
                    "adaptive_range": {
                        "p10": dcf_range["range_p10"],
                        "p25": dcf_range["range_p25"],
                        "p50": dcf_range["range_p50"],
                        "p75": dcf_range["range_p75"],
                        "p90": dcf_range["range_p90"],
                        "min": dcf_range["min_value"],
                        "max": dcf_range["max_value"],
                        "scenario_count": dcf_range["scenario_count"],
                    },
                    "parameters": dcf_range["parameters"],
                },
            )
        )

    if eps and eps > 0:
        methods.append(
            _valuation_method(
                "pe",
                "P/E Relative Value",
                eps * multiples["pe"],
                0.18,
                "Sector-normalized earnings multiple.",
                {"eps": round(eps, 4), "sector_pe": multiples["pe"]},
            )
        )

    if bvps and bvps > 0:
        methods.append(
            _valuation_method(
                "pb",
                "P/B Relative Value",
                bvps * multiples["pb"],
                0.12,
                "Book value anchored fair price.",
                {"book_value_per_share": round(bvps, 4), "sector_pb": multiples["pb"]},
            )
        )

    if ebitda and ebitda > 0 and shares:
        ev_value = ((ebitda * multiples["ev_ebitda"]) + (cash or 0.0) - (debt or 0.0)) / shares
        methods.append(
            _valuation_method(
                "ev_ebitda",
                "EV/EBITDA",
                ev_value,
                0.18,
                "Enterprise value derived from sector EBITDA multiple.",
                {"ebitda": round(ebitda, 2), "sector_multiple": multiples["ev_ebitda"]},
            )
        )

    if revenue_per_share and revenue_per_share > 0:
        methods.append(
            _valuation_method(
                "ps",
                "P/S Relative Value",
                revenue_per_share * multiples["ps"],
                0.10,
                "Useful when current earnings are noisy but revenue quality is still acceptable.",
                {"revenue_per_share": round(revenue_per_share, 4), "sector_ps": multiples["ps"]},
            )
        )

    if eps and bvps and eps > 0 and bvps > 0:
        graham = math.sqrt(max(22.5 * eps * bvps, 0.0))
        methods.append(
            _valuation_method(
                "graham",
                "Graham Number",
                graham,
                0.07,
                "Conservative blend of earnings power and book value.",
                {"eps": round(eps, 4), "book_value_per_share": round(bvps, 4)},
            )
        )

    dividend = _safe_float(info.get("dividendRate"))
    if dividend and dividend > 0:
        required_return = max(discount, 0.09)
        dividend_growth = _clip((earnings_growth or 0.04), 0.0, required_return - 0.01)
        ddm = dividend * (1 + dividend_growth) / (required_return - dividend_growth)
        methods.append(
            _valuation_method(
                "ddm",
                "Dividend Discount Model",
                ddm,
                0.08,
                "Useful only for stable dividend payers.",
                {
                    "dividend_rate": round(dividend, 4),
                    "required_return": round(required_return, 4),
                    "growth": round(dividend_growth, 4),
                },
            )
        )

    available = [item for item in methods if item["fair_value"] is not None]
    weight_total = sum(item["weight"] for item in available)
    blended = None
    if available and weight_total:
        blended = sum(item["fair_value"] * item["weight"] for item in available if item["fair_value"] is not None) / weight_total

    if blended is not None and price:
        valuation_gap_pct = round((blended / price - 1) * 100, 2)
        valuation_score = round(_clip(50 + valuation_gap_pct * 1.1, 5, 95), 1)
    else:
        valuation_gap_pct = None
        valuation_score = 50.0

    curve_dates = sorted(
        {
            stamp
            for metric in ("revenue", "net_income", "equity", "ebitda")
            for stamp, _ in series_map[metric]
        }
    )[-8:]
    curve = []
    for stamp in curve_dates:
        rev = dict(series_map["revenue"]).get(stamp)
        income = dict(series_map["net_income"]).get(stamp)
        eq = dict(series_map["equity"]).get(stamp)
        ebt = dict(series_map["ebitda"]).get(stamp)
        fair_candidates = []
        if shares and income and income > 0:
            fair_candidates.append((income / shares) * multiples["pe"])
        if shares and eq and eq > 0:
            fair_candidates.append((eq / shares) * multiples["pb"])
        if shares and rev and rev > 0:
            fair_candidates.append((rev / shares) * multiples["ps"])
        if shares and ebt and ebt > 0:
            fair_candidates.append(((ebt * multiples["ev_ebitda"]) + (cash or 0.0) - (debt or 0.0)) / shares)
        intrinsic = _mean(fair_candidates)
        market_at_date = _statement_price_on_or_before(history, stamp)
        if intrinsic is None and market_at_date is None:
            continue
        curve.append(
            {
                "date": stamp.strftime("%Y-%m-%d"),
                "intrinsic_value": round(intrinsic, 2) if intrinsic is not None else None,
                "market_price": round(market_at_date, 2) if market_at_date is not None else None,
                "bear_value": round(intrinsic * 0.88, 2) if intrinsic is not None else None,
                "bull_value": round(intrinsic * 1.12, 2) if intrinsic is not None else None,
            }
        )

    if not curve and blended is not None and history is not None and not history.empty:
        recent = history["Close"].dropna().resample("QS").last().tail(6)
        curve = [
            {
                "date": stamp.strftime("%Y-%m-%d"),
                "intrinsic_value": round(blended, 2),
                "market_price": round(float(value), 2),
                "bear_value": round(blended * 0.88, 2),
                "bull_value": round(blended * 1.12, 2),
            }
            for stamp, value in recent.items()
        ]

    return {
        "score": valuation_score,
        "blended_fair_value": round(blended, 2) if blended is not None else None,
        "valuation_gap_pct": valuation_gap_pct,
        "methods": methods,
        "comparison_curve": curve,
        "bands": {
            "bear": round(dcf_bear, 2) if dcf_bear is not None else round(blended * 0.88, 2) if blended else None,
            "base": round(blended, 2) if blended is not None else None,
            "bull": round(dcf_bull, 2) if dcf_bull is not None else round(blended * 1.12, 2) if blended else None,
        },
    }


def _build_equity_analysis(
    info: dict[str, Any],
    history: pd.DataFrame,
    statement_frames: dict[str, pd.DataFrame],
    override_wacc: float | None = None,
    override_growth_rate: float | None = None,
) -> dict[str, Any]:
    annual_frames = [
        statement_frames["financials"],
        statement_frames["balance_sheet"],
        statement_frames["cashflow"],
    ]
    quarterly_frames = [
        statement_frames["quarterly_financials"],
        statement_frames["quarterly_balance_sheet"],
        statement_frames["quarterly_cashflow"],
    ]
    series_map = {
        metric: _collect_series(quarterly_frames + annual_frames, metric)
        for metric in STATEMENT_ALIASES
    }

    revenue = _safe_float(info.get("totalRevenue")) or _latest_value(series_map["revenue"])
    net_income = _safe_float(info.get("netIncomeToCommon")) or _latest_value(series_map["net_income"])
    ocf = _safe_float(info.get("operatingCashflow")) or _latest_value(series_map["operating_cash_flow"])
    investing_cf = _latest_value(series_map["investing_cash_flow"])
    financing_cf = _latest_value(series_map["financing_cash_flow"])
    capex = _safe_float(info.get("capitalExpenditures")) or _latest_value(series_map["capital_expenditure"])
    fcf = _safe_float(info.get("freeCashflow"))
    if fcf is None and ocf is not None and capex is not None:
        fcf = ocf - abs(capex)

    current_assets = _latest_value(series_map["current_assets"])
    current_liabilities = _latest_value(series_map["current_liabilities"])
    inventory = _safe_float(info.get("inventory")) or _latest_value(series_map["inventory"])
    receivables = _safe_float(info.get("netReceivables")) or _latest_value(series_map["receivables"])
    total_assets = _safe_float(info.get("totalAssets")) or _latest_value(series_map["total_assets"])
    total_debt = _safe_float(info.get("totalDebt")) or _latest_value(series_map["total_debt"])
    equity = _latest_value(series_map["equity"])
    cash = _safe_float(info.get("totalCash")) or _latest_value(series_map["cash"])
    ebitda = _safe_float(info.get("ebitda")) or _latest_value(series_map["ebitda"])
    gross_profit = _safe_float(info.get("grossProfits"))
    cost_of_revenue = _safe_float(info.get("costOfRevenue")) or _latest_value(series_map["cost_of_revenue"])

    current_ratio = _safe_div(current_assets, current_liabilities)
    quick_ratio = _safe_div((current_assets or 0.0) - (inventory or 0.0), current_liabilities)
    cash_ratio = _safe_div(cash, current_liabilities)
    debt_to_assets = _safe_div(total_debt, total_assets)
    debt_to_equity = _safe_div(total_debt, equity)
    net_debt_to_ebitda = _safe_div((total_debt or 0.0) - (cash or 0.0), ebitda)
    profit_margin = _safe_div(net_income, revenue)
    gross_margin = _safe_div(gross_profit or ((revenue or 0.0) - (cost_of_revenue or 0.0)), revenue)
    ocf_margin = _safe_div(ocf, revenue)
    fcf_margin = _safe_div(fcf, revenue)
    ocf_to_income = _safe_div(ocf, net_income)
    receivable_days = _safe_div(receivables, revenue)
    inventory_days = _safe_div(inventory, cost_of_revenue)
    capex_to_ocf = _safe_div(abs(capex) if capex is not None else None, abs(ocf) if ocf is not None else None)
    accrual_ratio = _safe_div((net_income or 0.0) - (ocf or 0.0), total_assets)

    beneish_m, beneish_score = _compute_beneish(series_map)

    quality_parts = [
        _normalize_linear(_safe_float(info.get("returnOnEquity")) or _safe_div(net_income, equity), 0.05, 0.25),
        _normalize_linear(profit_margin, 0.02, 0.22),
        _normalize_linear(ocf_margin, 0.03, 0.25),
        _normalize_linear(fcf_margin, 0.0, 0.18),
        _normalize_linear(_safe_float(info.get("revenueGrowth")), -0.08, 0.18),
    ]
    quality_score = round(_mean([item for item in quality_parts if item is not None]) or 52.0, 1)

    safety_parts = [
        _normalize_linear(current_ratio, 0.9, 2.0),
        _normalize_linear(quick_ratio, 0.6, 1.6),
        _normalize_linear(cash_ratio, 0.1, 0.6),
        _normalize_linear(debt_to_assets, 0.15, 0.75, inverse=True),
        _normalize_linear(net_debt_to_ebitda, 0.0, 4.0, inverse=True),
        _normalize_linear(ocf_to_income, 0.5, 1.4),
        _normalize_linear(accrual_ratio, -0.1, 0.12, inverse=True),
        beneish_score,
    ]
    financial_safety_score = round(_mean([item for item in safety_parts if item is not None]) or 50.0, 1)

    signals = []
    if ocf_to_income is not None:
        if ocf_to_income < 0.6:
            signals.append(_signal("Cash conversion weak", f"OCF/Net income is only {ocf_to_income:.2f}.", "high", "cash-flow", ocf_to_income))
        elif ocf_to_income < 0.9:
            signals.append(_signal("Cash conversion below ideal", f"OCF/Net income is {ocf_to_income:.2f}.", "moderate", "cash-flow", ocf_to_income))
    if receivable_days is not None and receivable_days * 365 > 90:
        signals.append(_signal("Receivables stretched", f"Receivable days are about {receivable_days * 365:.0f}.", "high", "working-capital", receivable_days * 365))
    if inventory_days is not None and inventory_days * 365 > 120:
        signals.append(_signal("Inventory turning slowly", f"Inventory days are about {inventory_days * 365:.0f}.", "moderate", "working-capital", inventory_days * 365))
    if debt_to_assets is not None and debt_to_assets > 0.6:
        signals.append(_signal("Leverage elevated", f"Debt/assets is {debt_to_assets:.2f}.", "high", "balance-sheet", debt_to_assets))
    if capex_to_ocf is not None and capex_to_ocf > 0.8:
        signals.append(_signal("Capex intensity high", f"CapEx consumes {capex_to_ocf * 100:.0f}% of operating cash flow.", "moderate", "cash-flow", capex_to_ocf))
    if beneish_m is not None and beneish_m > -2.0:
        signals.append(_signal("Beneish pressure", f"Beneish M-score is {beneish_m:.2f}; earnings quality deserves review.", "high", "fraud-screen", beneish_m))
    if not signals:
        signals.append(_signal("No major red flag from public statements", "Current screen did not detect an obvious balance-sheet or cash-flow anomaly.", "low", "summary"))

    ratios = [
        {"label": "Current ratio", "value": round(current_ratio, 2) if current_ratio is not None else None},
        {"label": "Quick ratio", "value": round(quick_ratio, 2) if quick_ratio is not None else None},
        {"label": "Cash ratio", "value": round(cash_ratio, 2) if cash_ratio is not None else None},
        {"label": "Debt / Assets", "value": round(debt_to_assets, 2) if debt_to_assets is not None else None},
        {"label": "Debt / Equity", "value": round(debt_to_equity, 2) if debt_to_equity is not None else None},
        {"label": "Net debt / EBITDA", "value": round(net_debt_to_ebitda, 2) if net_debt_to_ebitda is not None else None},
        {"label": "Gross margin", "value": round(gross_margin * 100, 2) if gross_margin is not None else None, "suffix": "%"},
        {"label": "Profit margin", "value": round(profit_margin * 100, 2) if profit_margin is not None else None, "suffix": "%"},
        {"label": "OCF margin", "value": round(ocf_margin * 100, 2) if ocf_margin is not None else None, "suffix": "%"},
        {"label": "FCF margin", "value": round(fcf_margin * 100, 2) if fcf_margin is not None else None, "suffix": "%"},
        {"label": "OCF / Net income", "value": round(ocf_to_income, 2) if ocf_to_income is not None else None},
        {"label": "Accrual ratio", "value": round(accrual_ratio, 3) if accrual_ratio is not None else None},
        {"label": "Receivable days", "value": round(receivable_days * 365, 1) if receivable_days is not None else None},
        {"label": "Inventory days", "value": round(inventory_days * 365, 1) if inventory_days is not None else None},
        {"label": "Beneish M-score", "value": beneish_m},
    ]

    valuation = _build_equity_valuation(info, series_map, history, override_wacc, override_growth_rate)
    return {
        "quality_score": quality_score,
        "financial_safety_score": financial_safety_score,
        "signals": signals,
        "ratios": ratios,
        "cash_flows": {
            "operating_cashflow": ocf,
            "investing_cashflow": investing_cf,
            "financing_cashflow": financing_cf,
            "capital_expenditure": capex,
            "free_cashflow": fcf,
        },
        "valuation": valuation,
    }


def _build_option_arbitrage(
    spot: float | None,
    option_chain: dict[str, Any] | None,
    dividend_yield: float | None = None,
) -> dict[str, Any]:
    if spot is None or not option_chain:
        return {
            "score": 25.0,
            "status": "unavailable",
            "note": "No listed option chain was available from the data source.",
            "opportunities": [],
        }

    calls = option_chain.get("calls")
    puts = option_chain.get("puts")
    expiry = option_chain.get("expiry")
    if calls is None or puts is None or calls.empty or puts.empty:
        return {
            "score": 25.0,
            "status": "unavailable",
            "note": "Option chain was present but too shallow for parity analysis.",
            "opportunities": [],
        }

    merged = calls.merge(puts, on="strike", suffixes=("_call", "_put"))
    if merged.empty:
        return {
            "score": 25.0,
            "status": "unavailable",
            "note": "Call and put strikes could not be aligned.",
            "opportunities": [],
        }

    expiry_dt = pd.to_datetime(expiry, utc=True)
    days = max((expiry_dt - pd.Timestamp.now(tz="UTC").normalize()).days, 1)
    maturity = days / 365.0
    carry = math.exp(-(RISK_FREE_RATE - (dividend_yield or 0.0)) * maturity)

    opportunities = []
    for _, row in merged.iterrows():
        strike = _safe_float(row.get("strike"))
        if strike is None:
            continue
        call_price = _safe_float(row.get("bid_call")) or _safe_float(row.get("lastPrice_call"))
        put_price = _safe_float(row.get("bid_put")) or _safe_float(row.get("lastPrice_put"))
        if call_price is None or put_price is None:
            continue
        theoretical = spot - strike * carry
        parity_gap = call_price - put_price - theoretical
        normalized = parity_gap / spot if spot else 0.0
        total_interest = (row.get("openInterest_call") or 0) + (row.get("openInterest_put") or 0)
        total_volume = (row.get("volume_call") or 0) + (row.get("volume_put") or 0)
        if abs(normalized) < 0.007 or (total_interest + total_volume) < 200:
            continue
        action = "conversion" if parity_gap > 0 else "reverse conversion"
        opportunities.append(
            {
                "strategy": action,
                "expiry": expiry_dt.strftime("%Y-%m-%d"),
                "strike": round(strike, 2),
                "market_gap": round(parity_gap, 4),
                "gap_pct_of_spot": round(normalized * 100, 2),
                "liquidity_proxy": int(total_interest + total_volume),
                "detail": "Indicative put-call parity gap before fees, carry and dividend adjustments.",
            }
        )

    opportunities.sort(key=lambda item: abs(item["gap_pct_of_spot"]), reverse=True)
    top = opportunities[:5]
    if not top:
        return {
            "score": 35.0,
            "status": "limited",
            "note": "No material put-call parity gap passed the liquidity threshold.",
            "opportunities": [],
        }

    arbitrage_score = round(_clip(35 + abs(top[0]["gap_pct_of_spot"]) * 6, 10, 95), 1)
    return {
        "score": arbitrage_score,
        "status": "available",
        "note": "Options parity gaps are indicative only; execution costs and American exercise features can erase them.",
        "opportunities": top,
    }


def _build_generic_asset_analysis(
    asset_class: str,
    info: dict[str, Any],
    history_stats: dict[str, Any],
    option_arbitrage: dict[str, Any],
) -> dict[str, Any]:
    market_score = history_stats["market_score"]
    macro = _build_macro_pressures(asset_class, info, market_score)
    liquidity_score = _normalize_linear(history_stats.get("avg_dollar_volume_30d"), 5_000_000, 500_000_000)
    volatility_score = _normalize_linear(history_stats.get("annualized_volatility_pct"), 18, 90, inverse=True)
    quality_score = round(_mean([market_score, liquidity_score, volatility_score]) or market_score, 1)
    safety_score = round(_mean([volatility_score, macro["score"]]) or 50.0, 1)
    valuation = {
        "score": 50.0,
        "blended_fair_value": None,
        "valuation_gap_pct": None,
        "methods": [],
        "comparison_curve": [],
        "bands": {"bear": None, "base": None, "bull": None},
    }
    if asset_class == "bond":
        valuation["methods"] = [
            {
                "key": "fixed_income",
                "label": "Yield-based valuation",
                "fair_value": None,
                "weight": 1.0,
                "detail": "The current data source does not expose enough coupon and yield fields to build a reliable bond PV model.",
                "inputs": {},
            }
        ]

    note = "This asset is scored mainly from market regime, liquidity, macro pressure and listed-derivative structure."
    if asset_class == "crypto":
        note = "Crypto investability is treated as tactical and liquidity-driven; no intrinsic value model is produced from this data source."
    if asset_class == "future":
        note = "Commodity/futures investability is tactical; forward-curve default risk needs exchange or OTC curve data beyond Yahoo."

    return {
        "quality_score": quality_score,
        "financial_safety_score": safety_score,
        "signals": [_signal("Model scope note", note, "moderate", "scope")],
        "ratios": [
            {"label": "Annualized volatility", "value": history_stats.get("annualized_volatility_pct"), "suffix": "%"},
            {"label": "Max drawdown", "value": history_stats.get("max_drawdown_pct"), "suffix": "%"},
            {"label": "1M return", "value": history_stats["returns_pct"].get("1m"), "suffix": "%"},
            {"label": "3M return", "value": history_stats["returns_pct"].get("3m"), "suffix": "%"},
            {"label": "6M return", "value": history_stats["returns_pct"].get("6m"), "suffix": "%"},
            {"label": "1Y return", "value": history_stats["returns_pct"].get("1y"), "suffix": "%"},
        ],
        "cash_flows": {},
        "valuation": valuation,
        "macro": macro,
        "option_arbitrage": option_arbitrage,
    }


def _build_confidence_score(
    info: dict[str, Any],
    history_stats: dict[str, Any],
    valuation_methods: list[dict[str, Any]],
    option_arbitrage: dict[str, Any],
    asset_class: str,
) -> dict[str, Any]:
    info_depth = sum(1 for key in ("longName", "sector", "industry", "marketCap", "totalRevenue", "ebitda") if info.get(key))
    history_depth = len(history_stats["price_curve"])
    option_depth = len(option_arbitrage.get("opportunities", []))
    valuation_depth = sum(1 for method in valuation_methods if method.get("fair_value") is not None)
    confidence = _mean(
        [
            _normalize_linear(float(info_depth), 2, 6),
            _normalize_linear(float(history_depth), 12, 52),
            _normalize_linear(float(valuation_depth), 1, 5) if asset_class == "equity" else 55.0,
            _normalize_linear(float(option_depth), 0, 3) if option_depth else 45.0,
        ]
    ) or 55.0
    return {
        "score": round(confidence, 1),
        "detail": {
            "info_depth": info_depth,
            "history_points": history_depth,
            "valuation_methods": valuation_depth,
            "arbitrage_signals": option_depth,
        },
    }


def _recommendation(score: float, valuation_gap_pct: float | None, asset_class: str) -> tuple[str, str]:
    if asset_class != "equity":
        if score >= 75:
            return "Tactical long bias", "setup supported by market regime and macro backdrop"
        if score >= 60:
            return "Selective", "tradable but not yet a high-conviction setup"
        if score >= 45:
            return "Watchlist", "signals are mixed"
        return "Avoid / hedge", "risk-adjusted setup is weak"

    if score >= 78 and (valuation_gap_pct or 0) > 10:
        return "High conviction", "quality and value both support a constructive stance"
    if score >= 65:
        return "Selective buy", "risk/reward is acceptable but not pristine"
    if score >= 50:
        return "Watchlist", "either value is thin or financial quality needs more work"
    return "Avoid / deep due diligence", "public-data screen does not support immediate deployment"


def _build_investability_summary(
    asset_class: str,
    price: float | None,
    valuation_gap_pct: float | None,
    scores: dict[str, float],
) -> dict[str, Any]:
    if asset_class == "equity":
        total = round(
            _mean(
                [
                    scores["valuation"] * 0.30,
                    scores["quality"] * 0.22,
                    scores["financial_safety"] * 0.22,
                    scores["market"] * 0.12,
                    scores["macro"] * 0.08,
                    scores["arbitrage"] * 0.06,
                ]
            )
            or 50.0,
            1,
        )
    else:
        total = round(
            _mean(
                [
                    scores["quality"] * 0.22,
                    scores["financial_safety"] * 0.25,
                    scores["market"] * 0.25,
                    scores["macro"] * 0.18,
                    scores["arbitrage"] * 0.10,
                ]
            )
            or 50.0,
            1,
        )

    rating, rationale = _recommendation(total, valuation_gap_pct, asset_class)
    if asset_class == "equity" and price and valuation_gap_pct is not None:
        thesis = f"Current price {price:.2f}; blended fair value gap {valuation_gap_pct:+.1f}%. The engine views this as {rationale}."
    else:
        thesis = f"The engine views this setup as {rationale}, driven mainly by market regime, macro pressure and available derivative structure."
    return {"score": total, "rating": rating, "thesis": thesis}


def _build_market_snapshot(info: dict[str, Any], history_stats: dict[str, Any]) -> dict[str, Any]:
    current = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice")) or history_stats["current_price"]
    previous = _safe_float(info.get("previousClose"))
    if previous and current:
        change = round(current - previous, 4)
        change_pct = round(change / previous * 100, 2)
    else:
        change = None
        change_pct = None
    return {
        "current": current,
        "change": change,
        "change_pct": change_pct,
        "open": _safe_float(info.get("open")),
        "prev_close": previous,
        "day_high": _safe_float(info.get("dayHigh")),
        "day_low": _safe_float(info.get("dayLow")),
        "week52_high": _safe_float(info.get("fiftyTwoWeekHigh")),
        "week52_low": _safe_float(info.get("fiftyTwoWeekLow")),
        "volume": _safe_float(info.get("volume")),
        "avg_volume_30d": history_stats.get("avg_volume_30d"),
        "currency": info.get("currency"),
    }


def _build_summary_payload(result: dict[str, Any]) -> str:
    investability = result["investability"]
    scores = result["scores"]
    valuation = result["valuation"]
    risk_signals = result["financial_risk"]["signals"][:4]
    lines = [
        f"标的: {result['symbol']} / {result['name']}",
        f"资产类型: {result['asset_class']}",
        f"可投资性总分: {investability['score']}",
        f"评级: {investability['rating']}",
        f"估值分: {scores['valuation']}, 质量分: {scores['quality']}, 财务安全分: {scores['financial_safety']}, 市场分: {scores['market']}, 宏观分: {scores['macro']}",
        f"当前价格: {result['market']['current']}",
    ]
    if valuation.get("blended_fair_value") is not None:
        lines.append(f"综合内在价值: {valuation['blended_fair_value']}, 估值偏差: {valuation['valuation_gap_pct']}%")
    if risk_signals:
        lines.append("关键风险/提示:")
        lines.extend(f"- {item['title']}: {item['detail']}" for item in risk_signals)
    lines.append(f"核心判断: {investability['thesis']}")
    return "\n".join(lines)


def _empty_frame(frame: Any) -> pd.DataFrame:
    return frame if isinstance(frame, pd.DataFrame) else pd.DataFrame()


def _safe_frame_call(loader: Any, errors: list[str] | None = None, label: str = "") -> pd.DataFrame:
    try:
        val = loader()
        if isinstance(val, pd.DataFrame):
            return val
        return pd.DataFrame()
    except Exception as exc:
        if errors is not None:
            errors.append(f"{label}:{exc}")
        return pd.DataFrame()


def _safe_value_call(loader: Any, default: Any, errors: list[str] | None = None, label: str = "") -> Any:
    try:
        val = loader()
        if hasattr(val, "empty") and val.empty:
            return default
        return val if val is not None else default
    except Exception as exc:
        if errors is not None:
            errors.append(f"{label}:{exc}")
        return default
    except Exception as exc:
        if errors is not None:
            errors.append(f"{label}:{exc}")
        return default


def _fetch_symbol_payload(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(symbol)
    errors: list[str] = []
    
    # Delegate info and basic financials to the DataRouter for high-availability
    routed_info = data_router.get_info(symbol)
    info = routed_info if routed_info else _safe_value_call(lambda: ticker.info or {}, {}, errors, "info")
    
    history = _safe_frame_call(lambda: ticker.history(period="18mo", interval="1d", auto_adjust=False), errors, "history")
    
    routed_financials = data_router.get_financials(symbol)
    financials = _safe_frame_call(lambda: routed_financials.get("income") if routed_financials.get("income") is not None else ticker.financials, errors, "financials")
    balance_sheet = _safe_frame_call(lambda: routed_financials.get("balance") if routed_financials.get("balance") is not None else ticker.balance_sheet, errors, "balance_sheet")
    cashflow = _safe_frame_call(lambda: routed_financials.get("cashflow") if routed_financials.get("cashflow") is not None else ticker.cashflow, errors, "cashflow")
    
    quarterly_financials = _safe_frame_call(lambda: ticker.quarterly_financials, errors, "quarterly_financials")
    quarterly_balance_sheet = _safe_frame_call(lambda: ticker.quarterly_balance_sheet, errors, "quarterly_balance_sheet")
    quarterly_cashflow = _safe_frame_call(lambda: ticker.quarterly_cashflow, errors, "quarterly_cashflow")
    fast_info = _safe_value_call(lambda: dict(ticker.fast_info), {}, errors, "fast_info")
    history_meta = _safe_value_call(lambda: ticker.history_metadata, {}, errors, "history_metadata")

    if fast_info:
        info.setdefault("quoteType", fast_info.get("quoteType") or history_meta.get("instrumentType"))
        info.setdefault("currency", fast_info.get("currency"))
        info.setdefault("exchange", fast_info.get("exchange"))
        info.setdefault("currentPrice", _safe_float(fast_info.get("lastPrice") or fast_info.get("regularMarketPrice")))
        info.setdefault("regularMarketPrice", _safe_float(fast_info.get("lastPrice") or fast_info.get("regularMarketPrice")))
        info.setdefault("previousClose", _safe_float(fast_info.get("previousClose")))
        info.setdefault("open", _safe_float(fast_info.get("open")))
        info.setdefault("dayHigh", _safe_float(fast_info.get("dayHigh")))
        info.setdefault("dayLow", _safe_float(fast_info.get("dayLow")))
        info.setdefault("fiftyTwoWeekHigh", _safe_float(fast_info.get("yearHigh")))
        info.setdefault("fiftyTwoWeekLow", _safe_float(fast_info.get("yearLow")))
        info.setdefault("volume", _safe_float(fast_info.get("lastVolume")))
        info.setdefault("marketCap", _safe_float(fast_info.get("marketCap")))
        info.setdefault("sharesOutstanding", _safe_float(fast_info.get("shares")))

    price_from_info = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
    if price_from_info is None and not history.empty:
        price_from_info = _safe_float(history["Close"].dropna().iloc[-1])
    if not info and price_from_info is None:
        joined = " | ".join(errors).lower()
        if "rate limit" in joined or "too many requests" in joined or "too_many_requests" in joined or "429" in joined or "limit" in joined:
            raise RuntimeError("rate limit reached for yahoo finance.")
        raise ValueError(f"No data found for '{symbol}'")

    options = []
    option_chain = None
    quote_type = str(info.get("quoteType") or "EQUITY").upper()
    if quote_type in {"EQUITY", "ETF", "INDEX"}:
        try:
            options = list(ticker.options or [])
        except Exception:
            options = []
        if options:
            try:
                chain = ticker.option_chain(options[0])
                option_chain = {"expiry": options[0], "calls": chain.calls, "puts": chain.puts}
            except Exception:
                option_chain = None

    return {
        "ticker": ticker,
        "info": info,
        "history": history,
        "financials": financials,
        "balance_sheet": balance_sheet,
        "cashflow": cashflow,
        "quarterly_financials": quarterly_financials,
        "quarterly_balance_sheet": quarterly_balance_sheet,
        "quarterly_cashflow": quarterly_cashflow,
        "options": options,
        "option_chain": option_chain,
    }


async def analyze_symbol(
    symbol: str,
    include_llm_summary: bool = True,
    demo_mode: bool = False,
    override_wacc: float | None = None,
    override_growth_rate: float | None = None,
) -> dict[str, Any]:
    loop = asyncio.get_running_loop()
    if demo_mode:
        demo = get_demo_analysis(
            symbol,
            force_demo=True,
            reason="Forced demo mode for presentation.",
        )
        if demo is None:
            raise ValueError(
                "Demo mode only supports preset sample symbols: "
                "AAPL, MSFT, TSLA, SPY, ^GSPC, GC=F, CL=F, BTC-USD, ETH-USD, EURUSD=X."
            )
        if include_llm_summary and demo.get("llm_explanation", {}).get("status") != "completed":
            demo["llm_explanation"] = await generate_qwen_summary(_build_summary_payload(demo))
        return demo

    try:
        payload = await loop.run_in_executor(None, _fetch_symbol_payload, symbol)
    except (RuntimeError, ValueError) as exc:
        if "limit" in str(exc).lower() or "rate" in str(exc).lower() or "429" in str(exc).lower():
            logger.warning(f"Rate limited on {symbol}. Falling back to demo data.")
            demo = get_demo_analysis(symbol, force_demo=True, reason="Fall back due to rate limits")
            if demo:
                return demo
        
        try:
            payload = await loop.run_in_executor(None, fetch_live_symbol_payload, symbol)
        except Exception:
            raise exc

    info = payload["info"]
    history = payload["history"]
    quote_type = str(info.get("quoteType") or "EQUITY").upper()
    asset_class = ASSET_CLASS_MAP.get(quote_type, "equity")

    history_stats = _history_stats(history)
    market_snapshot = _build_market_snapshot(info, history_stats)
    option_arbitrage = _build_option_arbitrage(
        market_snapshot["current"],
        payload["option_chain"],
        _safe_float(info.get("dividendYield")),
    )

    if asset_class == "equity":
        analysis = _build_equity_analysis(
            info,
            history,
            {
                "financials": payload["financials"],
                "balance_sheet": payload["balance_sheet"],
                "cashflow": payload["cashflow"],
                "quarterly_financials": payload["quarterly_financials"],
                "quarterly_balance_sheet": payload["quarterly_balance_sheet"],
                "quarterly_cashflow": payload["quarterly_cashflow"],
            },
            override_wacc=override_wacc,
            override_growth_rate=override_growth_rate,
        )
        macro = _build_macro_pressures(asset_class, info, history_stats["market_score"])
        valuation = analysis["valuation"]
    else:
        analysis = _build_generic_asset_analysis(asset_class, info, history_stats, option_arbitrage)
        macro = analysis["macro"]
        valuation = analysis["valuation"]

    scores = {
        "valuation": round(float(valuation["score"]), 1),
        "quality": round(float(analysis["quality_score"]), 1),
        "financial_safety": round(float(analysis["financial_safety_score"]), 1),
        "market": round(float(history_stats["market_score"]), 1),
        "macro": round(float(macro["score"]), 1),
        "arbitrage": round(float(option_arbitrage["score"]), 1),
    }

    confidence = _build_confidence_score(
        info,
        history_stats,
        valuation["methods"],
        option_arbitrage,
        asset_class,
    )
    scores["confidence"] = confidence["score"]

    investability = _build_investability_summary(
        asset_class,
        market_snapshot["current"],
        valuation["valuation_gap_pct"],
        scores,
    )

    result = {
        "symbol": symbol,
        "name": info.get("longName") or info.get("shortName") or symbol,
        "asset_class": asset_class,
        "quote_type": quote_type,
        "exchange": info.get("exchange"),
        "currency": info.get("currency"),
        "snapshot": {
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "country": info.get("country"),
            "website": info.get("website"),
            "employees": info.get("fullTimeEmployees"),
            "summary": info.get("longBusinessSummary"),
        },
        "market": {
            **market_snapshot,
            "price_curve": history_stats["price_curve"],
            "returns_pct": history_stats["returns_pct"],
            "annualized_volatility_pct": history_stats["annualized_volatility_pct"],
            "max_drawdown_pct": history_stats["max_drawdown_pct"],
            "ma50": history_stats["ma50"],
            "ma200": history_stats["ma200"],
            "regime": history_stats["regime"],
        },
        "scores": scores,
        "investability": investability,
        "valuation": valuation,
        "fundamentals": {
            "ratios": analysis["ratios"],
            "cash_flows": analysis["cash_flows"],
        },
        "financial_risk": {
            "score": analysis["financial_safety_score"],
            "level": _severity_from_score(analysis["financial_safety_score"]),
            "signals": analysis["signals"],
        },
        "macro": macro,
        "arbitrage": option_arbitrage,
        "data_confidence": confidence,
        "options": payload["options"],
        "llm_explanation": {
            "status": "disabled",
            "provider": "qwen",
            "model": None,
            "summary": None,
            "error": None,
        },
    }

    if include_llm_summary:
        result["llm_explanation"] = await generate_qwen_summary(_build_summary_payload(result))

    return result
