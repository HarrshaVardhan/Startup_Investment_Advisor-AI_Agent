# List of AI Tools & Technologies Used

## AI / Generative AI Tools
- **Groq API** (model: openai/gpt-oss-120b, via Groq's
  OpenAI-compatible endpoint) -- core reasoning engine used to analyze
  founder pitch text and produce a structured viability assessment
  (idea clarity, market fit, differentiation, execution risk). Used
  inside `app/ai_reasoning.py`.
- **Claude (via claude.ai / Anthropic development assistant)** -- used
  during development to help design the agent architecture, write and
  review code, and structure the submission materials. See the
  AI Prompt-History Document for detail on how AI assistance was used
  during the build process, in compliance with originality requirements.

## APIs / External Data Sources
- **yfinance (Yahoo Finance)** -- real-time/recent market and sector
  performance data. No API key required.
- **NewsAPI.org** -- real-time industry news headlines for sentiment
  analysis. Free-tier API key required.

## Programming Languages & Frameworks
- **Python 3.10+**
- **Streamlit** -- web UI framework for the interactive application
- **fpdf2** -- PDF report generation
- **python-dotenv** -- secure API key management

## Development Approach
The project was developed iteratively: architecture and workflow were
planned first, then each module (market data tool, news data tool, AI
reasoning module, decision engine, report generator, UI) was built,
tested, and verified individually before being integrated into the
final orchestrated agent (`app/main.py`).
