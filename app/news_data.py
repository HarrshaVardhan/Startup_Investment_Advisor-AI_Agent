"""
news_data.py
-------------
TOOL USE STAGE (Workflow step 5: Use Tools / Data)

Fetches real-time industry news relevant to a startup's sector using
NewsAPI.org. Requires a free API key (see .env.example).

This gives the agent qualitative, real-time context (what's actually
being reported about this industry right now) to complement the
quantitative market data from market_data.py.
"""

import requests
from datetime import datetime, timedelta
from config import NEWSAPI_KEY

NEWSAPI_URL = "https://newsapi.org/v2/everything"

# Simple keyword-based sentiment scoring. This is intentionally
# transparent/explainable (word-count based) rather than an opaque
# black box, so judges can see exactly how the sentiment score is
# derived. The AI reasoning stage (ai_reasoning.py) provides the
# deeper semantic analysis on top of this.
POSITIVE_WORDS = [
    "growth", "surge", "boom", "record", "raises", "funding", "profit",
    "expansion", "breakthrough", "success", "strong", "soars", "gains",
    "innovative", "partnership", "acquisition", "milestone",
]
NEGATIVE_WORDS = [
    "decline", "layoffs", "bankruptcy", "crash", "lawsuit", "loss",
    "shutdown", "recession", "collapse", "fraud", "scandal", "cuts",
    "warning", "risk", "struggling", "plunge", "investigation",
]


def fetch_industry_news(sector: str, max_articles: int = 10) -> dict:
    """
    Fetches recent real-world news articles about the given sector and
    computes a simple sentiment signal from headlines/descriptions.

    Returns a dict with:
      - articles: list of {title, source, published_at, url}
      - sentiment_score: -1.0 to 1.0 (negative to positive)
      - sentiment_label: Positive / Neutral / Negative
      - success flag
    """
    if not NEWSAPI_KEY:
        return _fallback_result(reason="NEWSAPI_KEY not configured in .env")

    from_date = (datetime.now() - timedelta(days=14)).strftime("%Y-%m-%d")

    params = {
        "q": sector,
        "from": from_date,
        "sortBy": "relevancy",
        "language": "en",
        "pageSize": max_articles,
        "apiKey": NEWSAPI_KEY,
    }

    try:
        response = requests.get(NEWSAPI_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("status") != "ok":
            return _fallback_result(reason=data.get("message", "Unknown API error"))

        raw_articles = data.get("articles", [])

        if not raw_articles:
            return _fallback_result(reason=f"No recent articles found for sector '{sector}'")

        articles = []
        pos_count, neg_count, total_words_scored = 0, 0, 0

        for a in raw_articles:
            title = a.get("title") or ""
            description = a.get("description") or ""
            text = f"{title} {description}".lower()

            for word in POSITIVE_WORDS:
                if word in text:
                    pos_count += 1
                    total_words_scored += 1
            for word in NEGATIVE_WORDS:
                if word in text:
                    neg_count += 1
                    total_words_scored += 1

            articles.append({
                "title": title,
                "source": (a.get("source") or {}).get("name", "Unknown"),
                "published_at": a.get("publishedAt", ""),
                "url": a.get("url", ""),
            })

        if total_words_scored == 0:
            sentiment_score = 0.0
        else:
            sentiment_score = round((pos_count - neg_count) / total_words_scored, 2)

        if sentiment_score > 0.15:
            sentiment_label = "Positive"
        elif sentiment_score < -0.15:
            sentiment_label = "Negative"
        else:
            sentiment_label = "Neutral"

        return {
            "success": True,
            "sector_queried": sector,
            "articles": articles,
            "sentiment_score": sentiment_score,
            "sentiment_label": sentiment_label,
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
        }

    except requests.exceptions.RequestException as e:
        return _fallback_result(reason=str(e))


def _fallback_result(reason: str) -> dict:
    """
    Returned when live news cannot be fetched. The agent should treat
    this as 'insufficient data' rather than pretending sentiment is
    neutral by default -- the decision engine is told explicitly that
    this data point is missing.
    """
    return {
        "success": False,
        "sector_queried": None,
        "articles": [],
        "sentiment_score": None,
        "sentiment_label": "Unknown",
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "error_reason": reason,
    }


if __name__ == "__main__":
    # Quick manual test
    result = fetch_industry_news("fintech")
    print(result)
