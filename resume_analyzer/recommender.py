"""Optional semantic role matching with sentence embeddings.

Not installed by default (it pulls in PyTorch). Install `requirements-ml.txt`
to enable it. When the dependency is missing every function returns None and
the rest of the app works unchanged.
"""
from __future__ import annotations

from typing import Dict, Optional

from .skills import ROLES

_MODEL = None
_ROLE_VECS = None


def is_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


def _load():
    global _MODEL, _ROLE_VECS
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
        descriptions = [
            f"{role}. {p['description']} Skills: {', '.join(list(p['required']) + p['nice'])}." for role, p in ROLES.items()
        ]
        _ROLE_VECS = _MODEL.encode(descriptions, convert_to_tensor=True, normalize_embeddings=True)
    return _MODEL, _ROLE_VECS


def semantic_role_scores(resume_text: str) -> Optional[Dict[str, float]]:
    """Cosine similarity (0-1) between the resume and each role description, or None if unavailable."""
    if not is_available():
        return None
    from sentence_transformers import util

    model, role_vecs = _load()
    vec = model.encode(resume_text[:6000], convert_to_tensor=True, normalize_embeddings=True)
    sims = util.cos_sim(vec, role_vecs)[0].tolist()
    return dict(sorted(zip(ROLES.keys(), sims), key=lambda kv: -kv[1]))
