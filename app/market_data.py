"""
market_data.py
---------------
TOOL USE STAGE (Workflow step 5: Use Tools / Data)

Fetches real-time market performance data relevant to a startup's sector
using yfinance (Yahoo Finance). No API key required.

This gives the agent objective, real-time context on whether the broader
market/sector is currently strong, flat, or weak -- which materially
affects investment timing decisions.
"""

import yfinance as yf
from datetime import datetime, timedelta

# Maps common startup sectors to a representative market index/ETF ticker.
# This lets the agent pull a relevant real-time performance signal instead
# of a generic, meaningless index.
SECTOR_TICKER_MAP = {
    "technology": "XLK",
    "fintech": "XLF",
    "finance": "XLF",
    "healthcare": "XLV",
    "biotech": "XBI",
    "e-commerce": "XRT",
    "retail": "XRT",
    "energy": "XLE",
    "clean energy": "ICLN",
    "real estate": "XLRE",
    "consumer goods": "XLP",
    "manufacturing": "XLI",
    "industrial": "XLI",
    "media": "XLC",
    "communication": "XLC",
    "education": "^GSPC",   # no direct edtech ETF -> fall back to S&P 500
    "food": "XLP",
    "agriculture": "MOO",
    "logistics": "IYT",
    "transportation": "IYT",
    "default": "^GSPC",     # S&P 500 as a general market fallback
}


def get_sector_ticker(sector: str) -> str:
    """Resolve a free-text sector string to the closest known ticker."""
    sector_lower = sector.strip().lower()
    for key, ticker in SECTOR_TICKER_MAP.items():
        if key in sector_lower:
            return ticker
    return SECTOR_TICKER_MAP["default"]


def fetch_market_performance(sector: str) -> dict:
    """
    Fetches real-time / recent market performance for the sector most
    relevant to the startup being evaluated.

    Returns a dict with:
      - ticker used
      - current price
      - 1-month % change
      - 3-month % change
      - trend label (Bullish / Neutral / Bearish)
      - fetched_at timestamp
      - success flag (False if data could not be fetched, e.g. no network)
    """
    ticker_symbol = get_sector_ticker(sector)

    try:
        ticker = yf.Ticker(ticker_symbol)
        hist = ticker.history(period="3mo")

        if hist.empty:
            return _fallback_result(ticker_symbol, reason="No historical data returned")

        current_price = round(float(hist["Close"].iloc[-1]), 2)

        # 1-month change
        one_month_ago_idx = max(0, len(hist) - 21)  # ~21 trading days in a month
        price_1mo_ago = float(hist["Close"].iloc[one_month_ago_idx])
        change_1mo_pct = round(((current_price - price_1mo_ago) / price_1mo_ago) * 100, 2)

        # 3-month change (full window we pulled)
        price_3mo_ago = float(hist["Close"].iloc[0])
        change_3mo_pct = round(((current_price - price_3mo_ago) / price_3mo_ago) * 100, 2)

        # Simple trend classification -- feeds into the decision engine
        if change_1mo_pct > 3:
            trend = "Bullish"
        elif change_1mo_pct < -3:
            trend = "Bearish"
        else:
            trend = "Neutral"

        return {
            "success": True,
            "ticker_used": ticker_symbol,
            "current_price": current_price,
            "change_1mo_pct": change_1mo_pct,
            "change_3mo_pct": change_3mo_pct,
            "trend": trend,
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
        }

    except Exception as e:
        return _fallback_result(ticker_symbol, reason=str(e))


def _fallback_result(ticker_symbol: str, reason: str) -> dict:
    """
    Returned when live data cannot be fetched (e.g. no network access,
    rate limit, invalid ticker). The agent should treat this as
    'insufficient data' and factor that into its confidence -- NOT
    silently pretend everything is fine.
    """
    return {
        "success": False,
        "ticker_used": ticker_symbol,
        "current_price": None,
        "change_1mo_pct": None,
        "change_3mo_pct": None,
        "trend": "Unknown",
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "error_reason": reason,
    }


if __name__ == "__main__":
    # Quick manual test
    result = fetch_market_performance("technology")
    print(result)
