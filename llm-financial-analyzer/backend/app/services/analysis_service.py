# -*- coding: utf-8 -*-
"""
analysis_service.py
Comprehensive financial analysis service with:
- Benford's Law fraud detection
- Cash flow fraud detector
- Compliance analyzer
- Multi-method valuation (DCF, P/E, P/B, EV/EBITDA, DDM, Graham, PEG, NCAV)
- Intrinsic value vs market price comparison
- Investability scoring (normalized 0-100)
- Financial report risk normalization
- Macro factor analysis
"""
import math
import asyncio
from collections import Counter
import yfinance as yf


# ═══════════════════════ Benford's Law Analyzer ═══════════════════════

class BenfordAnalyzer:
    BENFORD = {str(d): math.log10(1 + 1 / d) for d in range(1, 10)}

    NUMERIC_KEYS = [
        "totalRevenue", "grossProfits", "netIncomeToCommon", "totalCash",
        "totalDebt", "freeCashflow", "operatingCashflow", "ebitda",
        "marketCap", "enterpriseValue", "totalAssets", "totalCurrentAssets",
        "totalCurrentLiabilities", "longTermDebt", "capitalExpenditures",
        "netReceivables", "inventory", "costOfRevenue",
    ]

    @classmethod
    def _leading(cls, values):
        digits = []
        for v in values:
            try:
                s = str(abs(float(v))).replace(".", "").lstrip("0")
                if s and s[0].isdigit() and s[0] != "0":
                    digits.append(s[0])
            except Exception:
                pass
        return digits

    @classmethod
    def analyze(cls, info: dict) -> dict:
        values = [info[k] for k in cls.NUMERIC_KEYS if info.get(k) and info[k] != "N/A"]
        if len(values) < 5:
            return {"score": 50, "detail": "Financial fields insufficient for Benford analysis",
                    "chi2": None, "mad": None, "dist": {}, "n": len(values), "flags": []}

        digits = cls._leading(values)
        if not digits:
            return {"score": 50, "detail": "No valid numeric data", "chi2": None,
                    "mad": None, "dist": {}, "n": 0, "flags": []}

        obs = Counter(digits)
        n = len(digits)
        chi2 = 0.0
        mad = 0.0
        dist = {}
        for d in range(1, 10):
            key = str(d)
            exp = cls.BENFORD[key] * n
            o = obs.get(key, 0)
            obs_pct = round(o / n, 4) if n else 0
            exp_pct = round(cls.BENFORD[key], 4)
            dist[key] = {"observed": obs_pct, "expected": exp_pct}
            if exp > 0:
                chi2 += (o - exp) ** 2 / exp
            mad += abs(obs_pct - exp_pct)

        mad = round(mad / 9, 4)
        flags = []

        if chi2 < 5:
            score, verdict = 90, "Excellent - highly conformant to Benford distribution"
        elif chi2 < 10:
            score, verdict = 75, "Good - basic conformance to Benford distribution"
        elif chi2 < 15.51:
            score, verdict = 60, "Moderate - slight deviation, use with other metrics"
            flags.append("Minor deviation from expected first-digit distribution")
        elif chi2 < 25:
            score, verdict = 35, "Warning - significant deviation from Benford's Law"
            flags.append("Significant deviation detected - possible data manipulation")
        else:
            score, verdict = 15, "Anomaly - strong deviation, possible financial manipulation"
            flags.append("Critical: First-digit distribution strongly deviates from Benford's Law")

        if mad > 0.015:
            flags.append(f"Mean Absolute Deviation {mad:.4f} exceeds conformity threshold")

        return {"score": score, "chi2": round(chi2, 3), "mad": mad,
                "detail": verdict, "dist": dist, "n": n, "flags": flags}


# ═══════════════════════ Fraud Detector ═══════════════════════

