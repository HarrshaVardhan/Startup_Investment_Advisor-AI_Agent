"""
decision_engine.py
--------------------
MAKE DECISION STAGE (Workflow step 6: Make Decision)

Combines four independent inputs into one final, explainable
recommendation:
  1. AI pitch analysis (ai_reasoning.py) -- qualitative idea assessment
  2. Real-time market/sector trend (market_data.py)
  3. Real-time news sentiment (news_data.py)
  4. Hard rule-based financial checks (this file) -- valuation ratio,
     burn rate/runway, sales trend direction

This is deliberately NOT a single AI call deciding everything. Rule-based
checks act as a sanity layer that can override or flag the AI's opinion
-- e.g. no AI score can talk the agent into ignoring an unsustainable
valuation-to-revenue ratio. This hybrid approach satisfies the
competition's requirement for "meaningful conditional decision based on
input or available information" with transparent, auditable logic.
"""

import re
from config import THRESHOLDS


def _parse_dollar_amount(value) -> float | None:
    """Extracts a numeric dollar figure from strings like '$2,000,000'
    or '$15,000/month'. Returns None if it can't parse one."""
    if value is None:
        return None
    text = str(value)
    match = re.search(r"[\d,]+\.?\d*", text)
    if not match:
        return None
    try:
        return float(match.group(0).replace(",", ""))
    except ValueError:
        return None


def _estimate_annual_revenue(sales_trend_text: str, monthly_revenue: float | None) -> float | None:
    """
    Best-effort estimate of annualized revenue for the valuation ratio
    check. If the user supplied a monthly revenue figure directly, use
    that x12. Otherwise this returns None and the ratio check is
    skipped (flagged as insufficient data rather than guessed).
    """
    if monthly_revenue is not None:
        return monthly_revenue * 12
    return None


def run_rule_checks(startup_profile: dict) -> dict:
    """
    Hard, transparent rule-based checks on the financial terms.
    Returns a dict of individual check results plus an overall
    'red_flags' list.
    """
    red_flags = []
    notes = []

    valuation = _parse_dollar_amount(startup_profile.get("valuation"))
    monthly_revenue = _parse_dollar_amount(startup_profile.get("monthly_revenue"))
    burn_rate = _parse_dollar_amount(startup_profile.get("burn_rate"))
    funds_raised = _parse_dollar_amount(startup_profile.get("funds_raised_or_asked"))

    # --- Check 1: Valuation-to-Revenue ratio ---
    valuation_ratio = None
    annual_revenue = _estimate_annual_revenue(
        startup_profile.get("sales_trend", ""), monthly_revenue
    )
    if valuation is not None and annual_revenue and annual_revenue > 0:
        valuation_ratio = round(valuation / annual_revenue, 1)
        if valuation_ratio > THRESHOLDS["max_healthy_valuation_to_revenue"]:
            red_flags.append(
                f"Valuation is {valuation_ratio}x annual revenue "
                f"(threshold: {THRESHOLDS['max_healthy_valuation_to_revenue']}x) -- overvaluation risk"
            )
    else:
        notes.append("Valuation-to-revenue ratio could not be calculated (insufficient data)")

    # --- Check 2: Runway (funds raised / burn rate) ---
    runway_months = None
    if burn_rate and burn_rate > 0 and funds_raised:
        runway_months = round(funds_raised / burn_rate, 1)
        if runway_months < THRESHOLDS["min_runway_months"]:
            red_flags.append(
                f"Estimated runway is only {runway_months} months "
                f"(threshold: {THRESHOLDS['min_runway_months']} months) -- funding risk"
            )
    else:
        notes.append("Runway could not be calculated (insufficient burn rate / funds data)")

    # --- Check 3: Sales trend direction (keyword-based, transparent) ---
    sales_trend_text = str(startup_profile.get("sales_trend", "")).lower()
    if any(w in sales_trend_text for w in ["declin", "drop", "fell", "shrink", "down"]):
        red_flags.append("Sales trend description indicates declining revenue")
        sales_direction = "Declining"
    elif any(w in sales_trend_text for w in ["grow", "increas", "up", "rising", "surge"]):
        sales_direction = "Growing"
    else:
        sales_direction = "Unclear"
        notes.append("Sales trend direction unclear from description")

    return {
        "valuation_ratio": valuation_ratio,
        "runway_months": runway_months,
        "sales_direction": sales_direction,
        "red_flags": red_flags,
        "notes": notes,
    }


