import pytest

from resume_analyzer import analyze_text, extract_pdf, ResumeParseError
from resume_analyzer.analyzer import (_has_metric, _merge_bullet_lines, detect_sections,
                                      match_job_description)
from resume_analyzer.skills import ROLES, find_skills, role_fit
from resume_analyzer.report import generate_report


# ---------------------------------------------------------------- skills
def test_word_boundaries_avoid_false_positives():
    found = find_skills("Digital marketing and express interest in spring 2024.")
    assert "git" not in found and "express.js" not in found and "spring boot" not in found


def test_mysql_is_not_plain_sql():
    found = find_skills("Used MySQL daily.")
    assert "mysql" in found and "sql" not in found


def test_aliases_and_special_characters():
    found = find_skills("ML, NLP, C++, C#, Node.js, CI/CD, Python3, sklearn")
    for skill in ("machine learning", "nlp", "c++", "c#", "node.js", "ci/cd", "python", "scikit-learn"):
        assert skill in found, skill


def test_nodejs_does_not_imply_javascript():
    assert "javascript" not in find_skills("Built services with Node.js")


def test_role_fit_is_weighted_and_bounded():
    full = set(ROLES["Backend Developer"]["required"]) | set(ROLES["Backend Developer"]["nice"])
    assert role_fit(full, "Backend Developer")["fit"] == 100
    assert role_fit(set(), "Backend Developer")["fit"] == 0
    partial = role_fit({"python", "sql"}, "Backend Developer")
    assert 0 < partial["fit"] < 100 and "docker" in partial["missing_required"]


# ---------------------------------------------------------------- text helpers
def test_lone_bullet_glyph_is_merged_into_next_line():
    lines = _merge_bullet_lines(["Experience", "•", "Built an API serving 2,000 requests", "- Reduced latency by 30%"])
    assert lines == ["Experience", "Built an API serving 2,000 requests", "Reduced latency by 30%"]


def test_metric_detection_ignores_years_and_emails():
    assert _has_metric("Reduced latency by 35%")
    assert _has_metric("Handled 2,000 requests per minute")
    assert not _has_metric("Studied at Example University, 2019 - 2023")
    assert not _has_metric("Contact me at user2024@example.com about the role")


def test_section_detection():
    lines = ["EXPERIENCE", "Education:", "Technical Skills", "Personal Projects", "Hobbies and interests"]
    assert detect_sections(lines) == {"experience", "education", "skills", "projects"}


# ---------------------------------------------------------------- scoring behaviour
GOOD = """Jane Doe
jane@example.com | +91 99999 11111 | github.com/jane | linkedin.com/in/jane
SUMMARY
Backend engineer who ships reliable Python services.
EXPERIENCE
Built 6 FastAPI endpoints handling 2,000 requests per minute with Docker and PostgreSQL
Reduced SQL query time by 40% using indexes and Git-based code reviews
PROJECTS
Designed a REST API with Redis caching that cut response time by 55%
EDUCATION
B.Tech Computer Science 2022 - 2026
SKILLS
Python, SQL, FastAPI, Docker, Git, PostgreSQL, REST API
ACHIEVEMENTS
Won a hackathon with a team of 4
"""

WEAK = """John
Worked on various things and was responsible for many tasks in the team during the year
Helped with some projects and also attended many meetings with different people there
"""


def test_good_resume_scores_much_higher_than_weak_resume():
    good, weak = analyze_text(GOOD, "Backend Developer"), analyze_text(WEAK, "Backend Developer")
    assert good.overall_score >= 70 and weak.overall_score <= 35
    assert good.overall_score - weak.overall_score >= 35


def test_adding_metrics_raises_impact_score_all_else_equal():
    # identical wording and verbs; only the numbers differ
    before = "EXPERIENCE\nReduced payment failures across many daily transactions during the internship\n" * 3
    after = "EXPERIENCE\nReduced payment failures by 35% across 12,000 daily transactions during the internship\n" * 3
    impact = lambda t: next(c for c in analyze_text(t).components if c.name == "Impact").score
    assert impact(after) - impact(before) >= 40