class FraudDetector:
    @staticmethod
    def analyze(info: dict) -> dict:
        scores, flags = [], []

        ocf = info.get("operatingCashflow") or info.get("operatingCashFlow")
        ni = info.get("netIncomeToCommon")
        ocf_quality = None
        if ocf and ni and ni != 0:
            ratio = ocf / ni
            ocf_quality = round(ratio, 2)
            if ratio > 1.2:
                scores.append(90)
                flags.append({"icon": "ok", "msg": f"OCF/Net Income {ratio:.2f} > 1.2 - excellent cash quality"})
            elif ratio > 0.8:
                scores.append(70)
                flags.append({"icon": "ok", "msg": f"OCF/Net Income {ratio:.2f} - normal"})
            elif ratio > 0.5:
                scores.append(45)
                flags.append({"icon": "warn", "msg": f"OCF/Net Income {ratio:.2f} - below average"})
            else:
                scores.append(15)
                flags.append({"icon": "err", "msg": f"OCF/Net Income {ratio:.2f} < 0.5 - poor earnings quality"})

        rev = info.get("totalRevenue")
        recv = info.get("netReceivables")
        recv_days = None
        if rev and recv and recv > 0:
            days = recv / rev * 365
            recv_days = round(days, 1)
            if days < 45:
                scores.append(85)
                flags.append({"icon": "ok", "msg": f"Receivable days {days:.0f} - healthy"})
            elif days < 90:
                scores.append(65)
                flags.append({"icon": "warn", "msg": f"Receivable days {days:.0f} - slightly long"})
            else:
                scores.append(25)
                flags.append({"icon": "err", "msg": f"Receivable days {days:.0f} - abnormally long"})

        cogs = info.get("costOfRevenue")
        inv = info.get("inventory")
        inv_days = None
        if cogs and inv and inv > 0:
            days_inv = inv / cogs * 365
            inv_days = round(days_inv, 1)
            if days_inv < 60:
                scores.append(85)
                flags.append({"icon": "ok", "msg": f"Inventory days {days_inv:.0f} - good"})
            elif days_inv < 120:
                scores.append(60)
                flags.append({"icon": "warn", "msg": f"Inventory days {days_inv:.0f} - elevated"})
            else:
                scores.append(20)
                flags.append({"icon": "err", "msg": f"Inventory days {days_inv:.0f} - very high"})

        gm = info.get("grossMargins")
        sector = info.get("sector", "")
        if gm:
            if "Technology" in sector:
                if gm > 0.4:
                    scores.append(80)
                    flags.append({"icon": "ok", "msg": f"Tech gross margin {gm * 100:.1f}% - reasonable"})
                else:
                    scores.append(40)
                    flags.append({"icon": "warn", "msg": f"Tech gross margin {gm * 100:.1f}% - low for sector"})
            else:
                if 0.15 < gm < 0.7:
                    scores.append(75)
                    flags.append({"icon": "ok", "msg": f"Gross margin {gm * 100:.1f}% - within normal range"})
                else:
                    scores.append(40)
                    flags.append({"icon": "warn", "msg": f"Gross margin {gm * 100:.1f}% - outside typical range"})

        ta = info.get("totalAssets")
        td = info.get("totalDebt")
        if ta and td and ta > 0:
            lev = td / ta
            if lev < 0.3:
                scores.append(90)
                flags.append({"icon": "ok", "msg": f"Debt ratio {lev * 100:.1f}% - conservative"})
            elif lev < 0.6:
                scores.append(70)
                flags.append({"icon": "ok", "msg": f"Debt ratio {lev * 100:.1f}% - normal"})
            elif lev < 0.8:
                scores.append(40)
                flags.append({"icon": "warn", "msg": f"Debt ratio {lev * 100:.1f}% - elevated"})
            else:
                scores.append(15)
                flags.append({"icon": "err", "msg": f"Debt ratio {lev * 100:.1f}% - high risk"})

        capx = info.get("capitalExpenditures")
        if capx and ocf:
            capx_ratio = abs(capx) / abs(ocf) if ocf != 0 else 0
            if capx_ratio > 0.9:
                scores.append(20)
                flags.append({"icon": "err", "msg": f"CapEx/OCF {capx_ratio * 100:.0f}% - possible asset inflation"})
            elif capx_ratio > 0.6:
                scores.append(50)
                flags.append({"icon": "warn", "msg": f"CapEx/OCF {capx_ratio * 100:.0f}% - watch closely"})
            else:
                scores.append(80)
                flags.append({"icon": "ok", "msg": "CapEx ratio reasonable"})

        final = round(sum(scores) / len(scores)) if scores else 50
        return {
            "score": final, "flags": flags,
            "ocf_quality": ocf_quality,
            "receivables_days": recv_days,
            "inventory_days": inv_days,
        }


