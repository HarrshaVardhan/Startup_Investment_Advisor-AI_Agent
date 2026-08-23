# Startup Investment Advisor Agent

An AI Agent that evaluates early-stage startup pitches by combining:
- **AI reasoning** (Groq-hosted Llama model) analyzing the founder's pitch
- **Real-time market data** (via yfinance) for the relevant sector
- **Real-time industry news sentiment** (via NewsAPI.org)
- **Hard rule-based financial checks** (valuation ratio, runway, sales trend)

...into one explainable investment recommendation (Strong Buy / Consider
with Conditions / Pass), a scoring breakdown, a red-flag report, a
negotiable-terms checklist, and a downloadable PDF report. High-stakes
recommendations require explicit human approval before the final report
is generated.

## AI Agent Workflow

```
Real Problem -> Understand -> Reason/Plan -> Use AI -> Use Tools/Data
-> Make Decision -> Take Action/Automate -> Verify -> Produce Result
```

| Stage | File |
|---|---|
| Understand + UI | `app/main.py` |
| Reason/Plan + Use AI | `app/ai_reasoning.py` |
| Use Tools/Data (market) | `app/market_data.py` |
| Use Tools/Data (news) | `app/news_data.py` |
| Make Decision | `app/decision_engine.py` |
| Take Action/Automate + Produce Result | `app/report_generator.py` |

## Prerequisites

- Python 3.10+
- A free **Groq API key** (no credit card needed): https://console.groq.com/keys
- A free **NewsAPI.org key**: https://newsapi.org/register

## Installation

```bash
# 1. Clone/unzip the project, then move into it
cd startup-investment-advisor

# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API keys
cp .env.example .env
# then open .env and paste in your real keys
```

## Running the Agent

```bash
cd app
streamlit run main.py
```

This opens the app in your browser (usually `http://localhost:8501`).

## Testing Individual Modules

Each tool module can be tested standalone before running the full app:

```bash
cd app
python market_data.py     # should print live market trend data for "technology"
python news_data.py       # should print live news + sentiment for "fintech"
python ai_reasoning.py    # should print a structured AI pitch analysis (requires GROQ_API_KEY)
```

## Using the App

1. Fill in the startup profile (name, sector, valuation, burn rate, etc.)
2. Paste in the founder's pitch description
3. Click **"Run Investment Analysis"**
4. Watch the pipeline execute live (market data -> news -> AI analysis -> decision)
5. Review the recommendation, scoring breakdown, red flags, and terms checklist
6. If approval is required, click the approval button
7. Download the generated PDF report

## Project Structure

```
startup-investment-advisor/
├── app/
│   ├── main.py               # Streamlit UI + orchestration
│   ├── config.py              # API keys + decision thresholds
│   ├── market_data.py         # Real-time market data tool
│   ├── news_data.py           # Real-time news sentiment tool
│   ├── ai_reasoning.py        # Groq (Llama) based pitch analysis
│   ├── decision_engine.py     # Rule + AI score fusion -> recommendation
│   └── report_generator.py    # PDF report + terms checklist generation
├── data/                      # (optional) logged past evaluations
├── reports/                   # Generated PDF reports land here
├── test_cases/                # Input/output test cases for submission
├── screenshots/               # Screenshots for submission
├── requirements.txt
├── .env.example
└── README.md
```

## Notes on Data Sources

- Market sector is mapped to a representative ETF ticker (see
  `SECTOR_TICKER_MAP` in `market_data.py`); unrecognized sectors fall
  back to the S&P 500 (`^GSPC`).
- News sentiment uses transparent keyword scoring on top of real
  headlines from the last 14 days.
- If any data source is unavailable (no API key, no internet, rate
  limit), the agent reports this explicitly in the output rather than
  fabricating results.

## Disclaimer

This is an academic project built for the "Build an AI Agent"
competition. It is not professional financial or investment advice.
All recommendations require independent human due diligence.
