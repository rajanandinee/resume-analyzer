import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def sample_pdf() -> bytes:
    path = ROOT / "samples" / "sample_resume.pdf"
    if not path.exists():
        from scripts.make_sample_resume import build
        build(path)
    return path.read_bytes()