# ═══════════════════════ Compliance Analyzer ═══════════════════════

class ComplianceAnalyzer:
    OFFSHORE = ["cayman", "virgin islands", "bermuda", "panama", "bahamas",
                "luxembourg", "liechtenstein", "isle of man", "jersey", "guernsey"]

    @classmethod
    def analyze(cls, info: dict) -> dict:
        flags, scores = [], []
        country = (info.get("country") or "").lower()
        address = (info.get("address1") or "").lower()
        found_offshore = any(kw in country or kw in address for kw in cls.OFFSHORE)
        if found_offshore:
            scores.append(30)
            flags.append({"icon": "err", "msg": "Offshore registration detected - elevated compliance risk"})
        else:
            scores.append(80)
            flags.append({"icon": "ok", "msg": f"Domicile: {info.get('country', 'N/A')} - no offshore flag"})

        exch = info.get("exchange", "")
        if exch in ("HKEX", "SHA", "SHE"):
            scores.append(60)
            flags.append({"icon": "warn", "msg": f"Exchange {exch} - disclosure standards differ from SEC"})
        else:
            scores.append(85)
            flags.append({"icon": "ok", "msg": f"Exchange {exch} - mainstream regulatory framework"})

        auditor = info.get("auditRisk") or info.get("overallRisk")
        if auditor:
            risk = int(auditor)
            if risk <= 3:
                scores.append(85)
                flags.append({"icon": "ok", "msg": f"Overall risk score: {risk}/10 - low"})
            elif risk <= 6:
                scores.append(60)
                flags.append({"icon": "warn", "msg": f"Overall risk score: {risk}/10 - moderate"})
            else:
                scores.append(25)
                flags.append({"icon": "err", "msg": f"Overall risk score: {risk}/10 - high"})

        board = info.get("boardRisk")
        if board:
            b = int(board)
            if b <= 3:
                scores.append(85)
                flags.append({"icon": "ok", "msg": f"Board risk: {b}/10"})
            elif b <= 6:
                scores.append(55)
                flags.append({"icon": "warn", "msg": f"Board risk: {b}/10"})
            else:
                scores.append(20)
                flags.append({"icon": "err", "msg": f"Board risk: {b}/10 - attention required"})

        final = round(sum(scores) / len(scores)) if scores else 50
        currency = info.get("currency", "N/A")
        return {"score": final, "flags": flags, "exchange": exch, "currency": currency}


# ═══════════════════════ Integrity Scorer ═══════════════════════

class IntegrityScorer:
    WEIGHTS = {"benford": 0.30, "fraud": 0.45, "compliance": 0.25}

    @classmethod
    def compute(cls, benford_score, fraud_score, compliance_score) -> dict:
        raw = (benford_score * cls.WEIGHTS["benford"]
               + fraud_score * cls.WEIGHTS["fraud"]
               + compliance_score * cls.WEIGHTS["compliance"])
        score = round(raw, 1)
        if score >= 80:
            grade, color = "A", "#a6e3a1"
        elif score >= 65:
            grade, color = "B", "#a6e3a1"
        elif score >= 50:
            grade, color = "C", "#f9e2af"
        elif score >= 35:
            grade, color = "D", "#fab387"
        else:
            grade, color = "F", "#f38ba8"
        return {"score": score, "grade": grade, "color": color}


# ═══════════════════════ Valuation Engine ═══════════════════════

SECTOR_PE = {
    "Technology": 25, "Healthcare": 22, "Consumer Cyclical": 18,
    "Financial Services": 14, "Energy": 12, "Utilities": 17,
    "Real Estate": 20, "Industrials": 16, "Basic Materials": 13,
    "Communication Services": 20, "Consumer Defensive": 19,
}
SECTOR_PB = {
    "Technology": 5.0, "Healthcare": 4.0, "Financial Services": 1.4,
    "Energy": 1.5, "Utilities": 1.8, "Real Estate": 1.6,
    "Industrials": 2.5, "Basic Materials": 2.0, "Consumer Cyclical": 3.0,
    "Communication Services": 3.5, "Consumer Defensive": 4.0,
}
SECTOR_EV = {
    "Technology": 20, "Healthcare": 18, "Consumer Cyclical": 12,
    "Financial Services": 10, "Energy": 8, "Utilities": 10,
    "Real Estate": 15, "Industrials": 12, "Basic Materials": 9,
    "Communication Services": 15, "Consumer Defensive": 14,
}


