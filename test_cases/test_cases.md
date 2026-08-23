# Input / Output Test Cases

These test cases were run directly against `decision_engine.py` to
validate the agent's decision-making logic across different scenarios,
including edge cases (data source failure).

---

## Case 1: Strong Healthy Startup

**Input:**
- Name: TechFlow AI | Sector: technology | Valuation: $1,500,000
- Monthly Revenue: $50,000 | Burn Rate: $20,000 | Funds Raised: $400,000
- Sales Trend: "Revenue growing rapidly, up 35% month over month"
- AI Scores: Clarity 9, Market Fit 9, Differentiation 8, Risk 2
- Market Trend: Bullish | News Sentiment: Positive

**Output:**
- **Recommendation: Strong Buy (Score: 78.3/100)**
- Red Flags: None
- Human Approval Required: Yes

---

## Case 2: Average Startup, Mixed Signals

**Input:**
- Name: QuickMeal | Sector: e-commerce | Valuation: $2,000,000
- Monthly Revenue: $20,000 | Burn Rate: $15,000 | Funds Raised: $300,000
- Sales Trend: "Revenue growing steadily"
- AI Scores: Clarity 6, Market Fit 6, Differentiation 4, Risk 5
- Market Trend: Neutral | News Sentiment: Neutral

**Output:**
- **Recommendation: Pass (Score: 34.2/100)**
- Red Flags: None (fails on merit, not hard rules)
- Human Approval Required: No

*This demonstrates the agent doesn't need red flags to reject a
mediocre opportunity -- weak underlying scores are enough.*

---

## Case 3: Overvalued + Declining Sales (Red Flag Override Test)

**Input:**
- Name: RiskyCo | Sector: fintech | Valuation: $10,000,000
- Monthly Revenue: $10,000 | Burn Rate: $50,000 | Funds Raised: $100,000
- Sales Trend: "Sales have been declining for the past two quarters"
- AI Scores: Clarity 9, Market Fit 9, Differentiation 9, Risk 1 (AI was very optimistic)
- Market Trend: Bullish | News Sentiment: Positive

**Output:**
- **Recommendation: Pass (Score: 37.5/100)**
- Red Flags:
  - Valuation is 83.3x annual revenue (threshold: 15x) -- overvaluation risk
  - Estimated runway is only 2.0 months (threshold: 6 months) -- funding risk
  - Sales trend description indicates declining revenue
- Human Approval Required: No

*This is the key test proving the hard rule-check layer overrides an
overly optimistic AI score -- the AI gave near-perfect scores (9/9/9),
but the hard financial red flags correctly dragged the result down to
Pass. This demonstrates genuine conditional decision-making, not a
single AI opinion.*

---

## Case 4: Data Source Failures (Graceful Degradation Test)

**Input:**
- Name: UnknownStartup | Sector: space tech | Valuation: $5,000,000
- Monthly Revenue: $5,000 | Burn Rate: $30,000 | Funds Raised: $150,000
- AI analysis: unavailable (API key not configured)
- Market data: unavailable (network error)
- News data: unavailable (network error)

**Output:**
- **Recommendation: Pass (Score: 0/100)**
- Red Flags:
  - Valuation is 83.3x annual revenue (threshold: 15x) -- overvaluation risk
  - Estimated runway is only 5.0 months (threshold: 6 months) -- funding risk
- Human Approval Required: No

*This proves the agent degrades safely when external data sources are
unavailable: it does NOT fabricate optimistic data or crash. Missing
sources are scored as 0 contribution and explicitly logged as
unavailable in the notes, while the hard financial rule checks (which
only need user-supplied numbers) still run correctly.*
