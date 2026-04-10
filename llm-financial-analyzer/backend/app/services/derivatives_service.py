# -*- coding: utf-8 -*-
"""
derivatives_service.py
Options, index, and derivatives arbitrage opportunity analysis:
- Put-Call Parity arbitrage detection
- Options chain analysis with Greeks estimation
- Index vs ETF arbitrage
- Futures basis arbitrage
"""
import math
import asyncio
from typing import Optional
import yfinance as yf


def _norm_cdf(x):
    """Standard normal CDF approximation."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def black_scholes(S, K, T, r, sigma, option_type="call"):
    """Black-Scholes option pricing."""
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return None
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if option_type == "call":
        return S * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)
    else:
        return K * math.exp(-r * T) * _norm_cdf(-d2) - S * _norm_cdf(-d1)


def compute_greeks(S, K, T, r, sigma):
    """Compute option Greeks (Delta, Gamma, Theta, Vega)."""
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return {}
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    nd1 = math.exp(-d1 ** 2 / 2) / math.sqrt(2 * math.pi)
    return {
        "delta_call": round(_norm_cdf(d1), 4),
        "delta_put": round(_norm_cdf(d1) - 1, 4),
        "gamma": round(nd1 / (S * sigma * math.sqrt(T)), 6),
        "theta_call": round((-S * nd1 * sigma / (2 * math.sqrt(T))
                             - r * K * math.exp(-r * T) * _norm_cdf(d2)) / 365, 4),
        "theta_put": round((-S * nd1 * sigma / (2 * math.sqrt(T))
                            + r * K * math.exp(-r * T) * _norm_cdf(-d2)) / 365, 4),
        "vega": round(S * nd1 * math.sqrt(T) / 100, 4),
    }


def put_call_parity_check(call_price, put_price, S, K, T, r):
    """
    Check put-call parity: C - P = S - K*e^(-rT)
    Returns deviation and arbitrage signals.
    """
    if None in (call_price, put_price, S, K) or T <= 0:
        return None
    theoretical_diff = S - K * math.exp(-r * T)
    actual_diff = call_price - put_price
    deviation = round(actual_diff - theoretical_diff, 4)
    pct_dev = round(abs(deviation) / S * 100, 4) if S > 0 else 0

    result = {
        "theoretical_diff": round(theoretical_diff, 4),
        "actual_diff": round(actual_diff, 4),
        "deviation": deviation,
        "deviation_pct": pct_dev,
        "arbitrage": False,
        "strategy": None,
    }

    if pct_dev > 0.5:
        result["arbitrage"] = True
        if deviation > 0:
            result["strategy"] = "Reverse conversion: Buy put + Buy stock + Sell call"
        else:
            result["strategy"] = "Conversion: Buy call + Sell stock + Sell put"

    return result


async def analyze_derivatives(symbol: str, risk_free_rate: float = 0.05) -> dict:
    """Full derivatives analysis for a symbol."""
    loop = asyncio.get_event_loop()

    def _fetch():
        t = yf.Ticker(symbol)
        info = t.info or {}
        options_dates = []
        chains = []
        try:
            options_dates = list(t.options or [])
            if options_dates:
                # Analyze first available expiry
                chain = t.option_chain(options_dates[0])
                calls = chain.calls.to_dict("records") if hasattr(chain, "calls") else []
                puts = chain.puts.to_dict("records") if hasattr(chain, "puts") else []
                chains.append({
                    "expiry": options_dates[0],
                    "calls": calls[:20],
                    "puts": puts[:20],
                })
        except Exception:
            pass
        return info, options_dates, chains

    info, options_dates, chains = await loop.run_in_executor(None, _fetch)

    spot = info.get("currentPrice") or info.get("regularMarketPrice") or 0
    arbitrage_opportunities = []
    options_analysis = []

    for chain_data in chains:
        expiry = chain_data["expiry"]
        calls = chain_data["calls"]
        puts = chain_data["puts"]

        # Build strike -> price map
        call_map = {}
        for c in calls:
            strike = c.get("strike")
            if strike:
                call_map[strike] = {
                    "price": c.get("lastPrice", 0),
                    "bid": c.get("bid", 0),
                    "ask": c.get("ask", 0),
                    "iv": c.get("impliedVolatility", 0),
                    "volume": c.get("volume", 0),
                    "oi": c.get("openInterest", 0),
                }

        put_map = {}
        for p in puts:
            strike = p.get("strike")
            if strike:
                put_map[strike] = {
                    "price": p.get("lastPrice", 0),
                    "bid": p.get("bid", 0),
                    "ask": p.get("ask", 0),
                    "iv": p.get("impliedVolatility", 0),
                    "volume": p.get("volume", 0),
                    "oi": p.get("openInterest", 0),
                }

        # Days to expiry (approximate)
        from datetime import datetime
        try:
            exp_date = datetime.strptime(expiry, "%Y-%m-%d")
            days = (exp_date - datetime.now()).days
            T = max(days / 365, 0.001)
        except Exception:
            T = 30 / 365

        # Check put-call parity for matching strikes
        for strike in sorted(set(call_map.keys()) & set(put_map.keys())):
            call_p = call_map[strike]["price"]
            put_p = put_map[strike]["price"]
            if call_p > 0 and put_p > 0:
                parity = put_call_parity_check(call_p, put_p, spot, strike, T, risk_free_rate)
                if parity and parity["arbitrage"]:
                    arbitrage_opportunities.append({
                        "type": "Put-Call Parity",
                        "strike": strike,
                        "expiry": expiry,
                        "call_price": call_p,
                        "put_price": put_p,
                        **parity,
                    })

            # Black-Scholes theoretical pricing
            avg_iv = (call_map[strike]["iv"] + put_map[strike]["iv"]) / 2
            if avg_iv > 0 and spot > 0:
                bs_call = black_scholes(spot, strike, T, risk_free_rate, avg_iv, "call")
                bs_put = black_scholes(spot, strike, T, risk_free_rate, avg_iv, "put")
                greeks = compute_greeks(spot, strike, T, risk_free_rate, avg_iv)

                if bs_call and bs_put:
                    options_analysis.append({
                        "strike": strike,
                        "expiry": expiry,
                        "call_market": call_p,
                        "call_theoretical": round(bs_call, 2),
                        "call_mispricing": round(call_p - bs_call, 2) if call_p else None,
                        "put_market": put_p,
                        "put_theoretical": round(bs_put, 2),
                        "put_mispricing": round(put_p - bs_put, 2) if put_p else None,
                        "iv": round(avg_iv, 4),
                        "greeks": greeks,
                    })

    # Futures basis arbitrage (for future-type assets)
    basis_arbitrage = None
    if info.get("quoteType") == "FUTURE":
        spot_idx = info.get("underlyingSymbol")
        if spot_idx:
            try:
                idx_ticker = yf.Ticker(spot_idx)
                idx_info = idx_ticker.info or {}
                idx_price = idx_info.get("currentPrice") or idx_info.get("regularMarketPrice")
                if idx_price and spot:
                    basis = spot - idx_price
                    basis_pct = round(basis / idx_price * 100, 4)
                    basis_arbitrage = {
                        "future_price": spot,
                        "index_price": idx_price,
                        "basis": round(basis, 4),
                        "basis_pct": basis_pct,
                        "arbitrage": abs(basis_pct) > 0.5,
                        "strategy": ("Cash-and-carry" if basis_pct > 0.5
                                     else "Reverse cash-and-carry" if basis_pct < -0.5
                                     else "No significant basis spread"),
                    }
            except Exception:
                pass

    return {
        "symbol": symbol,
        "spot_price": spot,
        "options_dates": options_dates,
        "options_analysis": options_analysis[:30],
        "arbitrage_opportunities": arbitrage_opportunities,
        "basis_arbitrage": basis_arbitrage,
        "summary": {
            "total_options_analyzed": len(options_analysis),
            "arbitrage_count": len(arbitrage_opportunities),
            "has_basis_arbitrage": basis_arbitrage["arbitrage"] if basis_arbitrage else False,
        },
    }
