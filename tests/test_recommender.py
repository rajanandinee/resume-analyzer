"""The semantic module is optional: it must degrade gracefully and its ranking logic must work."""
import pytest

from resume_analyzer import recommender


def test_returns_none_when_dependency_missing(monkeypatch):
    monkeypatch.setattr(recommender, "is_available", lambda: False)
    assert recommender.semantic_role_scores("python developer") is None


@pytest.mark.skipif(not recommender.is_available(), reason="sentence-transformers not installed")
def test_semantic_ranking_with_real_model():
    scores = recommender.semantic_role_scores("Trained neural networks in PyTorch and deployed ML models with Docker")
    assert scores and list(scores.values()) == sorted(scores.values(), reverse=True)
    assert next(iter(scores)) in {"ML Engineer", "Data Scientist", "AI / LLM Engineer"}
