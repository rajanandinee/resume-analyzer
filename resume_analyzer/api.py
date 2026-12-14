"""FastAPI service.  Run:  uvicorn resume_analyzer.api:app --reload

Resumes are processed in memory and never stored. Set API_KEY to require an
`X-API-Key` header, and ALLOWED_ORIGINS (comma separated) to restrict CORS.
"""
from __future__ import annotations

import os
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.security import APIKeyHeader

from . import __version__
from .analyzer import analyze_text
from .extractor import ResumeParseError, extract_pdf
from .report import generate_report
from .schemas import AnalysisResult
from .skills import ROLES, role_names

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

app = FastAPI(
    title="Resume Analyzer API",
    version=__version__,
    description="Explainable, ATS-style resume scoring: role fit, structure, impact, contact info and job-description match.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def require_key(key: Optional[str] = Depends(_key_header)) -> None:
    expected = os.getenv("API_KEY")
    if expected and key != expected:
        raise HTTPException(status_code=401, detail="Missing or invalid API key.")


async def _analyze(file: UploadFile, target_role: Optional[str], job_description: Optional[str]) -> AnalysisResult:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (limit 5 MB).")
    role = target_role or None
    if role is not None and role not in ROLES:
        raise HTTPException(status_code=422, detail=f"Unknown role. Choose from: {', '.join(role_names())}")
    try:
        extraction = extract_pdf(data)
    except ResumeParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return analyze_text(extraction.text, role, job_description, pages=extraction.pages)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/roles")
def roles() -> dict:
    return {"roles": role_names()}


@app.post("/analyze", response_model=AnalysisResult, dependencies=[Depends(require_key)])
async def analyze(
    file: UploadFile = File(..., description="Resume as a text-based PDF"),
    target_role: Optional[str] = Form(None, description="One of GET /roles; omit to auto-select the best fit"),
    job_description: Optional[str] = Form(None, description="Optional job description text to match against"),
) -> AnalysisResult:
    return await _analyze(file, target_role, job_description)


@app.post("/report", dependencies=[Depends(require_key)])
async def report(
    file: UploadFile = File(...),
    target_role: Optional[str] = Form(None),
    job_description: Optional[str] = Form(None),
) -> Response:
    result = await _analyze(file, target_role, job_description)
    return Response(
        content=generate_report(result),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="resume_report.pdf"'},
    )