def _fmt(v):
    if isinstance(v, (int, float)):
        av = abs(v)
        if av >= 1e12:
            return f"{v / 1e12:.3f}T"
        if av >= 1e9:
            return f"{v / 1e9:.3f}B"
        if av >= 1e6:
            return f"{v / 1e6:.3f}M"
        return f"{v:,.2f}"
    return str(v)


def dcf_valuation(info, growth_rate=0.10, terminal_rate=0.03, discount_rate=0.10, years=10):
    fcf = info.get("freeCashflow")
    if not fcf or fcf <= 0:
        return {"method": "DCF", "error": "Free cash flow unavailable or negative"}
    shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
    if not shares:
        return {"method": "DCF", "error": "Shares outstanding data missing"}
    projections = []
    cf, pv_sum = fcf, 0.0
    for i in range(1, years + 1):
        cf *= (1 + growth_rate)
        pv = cf / (1 + discount_rate) ** i
        pv_sum += pv
        projections.append({"year": i, "fcf": round(cf, 0), "pv": round(pv, 0)})
    terminal_value = cf * (1 + terminal_rate) / (discount_rate - terminal_rate)
    pv_terminal = terminal_value / (1 + discount_rate) ** years
    enterprise_val = pv_sum + pv_terminal
    equity_val = enterprise_val + (info.get("totalCash") or 0) - (info.get("totalDebt") or 0)
    fair_value = equity_val / shares
    return {
        "method": "DCF (Discounted Cash Flow)",
        "fair_value": round(fair_value, 2),
        "enterprise_val": _fmt(enterprise_val),
        "pv_fcf": _fmt(pv_sum),
        "pv_terminal": _fmt(pv_terminal),
        "projections": projections,
        "params": {"growth_rate": growth_rate, "terminal_rate": terminal_rate,
                   "discount_rate": discount_rate, "years": years},
    }


def pe_valuation(info):
    eps = info.get("trailingEps") or info.get("forwardEps")
    if not eps:
        return {"method": "P/E", "error": "EPS data missing"}
    sector = info.get("sector", "")
    ref_pe = SECTOR_PE.get(sector, 18)
    fair = eps * ref_pe
    return {
        "method": "P/E Ratio Valuation",
        "fair_value": round(fair, 2),
        "current_pe": round(info["trailingPE"], 2) if info.get("trailingPE") else None,
        "sector_avg_pe": ref_pe,
        "eps": round(eps, 4),
        "sector": sector,
    }


def pb_valuation(info):
    bvps = info.get("bookValue")
    if not bvps:
        return {"method": "P/B", "error": "Book value data missing"}
    sector = info.get("sector", "")
    ref_pb = SECTOR_PB.get(sector, 2.5)
    fair = bvps * ref_pb
    return {
        "method": "P/B Ratio Valuation",
        "fair_value": round(fair, 2),
        "current_pb": round(info["priceToBook"], 2) if info.get("priceToBook") else None,
        "sector_avg_pb": ref_pb,
        "bvps": round(bvps, 2),
        "sector": sector,
    }


def ev_ebitda_valuation(info):
    ebitda = info.get("ebitda")
    shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
    if not ebitda or not shares:
        return {"method": "EV/EBITDA", "error": "EBITDA or shares data missing"}
    sector = info.get("sector", "")
    ref = SECTOR_EV.get(sector, 12)
    cash, debt = info.get("totalCash") or 0, info.get("totalDebt") or 0
    implied_ev = ebitda * ref
    fair = (implied_ev + cash - debt) / shares
    ev = info.get("enterpriseValue")
    current_mult = round(ev / ebitda, 2) if (ev and ebitda) else None
    return {
        "method": "EV/EBITDA Valuation",
        "fair_value": round(fair, 2),
        "ebitda": _fmt(ebitda),
        "current_multiple": current_mult,
        "sector_avg_mult": ref,
        "sector": sector,
    }


