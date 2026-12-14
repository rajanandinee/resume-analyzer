"""Resume Analyzer: Streamlit UI.  Run:  streamlit run streamlit_app.py"""
import html
from pathlib import Path

import streamlit as st

from resume_analyzer import analyze_text, extract_pdf, ResumeParseError, __version__
from resume_analyzer import recommender
from resume_analyzer.report import generate_report
from resume_analyzer.skills import role_names

ROOT = Path(__file__).parent
SAMPLE = ROOT / "samples" / "sample_resume.pdf"

st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")

st.markdown("""<style>
.block-container{max-width:1100px;padding-top:1.6rem;}
header[data-testid="stHeader"]{background:transparent;}
.hero{padding:26px 30px;border-radius:22px;margin-bottom:18px;
 background:linear-gradient(120deg,#E8F0FF 0%,#F3E8FF 50%,#FFE8EE 100%);}
.hero h1{margin:0 0 4px;font-size:2.1rem;letter-spacing:-.02em;}
.hero p{margin:0;color:#444;font-size:1.02rem;}
.card{background:#fff;border:1px solid #ececec;border-radius:18px;padding:18px 20px;margin-bottom:14px;
 box-shadow:0 4px 16px rgba(0,0,0,.04);}
.ringwrap{display:flex;align-items:center;gap:22px;}
.ring{width:132px;height:132px;border-radius:50%;display:grid;place-items:center;position:relative;flex:none;}
.ring::before{content:"";position:absolute;inset:14px;background:#fff;border-radius:50%;}
.ring span{position:relative;font-size:2.1rem;font-weight:800;}
.big{font-size:1.5rem;font-weight:800;margin:0;}
.muted{color:#777;font-size:.9rem;}
.pill{display:inline-block;padding:4px 12px;border-radius:999px;font-size:.84rem;font-weight:600;margin:3px 5px 3px 0;}
.ok{background:#DDF5E8;color:#0d5c37;}.miss{background:#FFE3E3;color:#9b1c1c;}.nice{background:#FFF3CC;color:#7a5a00;}
.info{background:#E6EEFF;color:#1d4ea3;}
.bar{height:10px;border-radius:999px;background:#eee;overflow:hidden;margin:6px 0 4px;}
.bar i{display:block;height:100%;border-radius:999px;}
.sev{display:inline-block;font-size:.72rem;font-weight:800;padding:2px 9px;border-radius:999px;margin-right:8px;text-transform:uppercase;}
.sev-high{background:#FFD9D9;color:#a11;}.sev-medium{background:#FFEBC2;color:#8a5a00;}.sev-low{background:#E6EEFF;color:#1d4ea3;}
.row{padding:9px 0;border-top:1px solid #f0f0f0;}
</style>""", unsafe_allow_html=True)

st.markdown(f"""<div class="hero"><h1>📄 Resume Analyzer</h1>
<p>Upload a PDF resume and get an <b>explainable</b> score: role fit, structure, impact, contact details,
and a match against any job description.</p></div>""", unsafe_allow_html=True)


def color(score: int) -> str:
    return "#16a974" if score >= 70 else "#f08a24" if score >= 50 else "#e5484d"


def pills(items, cls):
    return "".join(f'<span class="pill {cls}">{html.escape(str(i))}</span>' for i in items) or '<span class="muted">None</span>'


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Settings")
    role_choice = st.selectbox("Target role", ["Auto (best fit)"] + role_names())
    jd = st.text_area("Job description (optional)", height=170,
                      placeholder="Paste a job posting to see which skills and keywords you are missing.")
    use_sample = st.checkbox("Try the sample resume", help="A fictional resume, handy for a quick demo.")
    st.caption("🔒 Your resume is analysed in memory and is never stored.")
    st.caption(f"v{__version__}")

uploaded = st.file_uploader("Upload your resume (text-based PDF, max 5 MB)", type=["pdf"])

data = None
if use_sample and SAMPLE.exists():
    data = SAMPLE.read_bytes()
    st.info("Showing the fictional sample resume. Untick the box in the sidebar to upload your own.")
elif uploaded is not None:
    data = uploaded.getvalue()
    if len(data) > 5 * 1024 * 1024:
        st.error("File too large (limit 5 MB).")
        data = None

if data is None:
    c1, c2, c3 = st.columns(3)
    for col, (icon, title, text) in zip((c1, c2, c3), (
        ("🎯", "Role fit", "Weighted coverage of the skills each role asks for, with word-boundary matching and aliases."),
        ("🧩", "Explainable", "Every point is traceable: skills, structure, impact, contact details and length."),
        ("📝", "Job match", "Paste a job post and see which skills and keywords your resume is missing."))):
        col.markdown(f'<div class="card"><div style="font-size:1.6rem">{icon}</div><b>{title}</b><div class="muted">{text}</div></div>',
                     unsafe_allow_html=True)
    st.stop()