def test_action_verbs_raise_impact_score_all_else_equal():
    weak = "EXPERIENCE\nResponsible for payment failures across many daily transactions during the internship\n" * 3
    strong = "EXPERIENCE\nReduced payment failures across many daily transactions during the internship\n" * 3
    impact = lambda t: next(c for c in analyze_text(t).components if c.name == "Impact").score
    assert impact(strong) > impact(weak)


def test_component_weights_sum_to_one_and_overall_matches():
    r = analyze_text(GOOD, "Backend Developer")
    assert abs(sum(c.weight for c in r.components) - 1.0) < 1e-9
    assert r.overall_score == round(sum(c.score * c.weight for c in r.components))
    assert all(0 <= c.score <= 100 for c in r.components)


def test_auto_role_selection_picks_best_fit():
    ds = "SKILLS\nPython, pandas, scikit-learn, machine learning, statistics, SQL, matplotlib\n"
    r = analyze_text(ds)
    assert r.auto_selected_role and r.target_role == r.top_roles[0].role == "Data Scientist"


def test_unknown_role_raises():
    with pytest.raises(ValueError):
        analyze_text(GOOD, "Astronaut")


def test_suggestions_are_sorted_by_severity():
    order = {"high": 0, "medium": 1, "low": 2}
    sev = [order[s.severity] for s in analyze_text(WEAK, "Backend Developer").suggestions]
    assert sev == sorted(sev) and sev[0] == 0


def test_missing_contact_details_are_reported():
    r = analyze_text("SKILLS\nPython SQL Git\n")
    texts = " ".join(s.text for s in r.suggestions)
    assert "email" in texts.lower() and "LinkedIn" in texts


# ---------------------------------------------------------------- job description matching
JD = "We need a backend engineer with Python, FastAPI, Kubernetes and Terraform. Strong PostgreSQL and Docker required."


def test_jd_match_finds_gaps():
    r = analyze_text(GOOD, "Backend Developer", job_description=JD)
    assert r.jd_match is not None
    assert {"kubernetes", "terraform"} <= set(r.jd_match.missing_skills)
    assert {"python", "fastapi", "docker", "postgresql"} <= set(r.jd_match.matched_skills)
    assert 0 < r.jd_match.match < 100


def test_jd_without_known_skills_uses_keyword_coverage_only():
    jd = match_job_description("I enjoy gardening and cooking", set(), "Seeking a gardening enthusiast who loves cooking")
    assert jd.skill_coverage is None and jd.match == jd.keyword_coverage


def test_blank_jd_is_ignored():
    assert analyze_text(GOOD, "Backend Developer", job_description="   ").jd_match is None


# ---------------------------------------------------------------- PDF in / PDF out
def test_extract_pdf_from_sample(sample_pdf):
    ex = extract_pdf(sample_pdf)
    assert ex.pages == 1 and "Aarav Sharma" in ex.text


def test_extract_rejects_non_pdf_and_garbage():
    with pytest.raises(ResumeParseError):
        extract_pdf(b"hello world, definitely not a pdf")
    with pytest.raises(ResumeParseError):
        extract_pdf(b"%PDF-1.4 this is corrupted")


def test_sample_resume_end_to_end(sample_pdf):
    ex = extract_pdf(sample_pdf)
    r = analyze_text(ex.text, pages=ex.pages)
    assert 60 <= r.overall_score <= 95 and r.stats["pages"] == 1
    assert r.skills_by_category and r.strengths


def test_report_is_a_readable_pdf_with_real_content(sample_pdf):
    ex = extract_pdf(sample_pdf)
    r = analyze_text(ex.text, "Data Scientist", job_description=JD, pages=ex.pages)
    pdf_bytes = generate_report(r)
    assert pdf_bytes.startswith(b"%PDF")
    back = extract_pdf(pdf_bytes).text
    assert "Resume Analysis Report" in back and f"{r.overall_score}/100" in back
    assert "Data Scientist" in back and "Job description match" in back
    # the v1 bug: the report always said "No missing skills detected"
    assert "statistics" in back.lower() and "visualization" in back.lower()
    assert "Skills in the JD you did not mention" in back  # JD gaps get their own line
    assert "kubernetes" in back.lower() and "terraform" in back.lower()
