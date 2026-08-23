"""
ai_reasoning.py
-----------------
REASONING / PLANNING STAGE (Workflow steps 3-4: Reason/Plan, Use AI)

Uses a Groq-hosted Llama model (via the OpenAI-compatible API) to
analyze a founder's pitch text and startup profile, producing a
structured, explainable assessment -- NOT a free-form chat response.
This is what separates the agent from a "simple prompt -> display
response" chatbot: the AI's output is parsed into structured fields
that feed directly into the decision engine (decision_engine.py) as
one input among several (market data, news sentiment, rule-based
checks).
"""

import json
import re
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_MODEL

SYSTEM_PROMPT = """You are an analytical assistant helping an investment \
evaluation agent assess early-stage startups. You are NOT giving \
personal financial advice to an individual -- you are producing a \
structured, evidence-based analysis component that will be combined \
with real market data and rule-based checks by a larger decision \
system. A human will review the final combined output before any \
investment action is taken.

Given a startup's profile and the founder's own description of their \
idea, evaluate it on these dimensions and respond with ONLY a valid \
JSON object (no markdown, no preamble, no explanation outside the \
JSON) in exactly this shape:

{
  "idea_clarity_score": <0-10 integer, how clear and coherent the pitch is>,
  "market_fit_score": <0-10 integer, how well the idea fits a real market need>,
  "differentiation_score": <0-10 integer, how differentiated vs likely competitors>,
  "execution_risk_score": <0-10 integer, HIGHER = more risk in executing this idea>,
  "key_strengths": [<up to 3 short strings>],
  "key_concerns": [<up to 3 short strings>],
  "business_model_type": <short string, e.g. "SaaS subscription", "marketplace", "D2C ecommerce">,
  "summary": <2-3 sentence plain-language summary of your assessment>
}

Be honest and critical -- do not inflate scores to be encouraging. \
Many startup ideas are mediocre; reflect that honestly in the scores \
when warranted. Base your assessment only on the information given."""


def analyze_pitch(startup_profile: dict) -> dict:
    """
    Sends the founder's pitch + startup profile to a Groq-hosted Llama
    model for structured analysis.

    startup_profile is expected to contain keys like:
      name, sector, sales_trend, valuation, equity_offered,
      burn_rate, funding_stage, pitch_text

    Returns a dict with the parsed AI assessment, or a fallback dict
    with success=False if the call fails or the AI does not run.
    """
    if not GROQ_API_KEY:
        return _fallback_result(reason="GROQ_API_KEY not configured in .env")

    user_message = _build_user_message(startup_profile)

    try:
        # Groq exposes an OpenAI-compatible endpoint, so the `openai`
        # SDK is reused here -- just pointed at Groq's base_url with a
        # Groq key instead of an OpenAI one.
        client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=800,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )

        raw_text = response.choices[0].message.content.strip()

        parsed = _parse_json_response(raw_text)
        if parsed is None:
            return _fallback_result(reason="Could not parse AI response as JSON", raw=raw_text)

        parsed["success"] = True
        parsed["raw_response"] = raw_text  # kept for the AI Prompt-History submission requirement
        return parsed

    except Exception as e:
        return _fallback_result(reason=str(e))


def _build_user_message(profile: dict) -> str:
    return f"""Startup Profile:
Name: {profile.get('name', 'N/A')}
Sector: {profile.get('sector', 'N/A')}
Funding Stage: {profile.get('funding_stage', 'N/A')}
Sales Trend (recent): {profile.get('sales_trend', 'N/A')}
Valuation Ask: {profile.get('valuation', 'N/A')}
Equity Offered: {profile.get('equity_offered', 'N/A')}
Monthly Burn Rate: {profile.get('burn_rate', 'N/A')}

Founder's Pitch / Idea Description:
\"\"\"
{profile.get('pitch_text', 'N/A')}
\"\"\"

Analyze this startup per your instructions and return only the JSON object."""


def _parse_json_response(raw_text: str) -> dict | None:
    """Extracts and parses a JSON object from the AI's raw text response,
    tolerating minor formatting like stray markdown code fences."""
    cleaned = re.sub(r"```json|```", "", raw_text).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract the first {...} block as a fallback
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
        return None


def _fallback_result(reason: str, raw: str = "") -> dict:
    return {
        "success": False,
        "error_reason": reason,
        "raw_response": raw,
        "idea_clarity_score": None,
        "market_fit_score": None,
        "differentiation_score": None,
        "execution_risk_score": None,
        "key_strengths": [],
        "key_concerns": [],
        "business_model_type": "Unknown",
        "summary": "AI analysis unavailable -- see error_reason.",
    }


if __name__ == "__main__":
    # Quick manual test
    test_profile = {
        "name": "GreenCart",
        "sector": "e-commerce",
        "funding_stage": "Seed",
        "sales_trend": "Revenue grew 20% month-over-month for 3 months",
        "valuation": "$2,000,000",
        "equity_offered": "10%",
        "burn_rate": "$15,000/month",
        "pitch_text": "GreenCart is a same-day grocery delivery app focused "
                       "on eco-friendly packaging and local farm partnerships.",
    }
    result = analyze_pitch(test_profile)
    print(json.dumps(result, indent=2))
