"""Resume Analyzer: explainable, ATS-style resume scoring."""

__version__ = "2.0.0"

from .analyzer import analyze_text  # noqa: E402,F401
from .extractor import extract_pdf, ResumeParseError  # noqa: E402,F401