def ddm_valuation(info, required_return=0.10):
    div_rate = info.get("dividendRate")
    if not div_rate or div_rate <= 0:
        return {"method": "DDM", "error": "No dividend data - DDM not applicable"}
    growth = info.get("earningsGrowth") or info.get("revenueGrowth") or 0.05
    if growth >= required_return:
        growth = required_return * 0.7
    fair = div_rate * (1 + growth) / (required_return - growth)
    return {
        "method": "DDM (Dividend Discount Model)",
        "fair_value": round(fair, 2),
        "dividend_rate": round(div_rate, 4),
        "growth_assumed": round(growth, 4),
        "required_return": required_return,
    }


def graham_valuation(info):
    """Benjamin Graham intrinsic value: V = sqrt(22.5 * EPS * BVPS)"""
    eps = info.get("trailingEps")
    bvps = info.get("bookValue")
    if not eps or eps <= 0 or not bvps or bvps <= 0:
        return {"method": "Graham Number", "error": "EPS or Book Value missing/negative"}
    graham = math.sqrt(22.5 * eps * bvps)
    return {
        "method": "Graham Number",
        "fair_value": round(graham, 2),
        "eps": round(eps, 4),
        "bvps": round(bvps, 2),
        "formula": "sqrt(22.5 * EPS * BVPS)",
    }


def peg_valuation(info):
    """PEG ratio valuation"""
    eps = info.get("trailingEps") or info.get("forwardEps")
    growth = info.get("earningsGrowth") or info.get("revenueGrowth")
    pe = info.get("trailingPE")
    if not eps or not growth or growth <= 0:
        return {"method": "PEG", "error": "EPS or growth rate missing"}
    fair_pe = growth * 100
    fair_pe = min(fair_pe, 40)
    fair = eps * fair_pe
    peg = round(pe / (growth * 100), 2) if pe and growth else None
    return {
        "method": "PEG Ratio Valuation",
        "fair_value": round(fair, 2),
        "current_pe": round(pe, 2) if pe else None,
        "fair_pe": round(fair_pe, 2),
        "peg_ratio": peg,
        "growth_rate": round(growth, 4),
    }


def ncav_valuation(info):
    """Net Current Asset Value per share"""
    ca = info.get("totalCurrentAssets")
    tl = info.get("totalCurrentLiabilities")
    ltd = info.get("longTermDebt") or 0
    shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
    if not ca or not tl or not shares:
        return {"method": "NCAV", "error": "Current assets or liabilities data missing"}
    ncav = (ca - tl - ltd) / shares
    return {
        "method": "NCAV (Net Current Asset Value)",
        "fair_value": round(ncav, 2),
        "current_assets": _fmt(ca),
        "current_liabilities": _fmt(tl),
        "long_term_debt": _fmt(ltd),
    }


# ═══════════════════════ Intrinsic Value Comparison ═══════════════════════

def compute_intrinsic_value(valuation: dict, current_price: float) -> dict:
    """Composite intrinsic value from all methods vs market price."""
    methods = []
    fair_values = []
    for key, val in valuation.items():
        if isinstance(val, dict) and "fair_value" in val and not val.get("error"):
            fv = val["fair_value"]
            if isinstance(fv, (int, float)) and fv > 0:
                methods.append({"method": val.get("method", key), "fair_value": fv})
                fair_values.append(fv)

    if not fair_values or not current_price:
        return {"composite_fair_value": None, "current_price": current_price,
                "upside_pct": None, "verdict": "Insufficient data", "methods": methods}

    weights = []
    for m in methods:
        w = 2.0 if "DCF" in m["method"] else 1.0
        weights.append(w)
    total_w = sum(weights)
    composite = sum(fv * w for fv, w in zip(fair_values, weights)) / total_w
    composite = round(composite, 2)

    upside = round((composite - current_price) / current_price * 100, 2)
    if upside > 30:
        verdict = "Significantly Undervalued"
    elif upside > 10:
        verdict = "Undervalued"
    elif upside > -10:
        verdict = "Fairly Valued"
    elif upside > -30:
        verdict = "Overvalued"
    else:
        verdict = "Significantly Overvalued"

    return {
        "composite_fair_value": composite,
        "current_price": current_price,
        "upside_pct": upside,
        "verdict": verdict,
        "methods": methods,
    }


# ═══════════════════════ Investability Scoring ═══════════════════════

