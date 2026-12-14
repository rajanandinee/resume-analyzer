import pytest
from fastapi.testclient import TestClient

from resume_analyzer.api import app

client = TestClient(app)


def _post(path, pdf, **data):
    return client.post(path, files={"file": ("resume.pdf", pdf, "application/pdf")}, data=data)


def test_health_and_roles():
    assert client.get("/health").json()["status"] == "ok"
    roles = client.get("/roles").json()["roles"]
    assert "Backend Developer" in roles and len(roles) >= 8


def test_analyze_returns_full_result(sample_pdf):
    r = _post("/analyze", sample_pdf, target_role="Backend Developer")
    assert r.status_code == 200
    body = r.json()
    assert body["target_role"] == "Backend Developer" and 0 <= body["overall_score"] <= 100
    assert {c["name"] for c in body["components"]} == {"Role skill match", "Structure", "Impact", "Contact & links", "Length"}
    assert body["jd_match"] is None


def test_analyze_without_role_auto_selects(sample_pdf):
    body = _post("/analyze", sample_pdf).json()
    assert body["auto_selected_role"] is True


def test_analyze_with_job_description(sample_pdf):
    body = _post("/analyze", sample_pdf, job_description="Need Python, Kubernetes and Terraform skills").json()
    assert "kubernetes" in body["jd_match"]["missing_skills"]


def test_report_endpoint_returns_pdf(sample_pdf):
    r = _post("/report", sample_pdf, target_role="Data Scientist")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")


def test_unknown_role_is_422(sample_pdf):
    r = _post("/analyze", sample_pdf, target_role="Astronaut")
    assert r.status_code == 422 and "Choose from" in r.json()["detail"]


def test_non_pdf_is_400():
    r = client.post("/analyze", files={"file": ("resume.txt", b"just some text", "text/plain")})
    assert r.status_code == 400


def test_oversized_upload_is_413():
    big = b"%PDF-1.4\n" + b"0" * (5 * 1024 * 1024 + 10)
    assert _post("/analyze", big).status_code == 413


def test_missing_file_is_422():
    assert client.post("/analyze").status_code == 422


def test_api_key_enforced_only_when_configured(sample_pdf, monkeypatch):
    monkeypatch.setenv("API_KEY", "s3cret")
    assert _post("/analyze", sample_pdf).status_code == 401
    ok = client.post("/analyze", headers={"X-API-Key": "s3cret"},
                     files={"file": ("r.pdf", sample_pdf, "application/pdf")})
    assert ok.status_code == 200
    assert client.get("/health").status_code == 200  # health stays public
    monkeypatch.delenv("API_KEY")
    assert _post("/analyze", sample_pdf).status_code == 200
