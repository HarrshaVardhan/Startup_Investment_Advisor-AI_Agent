"""
main.py
--------
ORCHESTRATOR + UI (Streamlit)

Ties together every stage of the AI Agent Workflow into one runnable
application:

  1. Real Problem      -> user submits a startup profile via the form
  2. Understand         -> form data structured into startup_profile dict
  3. Reason/Plan         -> ai_reasoning.analyze_pitch() plans/interprets
  4. Use AI               -> Groq (Llama) call inside ai_reasoning
  5. Use Tools/Data       -> market_data.fetch_market_performance() +
                             news_data.fetch_industry_news()
  6. Make Decision        -> decision_engine.make_recommendation()
  7. Take Action/Automate -> report_generator.generate_pdf_report()
  8. Verify                -> rule-check cross-validation (inside
                             decision_engine) + human approval step below
  9. Produce Result        -> final report displayed + downloadable PDF

Run with: streamlit run app/main.py
"""

import streamlit as st
import json
import os
from datetime import datetime

from config import keys_configured
from market_data import fetch_market_performance
from news_data import fetch_industry_news
from ai_reasoning import analyze_pitch
from decision_engine import make_recommendation
from report_generator import generate_pdf_report, build_terms_checklist

st.set_page_config(page_title="Startup Investment Advisor Agent", page_icon="ЁЯУИ", layout="wide")

# --- Session state init ---
if "result" not in st.session_state:
    st.session_state.result = None
if "approved" not in st.session_state:
    st.session_state.approved = False
if "prompt_log" not in st.session_state:
    st.session_state.prompt_log = []  # for AI Prompt-History submission doc

st.title("ЁЯУИ Startup Investment Advisor Agent")
st.caption(
    "An AI Agent that evaluates a startup pitch using real-time market data, "
    "real-time news sentiment, AI reasoning, and hard financial rule checks "
    "to produce an explainable investment recommendation."
)

# --- Configuration warning ---
keys = keys_configured()
missing = [k for k, v in keys.items() if not v]
if missing:
    st.warning(
        f"тЪая╕П Missing API key(s): {', '.join(missing)}. "
        "Copy .env.example to .env and fill in your keys before running for real results. "
        "The agent will still run and clearly report which data sources are unavailable."
    )

# --- Input Form ---
with st.form("startup_form"):
    st.subheader("1я╕ПтГг Startup Profile")
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Startup Name", placeholder="e.g. GreenCart")
        sector = st.text_input("Sector / Industry", placeholder="e.g. e-commerce, fintech, healthcare")
        funding_stage = st.selectbox("Funding Stage", ["Pre-seed", "Seed", "Series A", "Series B+"])
        valuation = st.text_input("Valuation Ask", placeholder="e.g. $2,000,000")
        equity_offered = st.text_input("Equity Offered", placeholder="e.g. 10%")
    with col2:
        monthly_revenue = st.text_input("Current Monthly Revenue", placeholder="e.g. $20,000")
        burn_rate = st.text_input("Monthly Burn Rate", placeholder="e.g. $15,000")
        funds_raised_or_asked = st.text_input("Total Funds Being Raised", placeholder="e.g. $300,000")
        sales_trend = st.text_area("Sales Trend (describe recent performance)",
                                     placeholder="e.g. Revenue grew 20% month-over-month for the last 3 months")

    st.subheader("2я╕ПтГг Founder's Pitch")
    pitch_text = st.text_area(
        "Describe the startup idea, business model, and target market",
        height=150,
        placeholder="e.g. GreenCart is a same-day grocery delivery app focused on eco-friendly "
                    "packaging and local farm partnerships, targeting urban millennials...",
    )

    submitted = st.form_submit_button("ЁЯЪА Run Investment Analysis")