def compute_investability(info: dict, integrity_score: float, valuation: dict,
                          current_price: float) -> dict:
    """
    Investability score (0-100):
    - Integrity 25%: Benford + fraud + compliance
    - Valuation upside 25%: intrinsic vs market price
    - Financial health 20%: margins, FCF, debt
    - Growth 15%: revenue/earnings growth
    - Risk 15%: beta, volatility
    """
    components = {}

    components["integrity"] = {"score": round(integrity_score, 1), "weight": 0.25}

    intrinsic = compute_intrinsic_value(valuation, current_price)
    upside = intrinsic.get("upside_pct")
    if upside is not None:
        if upside > 50:
            val_score = 95
        elif upside > 30:
            val_score = 85
        elif upside > 10:
            val_score = 70
        elif upside > 0:
            val_score = 55
        elif upside > -10:
            val_score = 40
        elif upside > -30:
            val_score = 25
        else:
            val_score = 10
    else:
        val_score = 50
    components["valuation_upside"] = {"score": val_score, "weight": 0.25}

    health_scores = []
    pm = info.get("profitMargins")
    if pm is not None:
        health_scores.append(min(90, max(10, int(pm * 200 + 50))))
    ocf = info.get("operatingCashflow")
    fcf = info.get("freeCashflow")
    if ocf and fcf and ocf > 0:
        health_scores.append(min(90, max(10, int(fcf / ocf * 100))))
    td = info.get("totalDebt") or 0
    ta = info.get("totalAssets") or 1
    if ta > 0:
        debt_ratio = td / ta
        health_scores.append(max(10, int(90 - debt_ratio * 100)))
    roe = info.get("returnOnEquity")
    if roe is not None:
        health_scores.append(min(95, max(10, int(roe * 200 + 50))))
    health_score = round(sum(health_scores) / len(health_scores)) if health_scores else 50
    components["financial_health"] = {"score": health_score, "weight": 0.20}

    growth_scores = []
    eg = info.get("earningsGrowth")
    if eg is not None:
        growth_scores.append(min(95, max(10, int(eg * 200 + 50))))
    rg = info.get("revenueGrowth")
    if rg is not None:
        growth_scores.append(min(95, max(10, int(rg * 200 + 50))))
    growth_score = round(sum(growth_scores) / len(growth_scores)) if growth_scores else 50
    components["growth"] = {"score": growth_score, "weight": 0.15}

    beta = info.get("beta")
    risk_score = 50
    if beta is not None:
        if beta < 0.5:
            risk_score = 90
        elif beta < 0.8:
            risk_score = 75
        elif beta < 1.2:
            risk_score = 60
        elif beta < 1.5:
            risk_score = 40
        else:
            risk_score = 20
    components["risk"] = {"score": risk_score, "weight": 0.15}

    total = sum(c["score"] * c["weight"] for c in components.values())
    total = round(total, 1)

    if total >= 80:
        grade, recommendation = "A", "Highly Investable"
    elif total >= 65:
        grade, recommendation = "B", "Moderately Investable"
    elif total >= 50:
        grade, recommendation = "C", "Cautiously Investable"
    elif total >= 35:
        grade, recommendation = "D", "Low Investability"
    else:
        grade, recommendation = "F", "Not Recommended"

    return {
        "score": total, "grade": grade,
        "recommendation": recommendation,
        "components": components,
        "intrinsic_value": intrinsic,
    }


# ═══════════════════════ Risk Normalization ═══════════════════════

def compute_risk_normalized(info: dict) -> dict:
    """Normalize all risk metrics to 0-1 scale."""
    risks = {}

    beta = info.get("beta")
    risks["market_risk"] = round(min(1.0, max(0.0, (beta - 0.5) / 1.5)), 3) if beta else 0.5

    td = info.get("totalDebt") or 0
    ta = info.get("totalAssets") or 1
    risks["financial_risk"] = round(min(1.0, td / ta), 3) if ta > 0 else 0.5

    om = info.get("operatingMargins")
    risks["operational_risk"] = round(max(0.0, 1.0 - (om or 0.1) * 3), 3)

    ca = info.get("totalCurrentAssets") or 0
    cl = info.get("totalCurrentLiabilities") or 1
    current_ratio = ca / cl if cl > 0 else 1.0
    risks["liquidity_risk"] = round(max(0.0, min(1.0, 1.0 - current_ratio / 3)), 3)

    pe = info.get("trailingPE")
    risks["valuation_risk"] = round(min(1.0, pe / 50), 3) if pe and pe > 0 else 0.5

    weights = {"market_risk": 0.25, "financial_risk": 0.25, "operational_risk": 0.20,
               "liquidity_risk": 0.15, "valuation_risk": 0.15}
    overall = sum(risks.get(k, 0.5) * w for k, w in weights.items())
    risks["overall"] = round(overall, 3)

    details = []
    for k, v in risks.items():
        if k == "overall":
            continue
        label = k.replace("_", " ").title()
        if v > 0.7:
            details.append(f"High {label}: {v:.2f}")
        elif v > 0.4:
            details.append(f"Moderate {label}: {v:.2f}")
        else:
            details.append(f"Low {label}: {v:.2f}")
    risks["details"] = details
    return risks


