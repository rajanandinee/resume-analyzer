# 📄 Resume Analyzer

**Explainable, ATS-style resume scoring.** Upload a PDF resume and see *why* it scores the way it does: role fit, structure, impact, contact details, and a gap analysis against any job description. Built with Python, FastAPI and Streamlit.

[![CI](https://github.com/rajanandinee/resume-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/rajanandinee/resume-analyzer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

<!-- After you deploy (see "Deploy" below), uncomment this line and put in your real URL:
**🔗 Live demo: https://YOUR-APP-NAME.streamlit.app**
-->

![Resume Analyzer results](docs/screenshot-overview.png)

## Why this exists

Most "resume checkers" return a single mystery number. This one shows its work: every point traces back to a rule you can read in [`resume_analyzer/analyzer.py`](resume_analyzer/analyzer.py), and every suggestion tells you what to change. Resumes are processed **in memory and never stored**.

## Features

| | |
|---|---|
| 🎯 **Role fit** | Weighted coverage of the skills 9 roles ask for (Backend, Frontend, Full Stack, Data Scientist, Data Analyst, ML Engineer, AI/LLM Engineer, DevOps, Software Engineer). Auto-selects the best fit or scores against the role you choose. |
| 🧩 **Explainable score** | Five transparent components with reasons: skill match, structure, impact, contact & links, length. |
| 📈 **Impact detection** | Finds quantified achievements and action-verb bullets, the things recruiters scan for first. |
| 📝 **Job-description match** | Paste a posting to see matched skills, missing skills and the frequent keywords your resume lacks. |
| 🔎 **Accurate skill matching** | 68 skills with aliases and word boundaries: `git` ≠ "digital", `Node.js` ≠ JavaScript, `ML` = machine learning. |
| 📥 **PDF report** | Downloadable summary of the analysis. |
| 🔌 **REST API** | FastAPI with OpenAPI docs at `/docs`, optional API-key auth, upload limits, clear error codes. |
| 🧠 **Optional semantic mode** | Sentence-embedding role similarity (`requirements-ml.txt`), off by default to keep installs light. |

| Skills & role fit | Job-description match |
|---|---|
| ![Skills](docs/screenshot-skills.png) | ![Job match](docs/screenshot-jobmatch.png) |

## How the score works

```
Overall = 40% Role skill match + 25% Impact + 20% Structure + 10% Contact & links + 5% Length
```

| Component | What is measured |
|---|---|
| **Role skill match** (40%) | Weighted share of the role's core skills found (80%) plus nice-to-have skills (20%). |
| **Impact** (25%) | Share of achievement bullets with a number or metric (target 40%+) and share starting with an action verb (target 60%+). Years and emails are ignored. |
| **Structure** (20%) | Education, Skills, Experience and/or Projects, Summary, Certifications/Achievements. |
| **Contact & links** (10%) | Email, phone, LinkedIn, GitHub or portfolio. |
| **Length** (5%) | 300 to 800 words is ideal; over 2 pages is penalised. |

> **This is a transparent heuristic, not a hiring decision.** It is not trained on hiring outcomes, and real ATS products differ. Treat it as a checklist for catching common weaknesses.

## Architecture

```mermaid
flowchart LR
    A["PDF upload"] --> B["extractor (PyMuPDF, in memory)"]
    B --> C["skills (taxonomy + aliases)"]
    C --> D["analyzer (5 scored components)"]
    J["Job description (optional)"] --> D
    D --> E["typed result (Pydantic)"]
    E --> F["Streamlit UI"]
    E --> G["FastAPI /analyze"]
    E --> H["PDF report"]
```

## Quick start

```bash
git clone https://github.com/rajanandinee/resume-analyzer.git
cd resume-analyzer
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run streamlit_app.py                          # web UI at http://localhost:8501
uvicorn resume_analyzer.api:app --reload                # API docs at http://localhost:8000/docs
```

No resume handy? Tick **"Try the sample resume"** in the sidebar (it is fictional).

### Use the API

```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@samples/sample_resume.pdf" \
  -F "target_role=Backend Developer"
```

```json
{
  "overall_score": 82,
  "label": "Strong",
  "target_role": "Backend Developer",
  "components": [
    {"name": "Role skill match", "score": 86, "weight": 0.4},
    {"name": "Structure", "score": 90, "weight": 0.2},
    {"name": "Impact", "score": 71, "weight": 0.25},
    {"name": "Contact & links", "score": 80, "weight": 0.1},
    {"name": "Length", "score": 70, "weight": 0.05}
  ],
  "suggestions": [
    {"severity": "medium", "text": "Add numbers to more bullets (percentages, users, time saved, accuracy)."},
    {"severity": "medium", "text": "Add your LinkedIn URL."}
  ]
}
```

Other endpoints: `GET /roles`, `GET /health`, `POST /report` (returns a PDF). Set `API_KEY` to require an `X-API-Key` header and `ALLOWED_ORIGINS` to restrict CORS.

### Docker

```bash
docker build -t resume-analyzer .
docker run -p 8000:8000 resume-analyzer                 # API
docker run -p 8501:8501 resume-analyzer streamlit run streamlit_app.py --server.address 0.0.0.0   # UI
```

### Deploy (free)

Push to GitHub, then on [share.streamlit.io](https://share.streamlit.io) choose this repository and `streamlit_app.py` as the entry point.

## Project structure

```
resume_analyzer/
  skills.py       skill taxonomy (aliases, categories) and role profiles
  extractor.py    in-memory PDF text extraction with clear error messages
  analyzer.py     scoring engine, feedback rules, job-description matching
  schemas.py      typed result models (Pydantic)
  report.py       PDF report (fpdf2)
  recommender.py  optional embedding-based role similarity
  api.py          FastAPI service
streamlit_app.py  web UI
tests/            35 tests (core logic, API, optional module)
samples/          fictional sample resume
.github/workflows/ci.yml   tests on Python 3.10, 3.11, 3.12
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest -q
```

Tests cover skill matching edge cases, scoring behaviour (for example, adding metrics must raise the impact score while everything else stays equal), job-description matching, PDF parsing errors, the PDF report content, and the API (upload limits, validation, API-key auth).

## What I improved from v1

This started as a prototype. The rewrite fixed real problems I found when reviewing it:

- **Broken `/upload` endpoint:** it called the analyzer without its required argument and passed bytes where a file object was expected.
- **Wrong PDF report:** it read a `missing_skills` key that did not exist, so it always said "No missing skills detected".
- **Substring matching:** `"git" in text` matched "digital". Replaced with word-boundary matching and aliases.
- **Security smells:** removed an unused `auth.py` with a hardcoded secret and demo password; added optional env-based API-key auth and fixed the invalid wildcard-CORS-with-credentials combination.
- **Heavy, duplicated code:** merged two PDF extractors and two role maps; moved PyTorch-based embeddings behind an optional extra.
- **Made-up numbers:** removed the salary estimator, which had no data behind it.
- **Added:** explainable scoring, job-description matching, tests, CI, Docker and documentation.

## Limitations and roadmap

- Works on **text-based PDFs**; scanned images need OCR (not included).
- The skill taxonomy and role weights are hand-written and tech-focused; they are easy to edit in `skills.py`.
- English-language resumes only.
- Roadmap: DOCX support, OCR fallback, more role profiles, and a calibration study comparing scores with recruiter feedback.

## Author

**Rajanandinee Rout**. [GitHub](https://github.com/rajanandinee)

Licensed under the MIT License.
