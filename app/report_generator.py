"""
report_generator.py
---------------------
TAKE ACTION / AUTOMATE + PRODUCE RESULT STAGES
(Workflow steps 7 & 9)

Generates a real output artifact (PDF file saved to disk) from the
combined analysis -- this is the agent taking a concrete action beyond
generating conversational text, and producing the final, useful result
required by the workflow.

Also generates a "Terms to Negotiate" checklist as a separate,
structured deliverable.
"""

import os
from datetime import datetime
from fpdf import FPDF

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports")


def _break_long_words(text: str, max_len: int = 40) -> str:
    """Insert a space inside any unbroken run of characters longer than
    max_len (e.g. URLs, run-on strings with no spaces). fpdf cannot wrap
    a "word" that is wider than the page, and raises FPDFException
    ("Not enough horizontal space to render a single character") instead
    of truncating -- so we pre-break long tokens ourselves.
    """
    words = text.split(" ")
    fixed_words = []
    for word in words:
        if len(word) > max_len:
            chunks = [word[i:i + max_len] for i in range(0, len(word), max_len)]
            fixed_words.append(" ".join(chunks))
        else:
            fixed_words.append(word)
    return " ".join(fixed_words)


def clean_text(text) -> str:
    """Strip/replace characters that fpdf's default helvetica font can't render,
    and ensure long unbroken strings (URLs, run-on text) can always be wrapped.

    LLM-generated text often contains "smart" typographic characters
    (non-breaking hyphens, en/em dashes, curly quotes, ellipsis) that are
    outside the Latin-1 range supported by fpdf's built-in fonts. This
    normalizes those to plain ASCII equivalents and drops anything else
    that still can't be encoded, so PDF generation never crashes.
    """
    if text is None:
        return ""
    text = str(text)
    replacements = {
        "\u2011": "-",   # non-breaking hyphen
        "\u2013": "-",   # en dash
        "\u2014": "-",   # em dash
        "\u2018": "'",   # left single quote
        "\u2019": "'",   # right single quote
        "\u201c": '"',   # left double quote
        "\u201d": '"',   # right double quote
        "\u2026": "...", # ellipsis
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    # Fallback: drop any remaining characters outside Latin-1
    text = text.encode("latin-1", "ignore").decode("latin-1")
    # Ensure fpdf always has somewhere to wrap, even mid-URL
    text = _break_long_words(text)
    return text


def safe_cell(pdf: FPDF, w, h, text, **kwargs):
    """Render pdf.cell(), and if fpdf still can't fit the text for any
    reason (edge cases clean_text() didn't anticipate), fall back to a
    placeholder instead of crashing the whole report.
    """
    try:
        pdf.cell(w, h, text, **kwargs)
    except Exception:
        try:
            pdf.cell(w, h, "[content could not be displayed]", **kwargs)
        except Exception:
            pass


def safe_multi_cell(pdf: FPDF, w, h, text, **kwargs):
    """Render pdf.multi_cell(), and if fpdf still can't fit the text for
    any reason, fall back to a placeholder instead of crashing the whole
    report. This is the final safety net -- clean_text() handles the
    common cases (unicode, long unbroken words), but this guarantees the
    PDF always finishes generating even if some content still trips
    fpdf's line-wrapping logic.
    """
    try:
        pdf.multi_cell(w, h, text, **kwargs)
    except Exception:
        try:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(w, h, "[content could not be displayed]", **kwargs)
        except Exception:
            pass


def _safe_filename(name: str) -> str:
    keep = "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in name)
    return keep.strip().replace(" ", "_") or "startup"


def build_terms_checklist(startup_profile: dict, decision: dict) -> list[str]:
    """
    Produces a concrete list of terms/conditions the investor should
    negotiate or verify before proceeding -- derived directly from the
    rule-check results and the decision category. This is a genuine
    automated output, not generic boilerplate.
    """
    checklist = []
    rule_results = decision["rule_check_results"]

    if decision["category"] == "Pass":
        checklist.append("Recommendation is Pass -- renegotiation of core terms strongly advised before any further discussion.")

    for flag in rule_results["red_flags"]:
        if "overvaluation" in flag.lower():
            checklist.append("Negotiate a lower valuation or request a down round / structured earn-out tied to milestones.")
        if "runway" in flag.lower():
            checklist.append("Request a clear 12-month runway plan or stagger funding via tranches tied to milestones.")
        if "declining revenue" in flag.lower():
            checklist.append("Request a detailed explanation and turnaround plan for the declining sales trend before proceeding.")

    checklist.append("Verify all financial figures via audited statements or bank records, not founder self-reported figures alone.")
    checklist.append("Confirm equity structure, cap table, and any existing investor rights (liquidation preference, anti-dilution).")
    checklist.append("Confirm founder vesting schedule and any existing IP/ownership assignment agreements.")

    if decision["requires_human_approval"]:
        checklist.append("HUMAN APPROVAL REQUIRED: This recommendation must be reviewed and signed off by a qualified human investor/analyst before any capital commitment.")

    return checklist


def generate_pdf_report(
    startup_profile: dict,
    ai_analysis: dict,
    market_data: dict,
    news_data: dict,
    decision: dict,
) -> str:
    """
    Builds a PDF investment report and saves it to the reports/ folder.
    Returns the file path of the generated report.
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # --- Title ---
    pdf.set_font("Helvetica", "B", 16)
    safe_cell(pdf, 0, 10, "Startup Investment Advisor Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    safe_cell(pdf, 0, 6, clean_text(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    # --- Startup Overview ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, clean_text(f"Startup: {startup_profile.get('name', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    overview_lines = [
        f"Sector: {startup_profile.get('sector', 'N/A')}",
        f"Funding Stage: {startup_profile.get('funding_stage', 'N/A')}",
        f"Valuation Ask: {startup_profile.get('valuation', 'N/A')}",
        f"Equity Offered: {startup_profile.get('equity_offered', 'N/A')}",
        f"Monthly Burn Rate: {startup_profile.get('burn_rate', 'N/A')}",
        f"Sales Trend: {startup_profile.get('sales_trend', 'N/A')}",
    ]
    for line in overview_lines:
        safe_cell(pdf, 0, 6, clean_text(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- Recommendation (headline result) ---
    pdf.set_font("Helvetica", "B", 14)
    category_colors = {
        "Strong Buy": (0, 130, 0),
        "Consider with Conditions": (200, 140, 0),
        "Pass": (170, 0, 0),
    }
    r, g, b = category_colors.get(decision["category"], (0, 0, 0))
    pdf.set_text_color(r, g, b)
    safe_cell(pdf, 0, 10, clean_text(f"Recommendation: {decision['category']} (Score: {decision['final_score']}/100)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    if decision["requires_human_approval"]:
        pdf.set_font("Helvetica", "I", 10)
        safe_cell(pdf, 0, 6, "-> Requires human approval before final action.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- Scoring breakdown ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "Scoring Breakdown", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for k, v in decision["scoring_breakdown"].items():
        safe_cell(pdf, 0, 6, clean_text(f"- {k.replace('_', ' ').title()}: {v}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- AI Analysis ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "AI Idea Assessment", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    if ai_analysis.get("success"):
        safe_multi_cell(pdf, 0, 6, clean_text(f"Summary: {ai_analysis.get('summary', 'N/A')}"))
        safe_cell(pdf, 0, 6, clean_text(f"Business Model: {ai_analysis.get('business_model_type', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")
        safe_cell(pdf, 0, 6, clean_text(f"Idea Clarity: {ai_analysis.get('idea_clarity_score')}/10  |  Market Fit: {ai_analysis.get('market_fit_score')}/10"), new_x="LMARGIN", new_y="NEXT")
        safe_cell(pdf, 0, 6, clean_text(f"Differentiation: {ai_analysis.get('differentiation_score')}/10  |  Execution Risk: {ai_analysis.get('execution_risk_score')}/10"), new_x="LMARGIN", new_y="NEXT")
        if ai_analysis.get("key_strengths"):
            safe_cell(pdf, 0, 6, clean_text("Key Strengths: " + "; ".join(ai_analysis["key_strengths"])), new_x="LMARGIN", new_y="NEXT")
        if ai_analysis.get("key_concerns"):
            safe_cell(pdf, 0, 6, clean_text("Key Concerns: " + "; ".join(ai_analysis["key_concerns"])), new_x="LMARGIN", new_y="NEXT")
    else:
        safe_cell(pdf, 0, 6, clean_text(f"Unavailable: {ai_analysis.get('error_reason', 'Unknown error')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- Market Data ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "Real-Time Market Data", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    if market_data.get("success"):
        safe_cell(pdf, 0, 6, clean_text(f"Sector Ticker: {market_data.get('ticker_used')}  |  Trend: {market_data.get('trend')}"), new_x="LMARGIN", new_y="NEXT")
        safe_cell(pdf, 0, 6, clean_text(f"1-Month Change: {market_data.get('change_1mo_pct')}%  |  3-Month Change: {market_data.get('change_3mo_pct')}%"), new_x="LMARGIN", new_y="NEXT")
    else:
        safe_cell(pdf, 0, 6, clean_text(f"Unavailable: {market_data.get('error_reason', 'Unknown error')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- News Sentiment ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "Real-Time Industry News Sentiment", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    if news_data.get("success"):
        safe_cell(pdf, 0, 6, clean_text(f"Sentiment: {news_data.get('sentiment_label')} (score: {news_data.get('sentiment_score')})"), new_x="LMARGIN", new_y="NEXT")
        for article in news_data.get("articles", [])[:3]:
            safe_multi_cell(pdf, 0, 6, clean_text(f"- {article['title']} ({article['source']})"))
    else:
        safe_cell(pdf, 0, 6, clean_text(f"Unavailable: {news_data.get('error_reason', 'Unknown error')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- Rule Check Results / Red Flags ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "Financial Rule Checks", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    rule_results = decision["rule_check_results"]
    safe_cell(pdf, 0, 6, clean_text(f"Valuation/Revenue Ratio: {rule_results.get('valuation_ratio', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")
    safe_cell(pdf, 0, 6, clean_text(f"Estimated Runway: {rule_results.get('runway_months', 'N/A')} months"), new_x="LMARGIN", new_y="NEXT")
    safe_cell(pdf, 0, 6, clean_text(f"Sales Direction: {rule_results.get('sales_direction', 'N/A')}"), new_x="LMARGIN", new_y="NEXT")
    if rule_results["red_flags"]:
        pdf.set_text_color(170, 0, 0)
        safe_cell(pdf, 0, 6, "Red Flags:", new_x="LMARGIN", new_y="NEXT")
        for flag in rule_results["red_flags"]:
            safe_multi_cell(pdf, 0, 6, clean_text(f"- {flag}"))
        pdf.set_text_color(0, 0, 0)
    else:
        safe_cell(pdf, 0, 6, "No hard rule-based red flags detected.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- Terms Checklist ---
    pdf.set_font("Helvetica", "B", 12)
    safe_cell(pdf, 0, 8, "Terms to Negotiate / Verify", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    checklist = build_terms_checklist(startup_profile, decision)
    for item in checklist:
        safe_multi_cell(pdf, 0, 6, clean_text(f"[ ] {item}"))
    pdf.ln(2)

    # --- Disclaimer ---
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    safe_multi_cell(
        pdf, 0, 5,
        "Disclaimer: This report is generated by an automated AI agent for "
        "informational and educational purposes as part of an academic "
        "project. It is not professional financial or investment advice. "
        "All investment decisions require independent human due diligence "
        "and professional consultation."
    )

    filename = f"{_safe_filename(startup_profile.get('name', 'startup'))}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)
    pdf.output(filepath)

    return filepath