# ═══════════════════════ Macro Factors ═══════════════════════

MACRO_FACTORS = {
    "EQUITY": {
        "Geopolitics": [
            "Revenue geography determines geopolitical risk exposure",
            "Sanctions/export controls may affect supply chains",
            "US-China competition affecting semiconductors, rare earths",
        ],
        "Currency & Rates": [
            "Fed rate hike cycles compress valuations (higher DCF discount rate)",
            "Strong USD depresses multinational overseas revenue",
            "FX volatility affects raw material procurement costs",
        ],
        "Sector Cycle": [
            "Note sector business cycle position",
            "PMI/ISM data is a leading indicator for industrials/materials",
            "Consumer Confidence Index affects discretionary sectors",
        ],
    },
    "CRYPTOCURRENCY": {
        "Regulation": [
            "SEC classification affects compliance costs",
            "Country bans/license policies affect trading volumes",
        ],
        "On-chain Data": [
            "Exchange net inflow/outflow reflects sentiment",
            "Active addresses and gas fees reflect usage",
        ],
        "Macro Correlation": [
            "BTC-Nasdaq correlation surges during risk-off",
            "Fed policy pivot is key for crypto bull markets",
        ],
    },
    "FUTURE": {
        "Geopolitics": [
            "OPEC+ production policy determines oil futures levels",
            "Conflicts affect wheat, gas, oil supplies",
        ],
        "Climate": [
            "El Nino/La Nina impacts agricultural output",
            "Hurricane season affects Gulf crude production",
        ],
    },
    "FOREX": {
        "Rate Differentials": [
            "Interest rate differentials drive FX medium-term trends",
            "CB guidance triggers immediate FX moves",
        ],
        "Safe-haven Flows": [
            "USD/JPY/CHF strengthen during risk events",
            "EM currencies face pressure in risk-off",
        ],
    },
    "OPTION": {
        "Implied Volatility": [
            "IV rank and IV percentile gauge option premium richness",
            "Earnings events cause IV crush post-announcement",
        ],
        "Greeks": [
            "Delta determines directional risk",
            "Gamma risk increases near expiration for ATM options",
            "Theta decay accelerates in final 30 days",
        ],
        "Put-Call Parity": [
            "Deviation from put-call parity may signal arbitrage",
            "Dividend expectations affect pricing",
        ],
    },
    "INDEX": {
        "Macro Indicators": [
            "GDP, employment and inflation directly impact index levels",
            "Central bank policy shifts cause broad revaluation",
        ],
        "Flows": [
            "ETF fund flows indicate passive allocation trends",
            "Futures positioning shows institutional sentiment",
        ],
    },
    "BOND": {
        "Yield Curve": [
            "Inverted yield curve signals recession risk",
            "Credit spreads widening signals default risk",
        ],
        "Monetary Policy": [
            "Central bank rate decisions impact short-end yields",
            "QE/QT programs affect bond supply-demand",
        ],
    },
}


def get_macro_factors(quote_type: str) -> dict:
    mapping = {
        "EQUITY": "EQUITY", "FUTURE": "FUTURE", "OPTION": "OPTION",
        "CRYPTOCURRENCY": "CRYPTOCURRENCY", "FOREX": "FOREX",
        "INDEX": "INDEX", "ETF": "EQUITY", "MUTUALFUND": "EQUITY", "BOND": "BOND",
    }
    key = mapping.get(quote_type.upper(), "EQUITY")
    return MACRO_FACTORS.get(key, MACRO_FACTORS["EQUITY"])


