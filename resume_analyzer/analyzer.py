"""Explainable resume scoring.

The overall score is a weighted sum of five components, each with its own
reasons, so a user can see *why* they got a number and what to change:

    Role skill match   40%   weighted coverage of the target role's skills
    Structure          20%   key sections present
    Impact             25%   quantified results + strong action verbs
    Contact & links    10%   email, phone, LinkedIn, GitHub/portfolio
    Length             5%    word count and page count

It is a transparent heuristic, not a model trained on hiring outcomes, and it
says so in the UI and the README.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Optional, Set

from .schemas import AnalysisResult, JDMatch, ScoreComponent, Suggestion
from .skills import DEFAULT_ROLE, ROLES, find_skills, role_fit, skill_category

WEIGHTS = {"Role skill match": 0.40, "Structure": 0.20, "Impact": 0.25, "Contact & links": 0.10, "Length": 0.05}

SECTION_SYNONYMS = {
    "summary": ["summary", "professional summary", "objective", "career objective", "profile", "about me"],
    "experience": ["experience", "work experience", "professional experience", "employment", "internship", "internships", "work history"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "project work"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack"],
    "extras": ["certifications", "certificates", "achievements", "awards", "honors", "accomplishments", "publications", "leadership", "extracurricular"],
}

ACTION_VERBS = set("""
built developed designed implemented created led managed improved optimized optimised reduced increased automated
deployed architected launched delivered analyzed analysed engineered integrated migrated mentored collaborated
researched trained tested debugged refactored scaled streamlined generated achieved won secured organized organised
coordinated drove enhanced configured maintained established presented published contributed spearheaded resolved
extracted detected predicted visualized visualised processed parsed evaluated benchmarked containerized documented
fine-tuned crafted shipped owned initiated transformed simplified accelerated wrote compared authored prototyped modeled modelled tuned cleaned queried monitored supported planned reviewed tracked measured computed applied adopted taught introduced rebuilt rewrote simulated standardized unified validated verified
""".split())

BULLETS = "•●▪■◦·-–—*►➢"
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\d)\+?\d[\d\s().-]{8,16}\d(?!\d)")
LINKEDIN_RE = re.compile(r"linkedin\.com", re.I)
GITHUB_RE = re.compile(r"github\.com/[\w-]+", re.I)
URL_RE = re.compile(r"https?://|www\.|portfolio", re.I)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
METRIC_RE = re.compile(r"\d+(?:[.,]\d+)?\s?(?:%|x\b|k\b|m\b|\+)|\b\d{2,}\b|[$₹]\s?\d|\brs\.?\s?\d", re.I)

STOPWORDS = set("""
a an and are as at be by for from has have in is it its of on or that the this to with will you your our we they their
can should must may more most other such than then there these those into over per via also about across within
""".split())
GENERIC_JD_WORDS = set("""
experience work team ability skills skill strong good knowledge understanding excellent required preferred plus
responsibilities requirements role job company candidate looking join years year working etc including related
degree bachelor master computer science engineering ideal using use able etc new high highly well engineer engineers developer developers building build writing write develop software communication collaborate collaboration problem solving environment fast growing opportunity benefits salary location remote hybrid office
""".split())


def _lines(text: str) -> List[str]:
    return [l.strip() for l in text.splitlines() if l.strip()]


def _merge_bullet_lines(lines: List[str]) -> List[str]:
    """PDF extractors often put the bullet glyph on its own line; glue it to the next line."""
    out: List[str] = []
    skip_prefix = False
    for line in lines:
        if line in BULLETS or (len(line) == 1 and line in BULLETS):
            skip_prefix = True
            continue
        out.append(line.lstrip(BULLETS + " ").strip() if skip_prefix or line[0] in BULLETS else line)
        skip_prefix = False
    return out


def _heading_of(line: str) -> Optional[str]:
    clean = re.sub(r"[^a-z ]", "", line.lower()).strip()
    if not clean or len(clean) > 35:
        return None
    for section, names in SECTION_SYNONYMS.items():
        if clean in names:
            return section
    return None


def detect_sections(lines: List[str]) -> Set[str]:
    return {h for l in lines if (h := _heading_of(l))}


IMPACT_SECTIONS = {"experience", "projects", "extras"}


def _content_lines(lines: List[str]) -> List[str]:
    """Achievement-style lines: long lines inside Experience / Projects / Achievements.

    Falls back to every long line when the resume has no recognisable sections.
    """
    current, in_scope, anywhere = None, [], []
    for line in lines:
        heading = _heading_of(line)
        if heading:
            current = heading
            continue
        if len(line.split()) >= 6:
            anywhere.append(line)
            if current in IMPACT_SECTIONS:
                in_scope.append(line)
    return in_scope or anywhere


def _has_metric(line: str) -> bool:
    cleaned = YEAR_RE.sub("", EMAIL_RE.sub("", line))
    return bool(METRIC_RE.search(cleaned))


def _starts_with_action_verb(line: str) -> bool:
    first = re.sub(r"[^a-z-]", "", line.split()[0].lower()) if line.split() else ""
    return first in ACTION_VERBS


def _phone_found(text: str) -> bool:
    return any(10 <= len(re.sub(r"\D", "", m)) <= 13 for m in PHONE_RE.findall(text))


# ------------------------------------------------------------------ components
def _structure(sections: Set[str]) -> ScoreComponent:
    pts, details = 0, []
    for key, p, label in (("education", 25, "Education"), ("skills", 25, "Skills")):
        if key in sections:
            pts += p
        else:
            details.append(f"No {label} section found.")
    has_exp, has_proj = "experience" in sections, "projects" in sections
    work = 30 if (has_exp and has_proj) else 22 if (has_exp or has_proj) else 0
    pts += work
    if not (has_exp or has_proj):
        details.append("No Experience or Projects section found.")
    elif not (has_exp and has_proj):
        details.append("Only one of Experience / Projects is present; having both is stronger.")
    if "summary" in sections:
        pts += 10
    else:
        details.append("No Summary/Objective section.")
    if "extras" in sections:
        pts += 10
    else:
        details.append("No Certifications/Achievements section.")
    if not details:
        details.append("All key sections are present.")
    return ScoreComponent(name="Structure", score=pts, weight=WEIGHTS["Structure"], details=details)


def _impact(content: List[str]) -> tuple[ScoreComponent, dict]:
    n = len(content)
    if n == 0:
        comp = ScoreComponent(name="Impact", score=0, weight=WEIGHTS["Impact"],
                              details=["No bullet-style achievement lines were detected."])
        return comp, {"content_lines": 0, "metric_lines": 0, "verb_lines": 0}
    metric = sum(_has_metric(l) for l in content)
    verbs = sum(_starts_with_action_verb(l) for l in content)
    m_ratio, v_ratio = metric / n, verbs / n
    score = round(min(100, m_ratio / 0.4 * 100) * 0.6 + min(100, v_ratio / 0.6 * 100) * 0.4)
    details = [
        f"{metric} of {n} achievement lines include a number or metric ({round(m_ratio * 100)}%; aim for 40%+).",
        f"{verbs} of {n} lines start with a strong action verb ({round(v_ratio * 100)}%; aim for 60%+).",
    ]
    return (ScoreComponent(name="Impact", score=score, weight=WEIGHTS["Impact"], details=details),
            {"content_lines": n, "metric_lines": metric, "verb_lines": verbs})


def _contact(text: str) -> tuple[ScoreComponent, dict]:
    flags = {
        "email": bool(EMAIL_RE.search(text)),
        "phone": _phone_found(text),
        "linkedin": bool(LINKEDIN_RE.search(text)),
        "github_or_portfolio": bool(GITHUB_RE.search(text) or URL_RE.search(text)),
    }
    pts = {"email": 40, "phone": 25, "linkedin": 20, "github_or_portfolio": 15}
    score = sum(p for k, p in pts.items() if flags[k])
    names = {"email": "email", "phone": "phone number", "linkedin": "LinkedIn link", "github_or_portfolio": "GitHub or portfolio link"}
    missing = [names[k] for k, v in flags.items() if not v]
    details = [f"Missing: {', '.join(missing)}."] if missing else ["Email, phone, LinkedIn and GitHub/portfolio all present."]
    return ScoreComponent(name="Contact & links", score=score, weight=WEIGHTS["Contact & links"], details=details), flags


def _length(words: int, pages: Optional[int]) -> ScoreComponent:
    if 300 <= words <= 800:
        score, note = 100, f"{words} words is a good length."
    elif 200 <= words < 300 or 800 < words <= 1000:
        score, note = 70, f"{words} words is acceptable; 300 to 800 is ideal."
    else:
        score, note = 40, f"{words} words is {'too short' if words < 200 else 'too long'}; 300 to 800 is ideal."
    details = [note]
    if pages and pages > 2:
        score = max(0, score - 25)
        details.append(f"{pages} pages is long; keep it to 1 or 2.")
    return ScoreComponent(name="Length", score=score, weight=WEIGHTS["Length"], details=details)


# ------------------------------------------------------------------ JD matching
def _keywords(text: str) -> List[str]:
    words = re.findall(r"[a-z][a-z0-9+#.-]{2,}", text.lower())
    return [w.strip(".-") for w in words if w not in STOPWORDS and w not in GENERIC_JD_WORDS]


def match_job_description(resume_text: str, resume_skills: Set[str], jd_text: str, top_n: int = 25) -> JDMatch:
    jd_skills = set(find_skills(jd_text))
    matched = sorted(jd_skills & resume_skills)
    missing = sorted(jd_skills - resume_skills)
    skill_cov = round(100 * len(matched) / len(jd_skills)) if jd_skills else None

    resume_words = set(_keywords(resume_text))
    jd_counts = Counter(_keywords(jd_text))
    top = [w for w, _ in jd_counts.most_common(top_n)]
    covered = [w for w in top if w in resume_words]
    kw_cov = round(100 * len(covered) / len(top)) if top else 0
    missing_kw = [w for w in top if w not in resume_words and w not in {s for s in jd_skills}][:10]

    match = round(0.6 * skill_cov + 0.4 * kw_cov) if skill_cov is not None else kw_cov
    return JDMatch(match=match, skill_coverage=skill_cov, keyword_coverage=kw_cov,
                   matched_skills=matched, missing_skills=missing, missing_keywords=missing_kw)


# ------------------------------------------------------------------ main entry
def _label(score: int) -> str:
    return ("Excellent" if score >= 85 else "Strong" if score >= 70 else "Decent" if score >= 55
            else "Needs work" if score >= 40 else "Weak")


def analyze_text(resume_text: str, target_role: Optional[str] = None,
                 job_description: Optional[str] = None, pages: Optional[int] = None) -> AnalysisResult:
    if target_role is not None and target_role not in ROLES:
        raise ValueError(f"Unknown role '{target_role}'. Choose from: {', '.join(ROLES)}")

    lines = _merge_bullet_lines(_lines(resume_text))
    text = "\n".join(lines)
    words = len(text.split())
    skills = find_skills(text)
    found = set(skills)

    fits = sorted((role_fit(found, r) for r in ROLES), key=lambda f: -f["fit"])
    auto = target_role is None
    chosen = fits[0]["role"] if auto else target_role
    fit = next(f for f in fits if f["role"] == chosen)
    sections = detect_sections(lines)

    prof = ROLES[chosen]
    core_total, nice_total = len(prof["required"]), len(prof["nice"])
    core_hit, nice_hit = core_total - len(fit["missing_required"]), nice_total - len(fit["missing_nice"])
    skill_comp = ScoreComponent(
        name="Role skill match", score=fit["fit"], weight=WEIGHTS["Role skill match"],
        details=[f"{chosen}: {core_hit} of {core_total} core skills (80% of this score) and "
                 f"{nice_hit} of {nice_total} nice-to-have skills (20%)."]
                + ([f"Missing core skills: {', '.join(fit['missing_required'][:5])}."] if fit["missing_required"] else [])
                + ([f"Nice to have: {', '.join(fit['missing_nice'][:4])}."] if fit["missing_nice"] and not fit["missing_required"] else []))
    structure = _structure(sections)
    impact, impact_stats = _impact(_content_lines(lines))
    contact, contact_flags = _contact(text)
    length = _length(words, pages)
    components = [skill_comp, structure, impact, contact, length]
    overall = round(sum(c.score * c.weight for c in components))

    by_cat: Dict[str, List[str]] = {}
    for s in sorted(found, key=lambda s: (-skills[s], s)):
        by_cat.setdefault(skill_category(s), []).append(s)

    jd = match_job_description(text, found, job_description) if job_description and job_description.strip() else None

    strengths, suggestions = _feedback(fit, sections, impact_stats, contact_flags, words, len(found), jd)
    stats = {"words": words, "pages": pages, "skills_found": len(found), "sections_found": sorted(sections),
             "contact": contact_flags, **impact_stats}
    return AnalysisResult(
        overall_score=overall, label=_label(overall), target_role=chosen, auto_selected_role=auto,
        role_fit=fit, top_roles=fits[:3], components=components, skills_by_category=by_cat,
        strengths=strengths, suggestions=suggestions, jd_match=jd, stats=stats)


def _feedback(fit, sections, imp, contact, words, n_skills, jd):
    strengths: List[str] = []
    sug: List[Suggestion] = []
    S = lambda sev, text: sug.append(Suggestion(severity=sev, text=text))

    if fit["fit"] >= 70:
        strengths.append(f"Strong skill coverage for {fit['role']} ({fit['fit']}% role fit).")
    if fit["missing_required"]:
        top = ", ".join(fit["missing_required"][:3])
        S("high" if fit["fit"] < 50 else "medium",
          f"Core skills for {fit['role']} not found: {top}. Add them only if you have real evidence "
          "(a project, coursework or work), and name where you used them.")
    n = imp["content_lines"]
    if n:
        m_ratio = imp["metric_lines"] / n
        if m_ratio >= 0.4:
            strengths.append("Achievements are well quantified with numbers and metrics.")
        elif m_ratio < 0.2:
            S("high", f"Only {imp['metric_lines']} of {n} achievement lines contain a number. "
                      "Quantify impact, for example: 'Reduced API latency by 35%' or 'Handled 2,000 requests/min'.")
        else:
            S("medium", "Add numbers to more bullets (percentages, users, time saved, accuracy).")
        if imp["verb_lines"] / n >= 0.6:
            strengths.append("Bullets lead with strong action verbs.")
        elif imp["verb_lines"] / n < 0.3:
            S("medium", "Start bullets with action verbs such as Built, Designed, Optimized or Deployed.")
    else:
        S("high", "No bullet-style achievement lines detected. Describe what you did and the result in short bullets.")
    for key, label, sev in (("education", "Education", "high"), ("skills", "Skills", "high"),
                            ("summary", "Summary", "low"), ("extras", "Certifications/Achievements", "low")):
        if key not in sections:
            S(sev, f"Add a clearly titled {label} section so ATS parsers can find it.")
    if not ({"experience", "projects"} & sections):
        S("high", "Add an Experience or Projects section; recruiters look for proof of applied skills first.")
    if {"experience", "projects", "education", "skills"} <= sections:
        strengths.append("All core sections are present and clearly titled.")
    if not contact["email"]:
        S("high", "No email address detected.")
    if not contact["phone"]:
        S("medium", "No phone number detected.")
    if not contact["linkedin"]:
        S("medium", "Add your LinkedIn URL.")
    if not contact["github_or_portfolio"]:
        S("medium", "Add a GitHub or portfolio link so recruiters can see your work.")
    if contact["linkedin"] and contact["github_or_portfolio"]:
        strengths.append("LinkedIn and GitHub/portfolio links are included.")
    if words < 200:
        S("medium", "The resume is very short; expand projects and experience with measurable detail.")
    elif words > 1000:
        S("medium", "The resume is long; trim it to the most relevant 1 to 2 pages.")
    if n_skills >= 10:
        strengths.append(f"Broad toolkit: {n_skills} recognised skills.")
    if jd is not None:
        if jd.missing_skills:
            S("high" if jd.match < 50 else "medium",
              f"The job description mentions skills your resume lacks: {', '.join(jd.missing_skills[:6])}. "
              "Mention them if you have used them.")
        if jd.match >= 70:
            strengths.append(f"Strong match with the job description ({jd.match}%).")
    order = {"high": 0, "medium": 1, "low": 2}
    sug.sort(key=lambda s: order[s.severity])
    return strengths, sug
