"""PDF report for an analysis (built with fpdf2, in memory)."""
from __future__ import annotations

from fpdf import FPDF

from .schemas import AnalysisResult

_REPLACE = {"–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "•": "-", "₹": "Rs.", "→": "->", "…": "..."}


def _safe(text: str) -> str:
    """Core PDF fonts only support latin-1; replace what we can, drop the rest."""
    for k, v in _REPLACE.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


class _Report(FPDF):
    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 6, "Heuristic analysis, not a hiring decision.  Page %d" % self.page_no(), align="C")


def _h(pdf: FPDF, text: str) -> None:
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(230, 0, 35)
    pdf.cell(0, 8, _safe(text), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 30, 30)


def _p(pdf: FPDF, text: str, bold: bool = False) -> None:
    pdf.set_font("Helvetica", "B" if bold else "", 10)
    pdf.multi_cell(0, 5.5, _safe(text), new_x="LMARGIN", new_y="NEXT")


def generate_report(result: AnalysisResult) -> bytes:
    pdf = _Report()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 11, "Resume Analysis Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(90, 90, 90)
    role_note = " (auto-selected best fit)" if result.auto_selected_role else ""
    pdf.cell(0, 7, _safe(f"Target role: {result.target_role}{role_note}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 30, 30)

    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 30)
    pdf.cell(0, 14, f"{result.overall_score}/100  {_safe(result.label)}", new_x="LMARGIN", new_y="NEXT")

    _h(pdf, "Score breakdown")
    for c in result.components:
        _p(pdf, f"{c.name}: {c.score}/100  (weight {round(c.weight * 100)}%)", bold=True)
        for d in c.details:
            _p(pdf, f"  - {d}")

    _h(pdf, "Best-fit roles")
    for r in result.top_roles:
        _p(pdf, f"{r.role}: {r.fit}% fit", bold=True)
        if r.missing_required:
            _p(pdf, f"  Missing core skills: {', '.join(r.missing_required[:5])}")

    _h(pdf, "Skills detected")
    for cat, names in result.skills_by_category.items():
        _p(pdf, f"{cat}: {', '.join(names)}")

    if result.strengths:
        _h(pdf, "Strengths")
        for s in result.strengths:
            _p(pdf, f"- {s}")

    _h(pdf, "Suggestions")
    if result.suggestions:
        for s in result.suggestions:
            _p(pdf, f"[{s.severity.upper()}] {s.text}")
    else:
        _p(pdf, "No major issues found.")

    if result.jd_match is not None:
        jd = result.jd_match
        _h(pdf, f"Job description match: {jd.match}%")
        _p(pdf, f"Keyword coverage: {jd.keyword_coverage}%"
                + (f" | Skill coverage: {jd.skill_coverage}%" if jd.skill_coverage is not None else ""))
        if jd.missing_skills:
            _p(pdf, f"Skills in the JD you did not mention: {', '.join(jd.missing_skills)}")
        if jd.missing_keywords:
            _p(pdf, f"Frequent JD keywords not in your resume: {', '.join(jd.missing_keywords)}")

    return bytes(pdf.output())
