# One-Page Project Report

## Project Title
**Startup Investment Advisor Agent**

## Team / Participant
[Your Name / Team Name Here]
Programme: [BBA / BCA / MBA / MCA]

## Problem Statement
Early-stage investors often struggle to evaluate startup pitches quickly
and objectively. Manually researching market trends, checking financial
terms for red flags, and judging a founder's idea is slow, inconsistent,
and prone to bias -- good startups get overlooked and risky ones get
funded on hype alone.

## Solution
An AI Agent that takes a startup's profile (sales, valuation, burn rate,
founder's pitch) and combines four independent, real-time signals into
one explainable recommendation:
1. **AI reasoning** (Groq-hosted LLM) analyzes the founder's pitch for
   clarity, market fit, differentiation, and execution risk.
2. **Real-time market data** (yfinance) shows whether the startup's
   sector is currently trending up or down.
3. **Real-time news sentiment** (NewsAPI) reflects current industry
   momentum from real headlines.
4. **Hard rule-based financial checks** flag overvaluation, low runway,
   and declining sales -- and these checks can override an overly
   optimistic AI score.

The agent produces a score (0-100), a category (Strong Buy / Consider
with Conditions / Pass), a red-flag report, a negotiable-terms
checklist, and a downloadable PDF report. Any non-"Pass" recommendation
requires explicit human approval before the report is finalized.

## AI Agent Workflow Demonstrated
Real Problem -> Understand -> Reason/Plan -> Use AI -> Use Tools/Data ->
Make Decision -> Take Action/Automate -> Verify -> Produce Result

## Key Technical Highlights
- **Not a simple prompt-and-display chatbot**: the AI's output is
  parsed into structured JSON and combined with 3 other independent
  data sources before any decision is made.
- **Transparent, auditable scoring**: every point in the final score is
  traceable to a specific source (see `scoring_breakdown` in output).
- **Rule checks override AI optimism**: tested and verified -- a
  startup with a near-perfect AI score (9/9/9) was still correctly
  downgraded to "Pass" due to an 83x valuation-to-revenue ratio and a
  2-month runway.
- **Graceful degradation**: if any external API is unavailable, the
  agent explicitly reports this instead of fabricating results.
- **Human-in-the-loop**: consequential recommendations require explicit
  human sign-off before the final report is generated.

## Tools & Technologies Used
Python, Streamlit, Groq API (openai/gpt-oss-120b), yfinance (Yahoo Finance),
NewsAPI.org, fpdf2 (PDF generation)

## Impact
Gives investors, incubators, or students a faster, more objective first
pass at evaluating a startup pitch -- surfacing real-time market context
and hard financial red flags that are easy to miss when relying on
pitch enthusiasm alone.
