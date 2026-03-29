"""
analysis_service.py
Ports BenfordAnalyzer, FraudDetector, ComplianceAnalyzer,
FinancialIntegrityScorer, ValuationEngine, MacroAnalyzer from the
desktop framework (基础框架.py) to a FastAPI-compatible async service.
"""
import math
from collections import Counter
import yfinance as yf


#  Benford Law 
class BenfordAnalyzer:
    BENFORD = {str(d): math.log10(1 + 1 / d) for d in range(1, 10)}

    NUMERIC_KEYS = [
        "totalRevenue", "grossProfits", "netIncomeToCommon", "totalCash",
        "totalDebt", "freeCashflow", "operatingCashflow", "ebitda",
        "marketCap", "enterpriseValue", "totalAssets", "totalCurrentAssets",
        "totalCurrentLiabilities", "longTermDebt", "capitalExpenditures",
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
            return {"score": 50, "detail": "Financial fields insufficient for analysis", "chi2": None, "dist": {}}

        digits = cls._leading(values)
        if not digits:
            return {"score": 50, "detail": "No valid numeric data", "chi2": None, "dist": {}}

        obs = Counter(digits)
        n = len(digits)
        chi2 = 0.0
        dist = {}
        for d in range(1, 10):
            key = str(d)
            exp = cls.BENFORD[key] * n
            o = obs.get(key, 0)
            dist[key] = {"observed": round(o / n if n else 0, 4), "expected": round(cls.BENFORD[key], 4)}
            if exp > 0:
                chi2 += (o - exp) ** 2 / exp

        if chi2 < 5:
            score, verdict = 90, "Excellent  highly conformant to Benford distribution"
        elif chi2 < 10:
            score, verdict = 75, "Good  basic conformance to Benford distribution"
        elif chi2 < 15.51:
            score, verdict = 60, "Moderate  slight deviation, use with other metrics"
        elif chi2 < 25:
            score, verdict = 35, "Warning  significant deviation from Benford"
        else:
            score, verdict = 15, "Anomaly  strong deviation, possible manipulation"

        return {"score": score, "chi2": round(chi2, 3), "detail": verdict, "dist": dist, "n": n}


#  Fraud Detector 
class FraudDetector:
    @staticmethod
    def analyze(info: dict) -> dict:
        scores, flags = [], []

        ocf = info.get("operatingCashflow") or info.get("operatingCashFlow")
        ni = info.get("netIncomeToCommon")
        if ocf and ni and ni != 0:
            ratio = ocf / ni
            if ratio > 1.2:
                scores.append(90); flags.append({"icon": "ok", "msg": f"OCF/Net income {ratio:.2f} > 1.2  excellent cash quality"})
            elif ratio > 0.8:
                scores.append(70); flags.append({"icon": "ok", "msg": f"OCF/Net income {ratio:.2f}  normal"})
            elif ratio > 0.5:
                scores.append(45); flags.append({"icon": "warn", "msg": f"OCF/Net income {ratio:.2f}  below average"})
            else:
                scores.append(15); flags.append({"icon": "err", "msg": f"OCF/Net income {ratio:.2f} < 0.5  poor earnings quality"})

        rev = info.get("totalRevenue")
        recv = info.get("netReceivables")
        if rev and recv and recv > 0:
            days = recv / rev * 365
            if days < 45:
                scores.append(85); flags.append({"icon": "ok", "msg": f"Receivable days {days:.0f}  healthy"})
            elif days < 90:
                scores.append(65); flags.append({"icon": "warn", "msg": f"Receivable days {days:.0f}  slightly long"})
            else:
                scores.append(25); flags.append({"icon": "err", "msg": f"Receivable days {days:.0f}  abnormally long"})

        cogs = info.get("costOfRevenue")
        inv = info.get("inventory")
        if cogs and inv and inv > 0:
            days_inv = inv / cogs * 365
            if days_inv < 60:
                scores.append(85); flags.append({"icon": "ok", "msg": f"Inventory days {days_inv:.0f}  good"})
            elif days_inv < 120:
                scores.append(60); flags.append({"icon": "warn", "msg": f"Inventory days {days_inv:.0f}  elevated"})
            else:
                scores.append(20); flags.append({"icon": "err", "msg": f"Inventory days {days_inv:.0f}  very high"})

        gm = info.get("grossMargins")
        sector = info.get("sector", "")
        if gm:
            if "Technology" in sector:
                if gm > 0.4:
                    scores.append(80); flags.append({"icon": "ok", "msg": f"Tech gross margin {gm*100:.1f}%  reasonable"})
                else:
                    scores.append(40); flags.append({"icon": "warn", "msg": f"Tech gross margin {gm*100:.1f}%  low for sector"})
            else:
                if 0.15 < gm < 0.7:
                    scores.append(75); flags.append({"icon": "ok", "msg": f"Gross margin {gm*100:.1f}%  within normal range"})
                else:
                    scores.append(40); flags.append({"icon": "warn", "msg": f"Gross margin {gm*100:.1f}%  outside typical range"})

        ta = info.get("totalAssets")
        td = info.get("totalDebt")
        if ta and td and ta > 0:
            lev = td / ta
            if lev < 0.3:
                scores.append(90); flags.append({"icon": "ok", "msg": f"Debt ratio {lev*100:.1f}%  conservative"})
            elif lev < 0.6:
                scores.append(70); flags.append({"icon": "ok", "msg": f"Debt ratio {lev*100:.1f}%  normal"})
            elif lev < 0.8:
                scores.append(40); flags.append({"icon": "warn", "msg": f"Debt ratio {lev*100:.1f}%  elevated"})
            else:
                scores.append(15); flags.append({"icon": "err", "msg": f"Debt ratio {lev*100:.1f}%  high risk"})

        capx = info.get("capitalExpenditures")
        if capx and ocf:
            capx_ratio = abs(capx) / abs(ocf) if ocf != 0 else 0
            if capx_ratio > 0.9:
                scores.append(20); flags.append({"icon": "err", "msg": f"CapEx/OCF {capx_ratio*100:.0f}%  possible asset inflation"})
            elif capx_ratio > 0.6:
                scores.append(50); flags.append({"icon": "warn", "msg": f"CapEx/OCF {capx_ratio*100:.0f}%  watch closely"})
            else:
                scores.append(80); flags.append({"icon": "ok", "msg": "CapEx ratio reasonable"})

        final = round(sum(scores) / len(scores)) if scores else 50
        return {"score": final, "flags": flags}


#  Compliance Analyzer 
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
            scores.append(30); flags.append({"icon": "err", "msg": "Offshore registration detected  elevated compliance risk"})
        else:
            scores.append(80); flags.append({"icon": "ok", "msg": f"Domicile: {info.get('country', 'N/A')}  no offshore flag"})

        exch = info.get("exchange", "")
        if exch in ("HKEX", "SHA", "SHE"):
            scores.append(60); flags.append({"icon": "warn", "msg": f"Exchange {exch}  disclosure standards differ from SEC"})
        else:
            scores.append(85); flags.append({"icon": "ok", "msg": f"Exchange {exch}  mainstream regulatory framework"})

        auditor = info.get("auditRisk") or info.get("overallRisk")
        if auditor:
            risk = int(auditor)
            if risk <= 3:
                scores.append(85); flags.append({"icon": "ok", "msg": f"Overall risk score: {risk}/10  low"})
            elif risk <= 6:
                scores.append(60); flags.append({"icon": "warn", "msg": f"Overall risk score: {risk}/10  moderate"})
            else:
                scores.append(25); flags.append({"icon": "err", "msg": f"Overall risk score: {risk}/10  high"})

        board = info.get("boardRisk")
        if board:
            b = int(board)
            if b <= 3:
                scores.append(85); flags.append({"icon": "ok", "msg": f"Board risk: {b}/10"})
            elif b <= 6:
                scores.append(55); flags.append({"icon": "warn", "msg": f"Board risk: {b}/10"})
            else:
                scores.append(20); flags.append({"icon": "err", "msg": f"Board risk: {b}/10  attention required"})

        final = round(sum(scores) / len(scores)) if scores else 50
        return {"score": final, "flags": flags}


#  Integrity Scorer 
class IntegrityScorer:
    WEIGHTS = {"benford": 0.30, "fraud": 0.45, "compliance": 0.25}

    @classmethod
    def compute(cls, benford_score, fraud_score, compliance_score) -> dict:
        raw = (benford_score * cls.WEIGHTS["benford"]
               + fraud_score * cls.WEIGHTS["fraud"]
               + compliance_score * cls.WEIGHTS["compliance"])
        score = round(raw, 1)
        if score >= 80:   grade, color = "A", "#a6e3a1"
        elif score >= 65: grade, color = "B", "#a6e3a1"
        elif score >= 50: grade, color = "C", "#f9e2af"
        elif score >= 35: grade, color = "D", "#fab387"
        else:             grade, color = "F", "#f38ba8"
        return {"score": score, "grade": grade, "color": color}


#  Valuation Engine 
SECTOR_PE = {"Technology": 25, "Healthcare": 22, "Consumer Cyclical": 18,
             "Financial Services": 14, "Energy": 12, "Utilities": 17,
             "Real Estate": 20, "Industrials": 16, "Basic Materials": 13,
             "Communication Services": 20, "Consumer Defensive": 19}
SECTOR_PB = {"Technology": 5.0, "Healthcare": 4.0, "Financial Services": 1.4,
             "Energy": 1.5, "Utilities": 1.8, "Real Estate": 1.6,
             "Industrials": 2.5, "Basic Materials": 2.0, "Consumer Cyclical": 3.0,
             "Communication Services": 3.5, "Consumer Defensive": 4.0}
SECTOR_EV = {"Technology": 20, "Healthcare": 18, "Consumer Cyclical": 12,
             "Financial Services": 10, "Energy": 8, "Utilities": 10,
             "Real Estate": 15, "Industrials": 12, "Basic Materials": 9,
             "Communication Services": 15, "Consumer Defensive": 14}


def _fmt(v):
    if isinstance(v, (int, float)):
        av = abs(v)
        if av >= 1e12: return f"{v / 1e12:.3f}T"
        if av >= 1e9:  return f"{v / 1e9:.3f}B"
        if av >= 1e6:  return f"{v / 1e6:.3f}M"
        return f"{v:,.2f}"
    return str(v)


def dcf_valuation(info, growth_rate=0.10, terminal_rate=0.03, discount_rate=0.10, years=10):
    fcf = info.get("freeCashflow")
    if not fcf or fcf <= 0:
        return {"error": "Free cash flow unavailable or negative"}
    shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
    if not shares:
        return {"error": "Shares outstanding data missing"}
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
        return {"error": "EPS data missing"}
    sector = info.get("sector", "")
    ref_pe = SECTOR_PE.get(sector, 18)
    fair = eps * ref_pe
    return {
        "method": "P/E Ratio Valuation",
        "fair_value": round(fair, 2),
        "current_pe": round(info["trailingPE"], 2) if info.get("trailingPE") else "N/A",
        "sector_avg_pe": ref_pe,
        "eps": round(eps, 4),
        "sector": sector,
    }


def pb_valuation(info):
    bvps = info.get("bookValue")
    if not bvps:
        return {"error": "Book value data missing"}
    sector = info.get("sector", "")
    ref_pb = SECTOR_PB.get(sector, 2.5)
    fair = bvps * ref_pb
    return {
        "method": "P/B Ratio Valuation",
        "fair_value": round(fair, 2),
        "current_pb": round(info["priceToBook"], 2) if info.get("priceToBook") else "N/A",
        "sector_avg_pb": ref_pb,
        "bvps": round(bvps, 2),
        "sector": sector,
    }


def ev_ebitda_valuation(info):
    ebitda = info.get("ebitda")
    shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
    if not ebitda or not shares:
        return {"error": "EBITDA or shares data missing"}
    sector = info.get("sector", "")
    ref = SECTOR_EV.get(sector, 12)
    cash, debt = info.get("totalCash") or 0, info.get("totalDebt") or 0
    implied_ev = ebitda * ref
    fair = (implied_ev + cash - debt) / shares
    ev = info.get("enterpriseValue")
    current_mult = round(ev / ebitda, 2) if (ev and ebitda) else "N/A"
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
        return {"error": "No dividend data  DDM not applicable"}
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


#  Macro Factors 
MACRO_FACTORS = {
    "EQUITY": {
        "Geopolitics": [
            "Revenue geography determines geopolitical risk exposure",
            "Sanctions/export controls may affect supply chains and market access",
            "US-China competition affecting semiconductors, rare earths, energy",
            "War/conflict disrupts supply chains and raises insurance costs",
        ],
        "Supply Chain & Transport": [
            "Suez/Panama Canal blockages significantly affect ocean-freight-dependent firms",
            "Container rate spikes raise COGS and compress margins",
            "Port congestion affects inventory turnover and delivery cycles",
            "Air freight cost surges affect high-value goods sectors",
        ],
        "Currency & Rates": [
            "Fed rate hike cycles compress valuations (higher DCF discount rate)",
            "Strong USD depresses multinational overseas revenue translation",
            "FX volatility affects raw material procurement costs",
        ],
        "Sector Cycle": [
            "Note sector business cycle position for the target company",
            "PMI/ISM data is a leading indicator for industrials/materials",
            "Consumer Confidence Index affects discretionary spending sectors",
        ],
    },
    "CRYPTOCURRENCY": {
        "Regulation & Compliance": [
            "SEC classification of crypto (security vs commodity) affects compliance costs",
            "Country bans/license policies affect trading volumes and liquidity",
            "Stablecoin regulation tightening impacts DeFi ecosystem",
        ],
        "On-chain Data": [
            "Miner/validator holdings (mining outflow) signals selling pressure",
            "Exchange net inflow/outflow reflects market sentiment",
            "Active addresses and gas fees reflect real network usage",
        ],
        "Macro Correlation": [
            "BTC-Nasdaq correlation surges significantly during risk-off episodes",
            "Fed policy pivot is a key macro condition for crypto bull markets",
            "USD liquidity tightening pressures crypto markets",
        ],
        "Technology & Forks": [
            "Ethereum upgrades/forks affect ETH and the entire EVM ecosystem",
            "Bitcoin halving events (every ~4 years) historically precede bull runs",
            "Layer 2 scaling progress affects ETH network fees and usage",
        ],
    },
    "FUTURE": {
        "Geopolitics": [
            "OPEC+ production policy directly determines oil futures price levels",
            "Russia-Ukraine/Middle East conflicts affect wheat, gas, oil",
            "Sanctions create supply gaps in specific commodities",
        ],
        "Transport & Storage": [
            "Baltic Dry Index closely correlates with iron ore/coal futures",
            "EIA inventory reports directly affect energy futures",
            "Pipeline disruptions affect regional natural gas spreads",
        ],
        "Climate & Seasonality": [
            "El Nino/La Nina impacts agricultural output (soy, corn, sugar)",
            "Hurricane season affects Gulf of Mexico crude production",
            "Winter demand expectations affect heating oil/gas futures",
        ],
    },
    "FOREX": {
        "Rate Differentials": [
            "Interest rate differentials are the core driver of FX medium-term trends",
            "CB guidance (hawkish/dovish) triggers immediate FX moves",
            "QE/QT affects currency supply expectations",
        ],
        "Trade & Current Account": [
            "Trade surplus currencies receive long-term support",
            "Commodity exporters (AUD, CAD) correlate with commodity prices",
            "Expanding current account deficits create depreciation pressure",
        ],
        "Safe-haven Flows": [
            "Safe-haven currencies (USD/JPY/CHF) strengthen during risk events",
            "EM currencies face pressure when global risk sentiment deteriorates",
            "Sanctions can drain specific currency liquidity",
        ],
    },
}


def get_macro_factors(quote_type: str) -> dict:
    mapping = {"EQUITY": "EQUITY", "FUTURE": "FUTURE", "OPTION": "EQUITY",
               "CRYPTOCURRENCY": "CRYPTOCURRENCY", "FOREX": "FOREX",
               "INDEX": "EQUITY", "ETF": "EQUITY", "MUTUALFUND": "EQUITY", "BOND": "EQUITY"}
    key = mapping.get(quote_type.upper(), "EQUITY")
    return MACRO_FACTORS.get(key, MACRO_FACTORS["EQUITY"])


#  Main Analysis Function 
async def analyze_symbol(
    symbol: str,
    dcf_growth: float = 0.10,
    dcf_terminal: float = 0.03,
    dcf_discount: float = 0.10,
    dcf_years: int = 10,
) -> dict:
    import asyncio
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

    benford    = BenfordAnalyzer.analyze(info)
    fraud      = FraudDetector.analyze(info)
    compliance = ComplianceAnalyzer.analyze(info)
    integrity  = IntegrityScorer.compute(benford["score"], fraud["score"], compliance["score"])

    valuation = {}
    if integrity["score"] >= 35:
        valuation = {
            "dcf":      dcf_valuation(info, dcf_growth, dcf_terminal, dcf_discount, dcf_years),
            "pe":       pe_valuation(info),
            "pb":       pb_valuation(info),
            "ev_ebitda": ev_ebitda_valuation(info),
            "ddm":      ddm_valuation(info),
        }

    price       = info.get("currentPrice") or info.get("regularMarketPrice")
    prev        = info.get("previousClose")
    change      = round(price - prev, 4) if price and prev else None
    change_pct  = round(change / prev * 100, 2) if change and prev else None

    return {
        "symbol":     symbol,
        "name":       info.get("longName", symbol),
        "quote_type": info.get("quoteType", "EQUITY"),
        "price": {
            "current":    price,
            "change":     change,
            "change_pct": change_pct,
            "open":       info.get("open"),
            "prev_close": prev,
            "day_high":   info.get("dayHigh"),
            "day_low":    info.get("dayLow"),
            "week52_high":info.get("fiftyTwoWeekHigh"),
            "week52_low": info.get("fiftyTwoWeekLow"),
            "volume":     info.get("volume"),
            "currency":   info.get("currency", ""),
        },
        "company": {
            "industry": info.get("industry"),
            "sector":   info.get("sector"),
            "country":  info.get("country"),
            "exchange": info.get("exchange"),
            "website":  info.get("website"),
            "employees":info.get("fullTimeEmployees"),
            "summary":  info.get("longBusinessSummary", ""),
        },
        "financials": {
            "market_cap":         info.get("marketCap"),
            "total_revenue":      info.get("totalRevenue"),
            "gross_profits":      info.get("grossProfits"),
            "net_income":         info.get("netIncomeToCommon"),
            "free_cashflow":      info.get("freeCashflow"),
            "operating_cashflow": info.get("operatingCashflow"),
            "ebitda":             info.get("ebitda"),
            "total_cash":         info.get("totalCash"),
            "total_debt":         info.get("totalDebt"),
            "gross_margins":      info.get("grossMargins"),
            "operating_margins":  info.get("operatingMargins"),
            "profit_margins":     info.get("profitMargins"),
            "roe":                info.get("returnOnEquity"),
            "roa":                info.get("returnOnAssets"),
            "trailing_pe":        info.get("trailingPE"),
            "forward_pe":         info.get("forwardPE"),
            "price_to_book":      info.get("priceToBook"),
            "beta":               info.get("beta"),
            "ma50":               info.get("fiftyDayAverage"),
            "ma200":              info.get("twoHundredDayAverage"),
        },
        "integrity": {
            "total":       integrity,
            "benford":     benford,
            "fraud":       fraud,
            "compliance":  compliance,
        },
        "valuation": valuation,
        "macro":     get_macro_factors(info.get("quoteType", "EQUITY")),
        "options":   options,
    }