# --- Run the agent pipeline ---
if submitted:
    if not name or not pitch_text:
        st.error("Please provide at least a Startup Name and Founder's Pitch.")
    else:
        startup_profile = {
            "name": name,
            "sector": sector or "general",
            "funding_stage": funding_stage,
            "valuation": valuation,
            "equity_offered": equity_offered,
            "monthly_revenue": monthly_revenue,
            "burn_rate": burn_rate,
            "funds_raised_or_asked": funds_raised_or_asked,
            "sales_trend": sales_trend,
            "pitch_text": pitch_text,
        }

        with st.status("Running AI Agent pipeline...", expanded=True) as status:
            st.write("ЁЯФН Step 1/4: Fetching real-time market data...")
            market_result = fetch_market_performance(startup_profile["sector"])

            st.write("ЁЯУ░ Step 2/4: Fetching real-time industry news...")
            news_result = fetch_industry_news(startup_profile["sector"])

            st.write("ЁЯза Step 3/4: Running AI pitch analysis (Groq / Llama)...")
            ai_result = analyze_pitch(startup_profile)
            st.session_state.prompt_log.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "startup": name,
                "ai_raw_response": ai_result.get("raw_response", ""),
            })

            st.write("тЪЦя╕П Step 4/4: Running decision engine (rules + AI + market + news)...")
            decision = make_recommendation(startup_profile, ai_result, market_result, news_result)

            status.update(label="Analysis complete тЬЕ", state="complete")

        st.session_state.result = {
            "startup_profile": startup_profile,
            "ai_result": ai_result,
            "market_result": market_result,
            "news_result": news_result,
            "decision": decision,
        }
        st.session_state.approved = False

# --- Display results ---
if st.session_state.result:
    r = st.session_state.result
    decision = r["decision"]

    st.divider()
    st.subheader("ЁЯУК Recommendation")

    category_color = {
        "Strong Buy": "green",
        "Consider with Conditions": "orange",
        "Pass": "red",
    }.get(decision["category"], "gray")

    st.markdown(f"### :{category_color}[{decision['category']}] тАФ Score: {decision['final_score']}/100")

    col1, col2, col3 = st.columns(3)
    col1.metric("AI Analysis Points", decision["scoring_breakdown"].get("ai_analysis_points", 0))
    col2.metric("Market Trend Points", decision["scoring_breakdown"].get("market_trend_points", 0))
    col3.metric("News Sentiment Points", decision["scoring_breakdown"].get("news_sentiment_points", 0))

    if decision["rule_check_results"]["red_flags"]:
        st.error("**Red Flags Detected:**\n" + "\n".join(f"- {f}" for f in decision["rule_check_results"]["red_flags"]))
    else:
        st.success("No hard rule-based red flags detected.")

    with st.expander("ЁЯза AI Pitch Analysis Details"):
        st.json(r["ai_result"])

    with st.expander("ЁЯУИ Real-Time Market Data"):
        st.json(r["market_result"])

    with st.expander("ЁЯУ░ Real-Time News Sentiment"):
        st.json(r["news_result"])

    st.subheader("ЁЯУЭ Terms to Negotiate / Verify")
    checklist = build_terms_checklist(r["startup_profile"], decision)
    for item in checklist:
        st.checkbox(item, key=item)

    # --- Human approval gate ---
    if decision["requires_human_approval"]:
        st.divider()
        st.subheader("тЬЛ Human Approval Required")
        st.info(
            "This recommendation is not final. A qualified human reviewer must "
            "approve it before it is treated as an actionable investment decision."
        )
        approve = st.button("тЬЕ I have reviewed this and approve generating the final report")
        if approve:
            st.session_state.approved = True
    else:
        st.session_state.approved = True  # "Pass" category needs no approval to document

    # --- Generate & download report (the "Take Action" step) ---
    if st.session_state.approved:
        st.divider()
        st.subheader("ЁЯУД Final Report")
        filepath = generate_pdf_report(
            r["startup_profile"], r["ai_result"], r["market_result"], r["news_result"], decision
        )
        st.success(f"Report generated: {os.path.basename(filepath)}")
        with open(filepath, "rb") as f:
            st.download_button("тмЗя╕П Download PDF Report", f, file_name=os.path.basename(filepath), mime="application/pdf")

# --- Prompt history (for submission requirement) ---
if st.session_state.prompt_log:
    with st.sidebar:
        st.subheader("ЁЯУЬ AI Prompt History (this session)")
        st.download_button(
            "Download Prompt History (JSON)",
            data=json.dumps(st.session_state.prompt_log, indent=2),
            file_name="ai_prompt_history.json",
            mime="application/json",
        )