# ═══════════════════════ Main Analysis ═══════════════════════

async def analyze_symbol(
    symbol: str,
    dcf_growth: float = 0.10,
    dcf_terminal: float = 0.03,
    dcf_discount: float = 0.10,
    dcf_years: int = 10,
) -> dict:
    loop = asyncio.get_event_loop()

    def _fetch():
        t = yf.Ticker(symbol)
        info = t.info
        if not info:
            raise ValueError(f"No data found for '{symbol}'")
        options = []
        try:
            options = list(t.options or [])
        except Exception:
            pass
        return info, options

    info, options = await loop.run_in_executor(None, _fetch)

    benford = BenfordAnalyzer.analyze(info)
    fraud = FraudDetector.analyze(info)
    compliance = ComplianceAnalyzer.analyze(info)
    integrity = IntegrityScorer.compute(benford["score"], fraud["score"], compliance["score"])

    valuation = {}
    if integrity["score"] >= 20:
        valuation = {
            "dcf": dcf_valuation(info, dcf_growth, dcf_terminal, dcf_discount, dcf_years),
            "pe": pe_valuation(info),
            "pb": pb_valuation(info),
            "ev_ebitda": ev_ebitda_valuation(info),
            "ddm": ddm_valuation(info),
            "graham": graham_valuation(info),
            "peg": peg_valuation(info),
            "ncav": ncav_valuation(info),
        }

    price = info.get("currentPrice") or info.get("regularMarketPrice")
    prev = info.get("previousClose")
    change = round(price - prev, 4) if price and prev else None
    change_pct = round(change / prev * 100, 2) if change and prev else None

    investability = compute_investability(info, integrity["score"], valuation, price or 0)
    risk_normalized = compute_risk_normalized(info)

    return {
        "symbol": symbol,
        "name": info.get("longName", symbol),
        "quote_type": info.get("quoteType", "EQUITY"),
        "price": {
            "current": price,
            "change": change,
            "change_pct": change_pct,
            "open": info.get("open"),
            "prev_close": prev,
            "day_high": info.get("dayHigh"),
            "day_low": info.get("dayLow"),
            "week52_high": info.get("fiftyTwoWeekHigh"),
            "week52_low": info.get("fiftyTwoWeekLow"),
            "volume": info.get("volume"),
            "currency": info.get("currency", ""),
        },
        "company": {
            "name": info.get("longName", symbol),
            "industry": info.get("industry"),
            "sector": info.get("sector"),
            "country": info.get("country"),
            "exchange": info.get("exchange"),
            "website": info.get("website"),
            "employees": info.get("fullTimeEmployees"),
            "summary": info.get("longBusinessSummary", ""),
        },
        "financials": {
            "market_cap": info.get("marketCap"),
            "total_revenue": info.get("totalRevenue"),
            "gross_profits": info.get("grossProfits"),
            "net_income": info.get("netIncomeToCommon"),
            "free_cashflow": info.get("freeCashflow"),
            "operating_cashflow": info.get("operatingCashflow"),
            "ebitda": info.get("ebitda"),
            "total_cash": info.get("totalCash"),
            "total_debt": info.get("totalDebt"),
            "total_assets": info.get("totalAssets"),
            "gross_margins": info.get("grossMargins"),
            "operating_margins": info.get("operatingMargins"),
            "profit_margins": info.get("profitMargins"),
            "roe": info.get("returnOnEquity"),
            "roa": info.get("returnOnAssets"),
            "trailing_pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "price_to_book": info.get("priceToBook"),
            "trailing_eps": info.get("trailingEps"),
            "forward_eps": info.get("forwardEps"),
            "dividend_rate": info.get("dividendRate"),
            "dividend_yield": info.get("dividendYield"),
            "beta": info.get("beta"),
            "ma50": info.get("fiftyDayAverage"),
            "ma200": info.get("twoHundredDayAverage"),
            "earnings_growth": info.get("earningsGrowth"),
            "revenue_growth": info.get("revenueGrowth"),
        },
        "integrity": {
            "total": integrity,
            "benford": benford,
            "fraud": fraud,
            "compliance": compliance,
        },
        "valuation": valuation,
        "investability": investability,
        "risk_normalized": risk_normalized,
        "macro": get_macro_factors(info.get("quoteType", "EQUITY")),
        "options_dates": options,
    }
