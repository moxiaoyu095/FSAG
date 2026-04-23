import logging
import httpx
import pandas as pd
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import yfinance as yf
from cachetools import TTLCache

logger = logging.getLogger(__name__)

class BaseFinancialProvider(ABC):
    @abstractmethod
    def fetch_info(self, symbol: str) -> Dict[str, Any]:
        pass
        
    @abstractmethod
    def fetch_financials(self, symbol: str) -> Dict[str, Any]:
        pass

class YFinanceProvider(BaseFinancialProvider):
    def fetch_info(self, symbol: str) -> Dict[str, Any]:
        try:
            return getattr(yf.Ticker(symbol), "info", {}) or {}
        except Exception as e:
            logger.warning(f"YFinance info failed for {symbol}: {e}")
            return {}

    def fetch_financials(self, symbol: str) -> Dict[str, Any]:
        try:
            t = yf.Ticker(symbol)
            return {
                "income": getattr(t, "income_stmt", None),
                "balance": getattr(t, "balance_sheet", None),
                "cashflow": getattr(t, "cashflow", None)
            }
        except Exception as e:
            logger.warning(f"YFinance financials failed for {symbol}: {e}")
            return {}

class AlphaVantageProvider(BaseFinancialProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"
        
    def _request(self, function: str, symbol: str) -> dict:
        if not self.api_key:
            return {}
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    self.base_url,
                    params={
                        "function": function,
                        "symbol": symbol,
                        "apikey": self.api_key
                    }
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            logger.warning(f"AlphaVantage {function} failed for {symbol}: {e}")
            return {}

    def fetch_info(self, symbol: str) -> Dict[str, Any]:
        data = self._request("OVERVIEW", symbol)
        if not data or "Symbol" not in data:
            return {}
        
        # Simple mapping to YF keys
        def _safe_float(val: Any) -> Optional[float]:
            try:
                if val in (None, "None", "-", ""):
                    return None
                return float(val)
            except ValueError:
                return None

        # Build fallback mapped info block
        info = {
            "longName": data.get("Name"),
            "sector": data.get("Sector"),
            "industry": data.get("Industry"),
            "marketCap": _safe_float(data.get("MarketCapitalization")),
            "ebitda": _safe_float(data.get("EBITDA")),
            "peRatio": _safe_float(data.get("PERatio")),
            "forwardPE": _safe_float(data.get("ForwardPE")),
            "pegRatio": _safe_float(data.get("PEGRatio")),
            "bookValue": _safe_float(data.get("BookValue")),
            "dividendYield": _safe_float(data.get("DividendYield")),
            "dividendRate": _safe_float(data.get("DividendPerShare")),
            "eps": _safe_float(data.get("EPS")),
            "returnOnEquity": _safe_float(data.get("ReturnOnEquityTTM")),
            "revenueGrowth": _safe_float(data.get("QuarterlyRevenueGrowthYOY")),
            "earningsGrowth": _safe_float(data.get("QuarterlyEarningsGrowthYOY")),
            "beta": _safe_float(data.get("Beta")),
            "fiftyTwoWeekHigh": _safe_float(data.get("52WeekHigh")),
            "fiftyTwoWeekLow": _safe_float(data.get("52WeekLow")),
            # Fallback current price uses 50Day MA if live data is not available
            "regularMarketPrice": _safe_float(data.get("50DayMovingAverage")), 
            "currentPrice": _safe_float(data.get("50DayMovingAverage")),
            "sharesOutstanding": _safe_float(data.get("SharesOutstanding")),
            "currency": data.get("Currency"),
            "exchange": data.get("Exchange"),
            "quoteType": "EQUITY", # Force assume Equity for fundamental AV fallback
        }
        # Drop None values
        return {k: v for k, v in info.items() if v is not None}
        
    def fetch_financials(self, symbol: str) -> Dict[str, Any]:
        """Convert AV Fundamental data to mock YF-compatible DataFrames."""
        if not self.api_key:
            return {}
            
        def _parse_report(reports_list: list, rename_map: dict) -> pd.DataFrame:
            if not reports_list:
                return pd.DataFrame()
            parsed_data = {}
            for report in reports_list[:4]: # Last 4 years
                if "fiscalDateEnding" not in report:
                    continue
                date_key = pd.to_datetime(report["fiscalDateEnding"]).tz_localize("UTC")
                col_data = {}
                for source_key, target_key in rename_map.items():
                    val = report.get(source_key, "None")
                    try:
                        col_data[target_key] = float(val) if val != "None" else float("nan")
                    except ValueError:
                        col_data[target_key] = float("nan")
                parsed_data[date_key] = col_data
            if not parsed_data:
                return pd.DataFrame()
            return pd.DataFrame(parsed_data)

        # 1. Income Statement
        inc_data = self._request("INCOME_STATEMENT", symbol).get("annualReports", [])
        inc_frame = _parse_report(inc_data, {
            "totalRevenue": "Total Revenue",
            "costOfRevenue": "Cost Of Revenue",
            "grossProfit": "Gross Profit",
            "ebit": "EBIT",
            "netIncome": "Net Income",
        })

        # 2. Balance Sheet
        bal_data = self._request("BALANCE_SHEET", symbol).get("annualReports", [])
        bal_frame = _parse_report(bal_data, {
            "totalAssets": "Total Assets",
            "totalLiabilities": "Total Liabilities",
            "totalShareholderEquity": "Stockholders Equity", # Required for PB and Quality 
            "cashAndCashEquivalentsAtCarryingValue": "Cash And Cash Equivalents",
            "inventory": "Inventory",
            "currentNetReceivables": "Accounts Receivable",
        })

        # 3. Cash Flow
        cf_data = self._request("CASH_FLOW", symbol).get("annualReports", [])
        cf_frame = _parse_report(cf_data, {
            "operatingCashflow": "Operating Cash Flow",
            "capitalExpenditures": "Capital Expenditure",
            "freeCashflow": "Free Cash Flow",
        })

        if inc_frame.empty and bal_frame.empty and cf_frame.empty:
            return {}

        return {
            "income": inc_frame,
            "balance": bal_frame,
            "cashflow": cf_frame
        }

class DataProviderRouter:
    """Manages fallback providers and applies an L1 Memory cache pool to prevent 429 errors."""
    def __init__(self, providers: list[BaseFinancialProvider]):
        self.providers = providers
        # 12-hour TTL cache (43200 seconds), maximum 500 items in memory to block repeating requests instantly
        self._info_cache = TTLCache(maxsize=500, ttl=43200)
        self._financials_cache = TTLCache(maxsize=500, ttl=43200)

    def get_info(self, symbol: str) -> Dict[str, Any]:
        if symbol in self._info_cache:
            return self._info_cache[symbol]

        for p in self.providers:
            result = p.fetch_info(symbol)
            if result:
                self._info_cache[symbol] = result
                return result
        return {}

    def get_financials(self, symbol: str) -> Dict[str, Any]:
        if symbol in self._financials_cache:
            return self._financials_cache[symbol]

        for p in self.providers:
            result = p.fetch_financials(symbol)
            if result:
                self._financials_cache[symbol] = result
                return result
        return {}