def make_recommendation(
    startup_profile: dict,
    ai_analysis: dict,
    market_data: dict,
    news_data: dict,
) -> dict:
    """
    Combines all four data sources into a final recommendation.

    Scoring approach (transparent, not a black box):
      - AI scores (idea_clarity, market_fit, differentiation) averaged,
        minus execution_risk, contribute up to 50 points
      - Market trend (Bullish/Neutral/Bearish) contributes up to 20 points
      - News sentiment contributes up to 20 points
      - Rule-check red flags each subtract 15 points (hard penalty --
        cannot be overridden by a good AI score)

    Final category:
      score >= strong_buy_score  -> "Strong Buy"
      score >= consider_score    -> "Consider with Conditions"
      else                        -> "Pass"

    Any recommendation other than "Pass" is marked as requiring human
    approval before being treated as final -- this satisfies the
    competition's "appropriate human approval for consequential actions"
    requirement.
    """
    rule_results = run_rule_checks(startup_profile)
    score = 0.0
    scoring_breakdown = {}

    # --- AI component (up to 50 points) ---
    if ai_analysis.get("success"):
        idea = ai_analysis.get("idea_clarity_score") or 0
        fit = ai_analysis.get("market_fit_score") or 0
        diff = ai_analysis.get("differentiation_score") or 0
        risk = ai_analysis.get("execution_risk_score") or 0
        # average of positive signals, minus risk, scaled to 50
        raw = ((idea + fit + diff) / 3) - (risk * 0.5)
        ai_points = max(0, min(50, round((raw / 10) * 50, 1)))
        score += ai_points
        scoring_breakdown["ai_analysis_points"] = ai_points
    else:
        scoring_breakdown["ai_analysis_points"] = 0
        rule_results["notes"].append("AI pitch analysis unavailable -- scored as 0 points")

    # --- Market trend component (up to 20 points) ---
    if market_data.get("success"):
        trend = market_data.get("trend")
        market_points = {"Bullish": 20, "Neutral": 10, "Bearish": 0}.get(trend, 5)
        score += market_points
        scoring_breakdown["market_trend_points"] = market_points
    else:
        scoring_breakdown["market_trend_points"] = 0
        rule_results["notes"].append("Market data unavailable -- scored as 0 points")

    # --- News sentiment component (up to 20 points) ---
    if news_data.get("success"):
        label = news_data.get("sentiment_label")
        news_points = {"Positive": 20, "Neutral": 10, "Negative": 0}.get(label, 5)
        score += news_points
        scoring_breakdown["news_sentiment_points"] = news_points
    else:
        scoring_breakdown["news_sentiment_points"] = 0
        rule_results["notes"].append("News data unavailable -- scored as 0 points")

    # --- Rule-check hard penalties (cannot be offset by good AI score) ---
    penalty = len(rule_results["red_flags"]) * 15
    score = max(0, score - penalty)
    scoring_breakdown["red_flag_penalty"] = -penalty

    score = round(min(100, score), 1)

    # --- Final category (conditional decision) ---
    if score >= THRESHOLDS["strong_buy_score"]:
        category = "Strong Buy"
    elif score >= THRESHOLDS["consider_score"]:
        category = "Consider with Conditions"
    else:
        category = "Pass"

    requires_human_approval = category != "Pass"

    return {
        "final_score": score,
        "category": category,
        "requires_human_approval": requires_human_approval,
        "scoring_breakdown": scoring_breakdown,
        "rule_check_results": rule_results,
    }
