from __future__ import annotations

import json
import subprocess
import time
from functools import lru_cache
from typing import Any
from urllib.parse import quote

import pandas as pd
import requests

YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0"}
SEC_HEADERS = {
    "User-Agent": "investabilitylab@example.com",
    "Accept": "application/json",
}
SEC_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "40-F/A"}


SEC_FACT_CONFIG: dict[str, dict[str, Any]] = {
    "Total Revenue": {
        "concepts": [
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "SalesRevenueNet",
            "Revenues",
        ],
        "units": {"USD"},
        "kind": "duration",
    },
    "Net Income": {
        "concepts": ["NetIncomeLoss"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Operating Income": {
        "concepts": ["OperatingIncomeLoss"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Cost Of Revenue": {
        "concepts": [
            "CostOfRevenue",
            "CostOfGoodsSold",
            "CostOfSales",
            "CostOfGoodsAndServicesSold",
            "CostOfGoodsSoldExcludingDepreciationDepletionAndAmortization",
        ],
        "units": {"USD"},
        "kind": "duration",
    },
    "Selling General And Administration": {
        "concepts": ["SellingGeneralAndAdministrativeExpense"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Current Assets": {
        "concepts": ["AssetsCurrent"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Current Liabilities": {
        "concepts": ["LiabilitiesCurrent"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Inventory": {
        "concepts": ["InventoryNet", "InventoryFinishedGoods"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Accounts Receivable": {
        "concepts": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Cash And Cash Equivalents": {
        "concepts": [
            "CashAndCashEquivalentsAtCarryingValue",
            "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        ],
        "units": {"USD"},
        "kind": "instant",
    },
    "Total Assets": {
        "concepts": ["Assets"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Total Liabilities Net Minority Interest": {
        "concepts": ["Liabilities"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Long Term Debt": {
        "concepts": ["LongTermDebtNoncurrent", "LongTermDebt"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Long Term Debt Current": {
        "concepts": [
            "LongTermDebtCurrent",
            "LongTermDebtAndCapitalLeaseObligationsCurrent",
            "DebtCurrent",
        ],
        "units": {"USD"},
        "kind": "instant",
    },
    "Stockholders Equity": {
        "concepts": [
            "StockholdersEquity",
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        ],
        "units": {"USD"},
        "kind": "instant",
    },
    "Net PPE": {
        "concepts": ["PropertyPlantAndEquipmentNet"],
        "units": {"USD"},
        "kind": "instant",
    },
    "Depreciation": {
        "concepts": [
            "DepreciationDepletionAndAmortization",
            "Depreciation",
        ],
        "units": {"USD"},
        "kind": "duration",
    },
    "Operating Cash Flow": {
        "concepts": ["NetCashProvidedByUsedInOperatingActivities"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Capital Expenditure": {
        "concepts": ["PaymentsToAcquirePropertyPlantAndEquipment"],
        "units": {"USD"},
        "kind": "duration",
        "multiplier": -1.0,
    },
    "Investing Cash Flow": {
        "concepts": ["NetCashProvidedByUsedInInvestingActivities"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Financing Cash Flow": {
        "concepts": ["NetCashProvidedByUsedInFinancingActivities"],
        "units": {"USD"},
        "kind": "duration",
    },
    "Retained Earnings": {
        "concepts": ["RetainedEarningsAccumulatedDeficit"],
        "units": {"USD"},
        "kind": "instant",
    },
}


def _request_json(url: str, *, headers: dict[str, str], params: dict[str, Any] | None = None, attempts: int = 3) -> Any:
    last_error: Exception | None = None
    for index in range(attempts):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # pragma: no cover - network variability
            last_error = exc
            time.sleep(1.2 * (index + 1))
    try:
        request = requests.Request("GET", url, params=params).prepare()
        command = ["curl.exe", "-L", "--silent", "--show-error", request.url]
        for key, value in headers.items():
            command.extend(["-H", f"{key}: {value}"])
        completed = subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)
        return json.loads(completed.stdout)
    except Exception as exc:  # pragma: no cover - network variability
        raise RuntimeError(f"Request failed for {url}: {last_error or exc}") from (last_error or exc)


@lru_cache(maxsize=1)
def _sec_ticker_map() -> dict[str, dict[str, Any]]:
    payload = _request_json("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS)
    mapping: dict[str, dict[str, Any]] = {}
    for item in payload.values():
        ticker = str(item.get("ticker") or "").upper().strip()
        if not ticker:
            continue
        mapping[ticker] = {
            "cik": f"{int(item['cik_str']):010d}",
            "title": item.get("title"),
        }
    return mapping


@lru_cache(maxsize=128)
def _sec_companyfacts(cik: str) -> dict[str, Any]:
    return _request_json(
        f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
        headers=SEC_HEADERS,
    )


def _parse_history(result: dict[str, Any]) -> pd.DataFrame:
    timestamps = result.get("timestamp") or []
    quote_rows = (result.get("indicators") or {}).get("quote") or []
    if not timestamps or not quote_rows:
        return pd.DataFrame()

    quote_data = quote_rows[0]
    frame = pd.DataFrame(
        {
            "Open": quote_data.get("open") or [],
            "High": quote_data.get("high") or [],
            "Low": quote_data.get("low") or [],
            "Close": quote_data.get("close") or [],
            "Volume": quote_data.get("volume") or [],
        },
        index=pd.to_datetime(timestamps, unit="s", utc=True),
    )
    adj_rows = (result.get("indicators") or {}).get("adjclose") or []
    if adj_rows:
        frame["Adj Close"] = adj_rows[0].get("adjclose") or []
    return frame.dropna(how="all")


def _load_yahoo_chart(symbol: str) -> tuple[dict[str, Any], pd.DataFrame]:
    payload = _request_json(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}",
        headers=YAHOO_HEADERS,
        params={"range": "18mo", "interval": "1d", "includePrePost": "false"},
    )
    result = ((payload.get("chart") or {}).get("result") or [None])[0]
    if not result:
        raise ValueError(f"No chart data found for '{symbol}'")
    meta = result.get("meta") or {}
    history = _parse_history(result)
    if history.empty:
        raise ValueError(f"No price history found for '{symbol}'")
    return meta, history


def _duration_days(entry: dict[str, Any]) -> int | None:
    start = entry.get("start")
    end = entry.get("end")
    if not start or not end:
        return None
    try:
        return max((pd.Timestamp(end, tz="UTC") - pd.Timestamp(start, tz="UTC")).days, 0)
    except Exception:
        return None


def _matches_period(entry: dict[str, Any], kind: str, annual: bool) -> bool:
    form = str(entry.get("form") or "").upper()
    fp = str(entry.get("fp") or "").upper()
    days = _duration_days(entry)
    if form and form not in SEC_FORMS:
        return False

    if kind == "duration":
        if annual:
            return fp == "FY" or (days is not None and days >= 250)
        return (fp in {"Q1", "Q2", "Q3", "Q4"}) or (days is not None and 70 <= days <= 120)

    if annual:
        return fp == "FY" or form.startswith("10-K") or form.endswith("20-F") or form.endswith("40-F")
    return fp in {"Q1", "Q2", "Q3", "Q4"} or form.startswith("10-Q")


def _select_entries(
    facts: dict[str, Any],
    concepts: list[str],
    *,
    units: set[str],
    kind: str,
    annual: bool,
    multiplier: float = 1.0,
) -> dict[pd.Timestamp, float]:
    chosen: dict[pd.Timestamp, tuple[pd.Timestamp, float]] = {}
    for concept in concepts:
        concept_block = facts.get(concept)
        if not concept_block:
            continue
        for unit, entries in (concept_block.get("units") or {}).items():
            if units and unit not in units:
                continue
            for entry in entries:
                if not _matches_period(entry, kind, annual):
                    continue
                end = entry.get("end")
                filed = entry.get("filed")
                value = entry.get("val")
                if end is None or value is None:
                    continue
                try:
                    end_ts = pd.Timestamp(end, tz="UTC")
                    filed_ts = pd.Timestamp(filed, tz="UTC") if filed else end_ts
                    numeric = float(value) * multiplier
                except Exception:
                    continue
                current = chosen.get(end_ts)
                if current is None or filed_ts >= current[0]:
                    chosen[end_ts] = (filed_ts, numeric)
        if chosen:
            break
    return {key: value for key, (_, value) in sorted(chosen.items(), key=lambda item: item[0])}


def _combine_sum(*series_list: dict[pd.Timestamp, float]) -> dict[pd.Timestamp, float]:
    keys = set()
    for series in series_list:
        keys.update(series.keys())
    combined: dict[pd.Timestamp, float] = {}
    for key in sorted(keys):
        values = [series.get(key) for series in series_list if series.get(key) is not None]
        if values:
            combined[key] = sum(values)
    return combined


def _combine_ebitda(
    operating_income: dict[pd.Timestamp, float],
    depreciation: dict[pd.Timestamp, float],
) -> dict[pd.Timestamp, float]:
    keys = sorted(set(operating_income) | set(depreciation))
    combined: dict[pd.Timestamp, float] = {}
    for key in keys:
        op = operating_income.get(key)
        dep = depreciation.get(key)
        if op is None and dep is None:
            continue
        combined[key] = (op or 0.0) + (dep or 0.0)
    return combined


def _to_frame(rows: dict[str, dict[pd.Timestamp, float]]) -> pd.DataFrame:
    payload = {
        label: {stamp: value for stamp, value in series.items()}
        for label, series in rows.items()
        if series
    }
    if not payload:
        return pd.DataFrame()
    frame = pd.DataFrame.from_dict(payload, orient="index")
    frame = frame.reindex(sorted(frame.columns), axis=1)
    return frame


def _statement_frames_from_sec(companyfacts: dict[str, Any]) -> tuple[dict[str, pd.DataFrame], dict[str, float | None]]:
    us_gaap = (companyfacts.get("facts") or {}).get("us-gaap") or {}
    dei = (companyfacts.get("facts") or {}).get("dei") or {}

    annual_rows: dict[str, dict[pd.Timestamp, float]] = {}
    quarterly_rows: dict[str, dict[pd.Timestamp, float]] = {}

    for label, config in SEC_FACT_CONFIG.items():
        annual_rows[label] = _select_entries(
            us_gaap,
            config["concepts"],
            units=config["units"],
            kind=config["kind"],
            annual=True,
            multiplier=config.get("multiplier", 1.0),
        )
        quarterly_rows[label] = _select_entries(
            us_gaap,
            config["concepts"],
            units=config["units"],
            kind=config["kind"],
            annual=False,
            multiplier=config.get("multiplier", 1.0),
        )

    annual_rows["Total Debt"] = _combine_sum(annual_rows["Long Term Debt"], annual_rows["Long Term Debt Current"])
    quarterly_rows["Total Debt"] = _combine_sum(quarterly_rows["Long Term Debt"], quarterly_rows["Long Term Debt Current"])
    annual_rows["EBITDA"] = _combine_ebitda(annual_rows["Operating Income"], annual_rows["Depreciation"])
    quarterly_rows["EBITDA"] = _combine_ebitda(quarterly_rows["Operating Income"], quarterly_rows["Depreciation"])

    annual_financials = _to_frame(
        {
            "Total Revenue": annual_rows["Total Revenue"],
            "Net Income": annual_rows["Net Income"],
            "Operating Income": annual_rows["Operating Income"],
            "EBITDA": annual_rows["EBITDA"],
            "Cost Of Revenue": annual_rows["Cost Of Revenue"],
            "Selling General And Administration": annual_rows["Selling General And Administration"],
        }
    )
    annual_balance = _to_frame(
        {
            "Current Assets": annual_rows["Current Assets"],
            "Current Liabilities": annual_rows["Current Liabilities"],
            "Inventory": annual_rows["Inventory"],
            "Accounts Receivable": annual_rows["Accounts Receivable"],
            "Cash And Cash Equivalents": annual_rows["Cash And Cash Equivalents"],
            "Total Assets": annual_rows["Total Assets"],
            "Total Debt": annual_rows["Total Debt"],
            "Total Liabilities Net Minority Interest": annual_rows["Total Liabilities Net Minority Interest"],
            "Long Term Debt": annual_rows["Long Term Debt"],
            "Stockholders Equity": annual_rows["Stockholders Equity"],
            "Net PPE": annual_rows["Net PPE"],
            "Retained Earnings": annual_rows["Retained Earnings"],
        }
    )
    annual_cashflow = _to_frame(
        {
            "Operating Cash Flow": annual_rows["Operating Cash Flow"],
            "Capital Expenditure": annual_rows["Capital Expenditure"],
            "Investing Cash Flow": annual_rows["Investing Cash Flow"],
            "Financing Cash Flow": annual_rows["Financing Cash Flow"],
            "Depreciation": annual_rows["Depreciation"],
        }
    )
    quarterly_financials = _to_frame(
        {
            "Total Revenue": quarterly_rows["Total Revenue"],
            "Net Income": quarterly_rows["Net Income"],
            "Operating Income": quarterly_rows["Operating Income"],
            "EBITDA": quarterly_rows["EBITDA"],
            "Cost Of Revenue": quarterly_rows["Cost Of Revenue"],
            "Selling General And Administration": quarterly_rows["Selling General And Administration"],
        }
    )
    quarterly_balance = _to_frame(
        {
            "Current Assets": quarterly_rows["Current Assets"],
            "Current Liabilities": quarterly_rows["Current Liabilities"],
            "Inventory": quarterly_rows["Inventory"],
            "Accounts Receivable": quarterly_rows["Accounts Receivable"],
            "Cash And Cash Equivalents": quarterly_rows["Cash And Cash Equivalents"],
            "Total Assets": quarterly_rows["Total Assets"],
            "Total Debt": quarterly_rows["Total Debt"],
            "Total Liabilities Net Minority Interest": quarterly_rows["Total Liabilities Net Minority Interest"],
            "Long Term Debt": quarterly_rows["Long Term Debt"],
            "Stockholders Equity": quarterly_rows["Stockholders Equity"],
            "Net PPE": quarterly_rows["Net PPE"],
            "Retained Earnings": quarterly_rows["Retained Earnings"],
        }
    )
    quarterly_cashflow = _to_frame(
        {
            "Operating Cash Flow": quarterly_rows["Operating Cash Flow"],
            "Capital Expenditure": quarterly_rows["Capital Expenditure"],
            "Investing Cash Flow": quarterly_rows["Investing Cash Flow"],
            "Financing Cash Flow": quarterly_rows["Financing Cash Flow"],
            "Depreciation": quarterly_rows["Depreciation"],
        }
    )

    shares_series = _select_entries(
        dei,
        ["EntityCommonStockSharesOutstanding"],
        units={"shares"},
        kind="instant",
        annual=False,
    )
    if not shares_series:
        shares_series = _select_entries(
            us_gaap,
            ["CommonStockSharesOutstanding", "WeightedAverageNumberOfDilutedSharesOutstanding"],
            units={"shares"},
            kind="duration",
            annual=True,
        )

    latest = {
        "revenue": next(reversed(annual_rows["Total Revenue"].values()), None) if annual_rows["Total Revenue"] else None,
        "net_income": next(reversed(annual_rows["Net Income"].values()), None) if annual_rows["Net Income"] else None,
        "operating_cashflow": next(reversed(annual_rows["Operating Cash Flow"].values()), None) if annual_rows["Operating Cash Flow"] else None,
        "capital_expenditure": next(reversed(annual_rows["Capital Expenditure"].values()), None) if annual_rows["Capital Expenditure"] else None,
        "total_assets": next(reversed(annual_rows["Total Assets"].values()), None) if annual_rows["Total Assets"] else None,
        "total_debt": next(reversed(annual_rows["Total Debt"].values()), None) if annual_rows["Total Debt"] else None,
        "total_cash": next(reversed(annual_rows["Cash And Cash Equivalents"].values()), None) if annual_rows["Cash And Cash Equivalents"] else None,
        "ebitda": next(reversed(annual_rows["EBITDA"].values()), None) if annual_rows["EBITDA"] else None,
        "equity": next(reversed(annual_rows["Stockholders Equity"].values()), None) if annual_rows["Stockholders Equity"] else None,
        "gross_profit": None,
        "cost_of_revenue": next(reversed(annual_rows["Cost Of Revenue"].values()), None) if annual_rows["Cost Of Revenue"] else None,
        "inventory": next(reversed(annual_rows["Inventory"].values()), None) if annual_rows["Inventory"] else None,
        "receivables": next(reversed(annual_rows["Accounts Receivable"].values()), None) if annual_rows["Accounts Receivable"] else None,
        "shares": next(reversed(shares_series.values()), None) if shares_series else None,
        "revenue_prev": None,
    }
    revenue_values = list(annual_rows["Total Revenue"].values())
    if len(revenue_values) >= 2:
        latest["revenue_prev"] = revenue_values[-2]
    if latest["revenue"] is not None and latest["cost_of_revenue"] is not None:
        latest["gross_profit"] = latest["revenue"] - latest["cost_of_revenue"]

    return {
        "financials": annual_financials,
        "balance_sheet": annual_balance,
        "cashflow": annual_cashflow,
        "quarterly_financials": quarterly_financials,
        "quarterly_balance_sheet": quarterly_balance,
        "quarterly_cashflow": quarterly_cashflow,
    }, latest


def fetch_live_symbol_payload(symbol: str) -> dict[str, Any]:
    meta, history = _load_yahoo_chart(symbol)
    info: dict[str, Any] = {
        "quoteType": meta.get("instrumentType") or "EQUITY",
        "currency": meta.get("currency"),
        "exchange": meta.get("exchangeName"),
        "longName": meta.get("longName") or meta.get("symbol") or symbol,
        "shortName": meta.get("shortName") or meta.get("symbol") or symbol,
        "currentPrice": meta.get("regularMarketPrice"),
        "regularMarketPrice": meta.get("regularMarketPrice"),
        "previousClose": meta.get("chartPreviousClose"),
        "open": meta.get("regularMarketPrice"),
        "dayHigh": meta.get("regularMarketDayHigh"),
        "dayLow": meta.get("regularMarketDayLow"),
        "fiftyTwoWeekHigh": meta.get("fiftyTwoWeekHigh"),
        "fiftyTwoWeekLow": meta.get("fiftyTwoWeekLow"),
        "volume": meta.get("regularMarketVolume"),
    }

    statement_frames = {
        "financials": pd.DataFrame(),
        "balance_sheet": pd.DataFrame(),
        "cashflow": pd.DataFrame(),
        "quarterly_financials": pd.DataFrame(),
        "quarterly_balance_sheet": pd.DataFrame(),
        "quarterly_cashflow": pd.DataFrame(),
    }
    options: list[str] = []
    option_chain = None

    ticker_meta = _sec_ticker_map().get(symbol.upper())
    if ticker_meta and str(info["quoteType"]).upper() == "EQUITY":
        companyfacts = _sec_companyfacts(ticker_meta["cik"])
        statement_frames, latest = _statement_frames_from_sec(companyfacts)
        shares = latest["shares"]
        revenue = latest["revenue"]
        revenue_prev = latest["revenue_prev"]
        net_income = latest["net_income"]
        equity = latest["equity"]
        current_price = info.get("currentPrice")
        capital_expenditure = latest["capital_expenditure"]
        operating_cashflow = latest["operating_cashflow"]
        free_cashflow = (
            (operating_cashflow - abs(capital_expenditure))
            if operating_cashflow is not None and capital_expenditure is not None
            else None
        )

        info.update(
            {
                "longName": companyfacts.get("entityName") or ticker_meta["title"] or info["longName"],
                "country": "United States",
                "sharesOutstanding": shares,
                "totalRevenue": revenue,
                "netIncomeToCommon": net_income,
                "operatingCashflow": operating_cashflow,
                "capitalExpenditures": capital_expenditure,
                "freeCashflow": free_cashflow,
                "totalAssets": latest["total_assets"],
                "totalDebt": latest["total_debt"],
                "totalCash": latest["total_cash"],
                "ebitda": latest["ebitda"],
                "grossProfits": latest["gross_profit"],
                "costOfRevenue": latest["cost_of_revenue"],
                "inventory": latest["inventory"],
                "netReceivables": latest["receivables"],
                "marketCap": (current_price * shares) if current_price is not None and shares is not None else None,
                "trailingEps": (net_income / shares) if net_income is not None and shares not in (None, 0) else None,
                "bookValue": (equity / shares) if equity is not None and shares not in (None, 0) else None,
                "returnOnEquity": (net_income / equity) if net_income is not None and equity not in (None, 0) else None,
                "revenueGrowth": ((revenue / revenue_prev) - 1) if revenue not in (None, 0) and revenue_prev not in (None, 0) else None,
            }
        )

    return {
        "ticker": None,
        "info": info,
        "history": history,
        "financials": statement_frames["financials"],
        "balance_sheet": statement_frames["balance_sheet"],
        "cashflow": statement_frames["cashflow"],
        "quarterly_financials": statement_frames["quarterly_financials"],
        "quarterly_balance_sheet": statement_frames["quarterly_balance_sheet"],
        "quarterly_cashflow": statement_frames["quarterly_cashflow"],
        "options": options,
        "option_chain": option_chain,
    }
