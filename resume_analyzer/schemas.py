"""Typed result objects (used by the library, the API and the UI)."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel


class ScoreComponent(BaseModel):
    name: str
    score: int          # 0-100
    weight: float       # share of the overall score
    details: List[str]  # human-readable reasons


class RoleFit(BaseModel):
    role: str
    fit: int            # 0-100
    matched: List[str]
    missing_required: List[str]
    missing_nice: List[str]


class Suggestion(BaseModel):
    severity: Literal["high", "medium", "low"]
    text: str


class JDMatch(BaseModel):
    match: int                     # 0-100
    skill_coverage: Optional[int]  # None when the JD names no known skills
    keyword_coverage: int
    matched_skills: List[str]
    missing_skills: List[str]
    missing_keywords: List[str]


class AnalysisResult(BaseModel):
    overall_score: int
    label: str
    target_role: str
    auto_selected_role: bool
    role_fit: RoleFit
    top_roles: List[RoleFit]
    components: List[ScoreComponent]
    skills_by_category: Dict[str, List[str]]
    strengths: List[str]
    suggestions: List[Suggestion]
    jd_match: Optional[JDMatch] = None
    stats: Dict[str, Any]