try:
    extraction = extract_pdf(data)
except ResumeParseError as exc:
    st.error(str(exc))
    st.stop()

role = None if role_choice.startswith("Auto") else role_choice
result = analyze_text(extraction.text, role, jd or None, pages=extraction.pages)

# ------------------------------------------------------------------ headline
c1, c2 = st.columns([1.1, 1.4])
with c1:
    st.markdown(f"""<div class="card"><div class="ringwrap">
      <div class="ring" style="background:conic-gradient({color(result.overall_score)} {result.overall_score * 3.6}deg,#eee 0)">
        <span>{result.overall_score}</span></div>
      <div><p class="big">{html.escape(result.label)}</p>
      <p class="muted">Overall resume score</p>
      <p style="margin:8px 0 0"><span class="pill info">Target: {html.escape(result.target_role)}{' (auto)' if result.auto_selected_role else ''}</span></p>
      </div></div></div>""", unsafe_allow_html=True)
with c2:
    rows = ""
    for comp in result.components:
        rows += (f'<div style="margin-bottom:8px"><b>{html.escape(comp.name)}</b> '
                 f'<span class="muted">· {comp.score}/100 · weight {round(comp.weight * 100)}%</span>'
                 f'<div class="bar"><i style="width:{comp.score}%;background:{color(comp.score)}"></i></div></div>')
    st.markdown(f'<div class="card">{rows}</div>', unsafe_allow_html=True)

tab_over, tab_skills, tab_fix, tab_jd = st.tabs(["Overview", "Skills & roles", "Suggestions", "Job match"])

with tab_over:
    st.subheader("Why you got this score")
    for comp in result.components:
        with st.expander(f"{comp.name}: {comp.score}/100", expanded=comp.score < 70):
            for d in comp.details:
                st.write("• " + d)
    if result.strengths:
        st.subheader("What is working")
        for s in result.strengths:
            st.success(s)

with tab_skills:
    st.subheader("Skills detected")
    for cat, names in result.skills_by_category.items():
        st.markdown(f"**{cat}**<br>{pills(names, 'ok')}", unsafe_allow_html=True)
    st.subheader(f"Gaps for {result.target_role}")
    st.markdown("Core skills not found:<br>" + pills(result.role_fit.missing_required, "miss"), unsafe_allow_html=True)
    st.markdown("Nice to have:<br>" + pills(result.role_fit.missing_nice, "nice"), unsafe_allow_html=True)
    st.subheader("Best-fit roles")
    for r in result.top_roles:
        st.markdown(f'**{r.role}** · {r.fit}% fit<div class="bar"><i style="width:{r.fit}%;background:{color(r.fit)}"></i></div>',
                    unsafe_allow_html=True)
    if recommender.is_available():
        if st.toggle("Add semantic similarity (sentence embeddings)"):
            with st.spinner("Loading the embedding model…"):
                sims = recommender.semantic_role_scores(extraction.text)
            for name, sim in list(sims.items())[:3]:
                st.markdown(f"**{name}** · similarity {sim:.2f}")
    else:
        st.caption("Optional: install requirements-ml.txt to add embedding-based role similarity.")

with tab_fix:
    st.subheader("What to improve")
    if not result.suggestions:
        st.success("No major issues found.")
    for s in result.suggestions:
        st.markdown(f'<div class="row"><span class="sev sev-{s.severity}">{s.severity}</span>{html.escape(s.text)}</div>',
                    unsafe_allow_html=True)

with tab_jd:
    if result.jd_match is None:
        st.info("Paste a job description in the sidebar to see your match.")
    else:
        jm = result.jd_match
        a, b, c = st.columns(3)
        a.metric("Overall match", f"{jm.match}%")
        b.metric("Skill coverage", "n/a" if jm.skill_coverage is None else f"{jm.skill_coverage}%")
        c.metric("Keyword coverage", f"{jm.keyword_coverage}%")
        st.markdown("Skills you match:<br>" + pills(jm.matched_skills, "ok"), unsafe_allow_html=True)
        st.markdown("Skills in the job post you did not mention:<br>" + pills(jm.missing_skills, "miss"), unsafe_allow_html=True)
        st.markdown("Frequent keywords missing from your resume:<br>" + pills(jm.missing_keywords, "nice"), unsafe_allow_html=True)

st.download_button("📥 Download PDF report", data=generate_report(result), file_name="resume_report.pdf", mime="application/pdf")
st.caption("This is a transparent heuristic, not a hiring decision. Scores come from keyword, structure and formatting "
           "rules described in the README, not from a model trained on hiring outcomes.")
