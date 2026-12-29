"""Comprehensive automated test suite for TalentPulse AI ATS."""

import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import fitz  # PyMuPDF
import pytest
from docx import Document
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.main import app  # noqa: E402

client = TestClient(app)


def _login(email: str, password: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"Login failed for {email}: {r.text}"
    return r.json()


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 60), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_health_check():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_auth_login_invalid_and_valid():
    bad = client.post("/api/v1/auth/login", json={"email": "admin@talentpulse.ai", "password": "wrong"})
    assert bad.status_code == 401

    good = _login("recruiter@novatech.ai", "Recruiter@123")
    assert good["user"]["role"] == "recruiter"
    me = client.get("/api/v1/auth/me", headers=_headers(good["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "recruiter@novatech.ai"


def test_rbac_enforcement():
    cand = _login("candidate@example.com", "Candidate@123")
    h = _headers(cand["access_token"])

    assert client.get("/api/v1/admin/overview", headers=h).status_code == 403
    assert client.get("/api/v1/analytics/dashboard", headers=h).status_code == 403
    assert client.post(
        "/api/v1/jobs",
        headers=h,
        json={"title": "Unauthorized Job", "description": "Should fail with 403"},
    ).status_code == 403

    admin = _login("admin@talentpulse.ai", "Admin@123")
    ov = client.get("/api/v1/admin/overview", headers=_headers(admin["access_token"]))
    assert ov.status_code == 200
    assert ov.json()["total_organizations"] >= 1


def test_register_new_candidate_and_invalid_role():
    unique_email = f"pytest.{uuid.uuid4().hex[:8]}@example.com"
    bad_role = client.post(
        "/api/v1/auth/register",
        json={"email": unique_email, "password": "Password123", "full_name": "Test User", "role": "super_admin"},
    )
    assert bad_role.status_code == 400

    ok = client.post(
        "/api/v1/auth/register",
        json={"email": unique_email, "password": "Password123", "full_name": "Test Candidate", "role": "candidate"},
    )
    assert ok.status_code == 201
    assert ok.json()["user"]["role"] == "candidate"


def test_resume_upload_pdf_and_docx_and_malformed_rejection():
    rec = _login("recruiter@novatech.ai", "Recruiter@123")
    h = _headers(rec["access_token"])

    # Invalid file extension
    bad_ext = client.post(
        "/api/v1/resumes/upload",
        headers=h,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Fake PDF magic header
    bad_pdf = client.post(
        "/api/v1/resumes/upload",
        headers=h,
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    # Valid PDF resume
    pdf_text = (
        "Siddharth Verma\n"
        "siddharth.verma@example.com | +91 9876543210\n"
        "Bengaluru, India\n\n"
        "EXPERIENCE\n"
        "Senior Python Engineer | Acme AI (2021 - Present)\n"
        "- Built FastAPI, PostgreSQL, Redis, Docker, NLP pipelines with 5 years experience\n\n"
        "EDUCATION\n"
        "B.Tech in Computer Science, IIT Bombay, 2020\n\n"
        "SKILLS\n"
        "Python, FastAPI, PostgreSQL, Docker, NLP, PyTorch, React, TypeScript, Kubernetes\n\n"
        "PROJECTS\n"
        "AI Resume Ranker - Semantic matching using Sentence Transformers and Scikit-learn\n"
    )
    pdf_bytes = _make_pdf_bytes(pdf_text)
    r_pdf = client.post(
        "/api/v1/resumes/upload",
        headers=h,
        files={"file": ("siddharth_verma.pdf", pdf_bytes, "application/pdf")},
    )
    assert r_pdf.status_code == 201, r_pdf.text
    pd = r_pdf.json()["parsed_data"]
    assert r_pdf.json()["parsing_status"] == "completed"
    assert "Python" in pd["technical_skills_json"]
    assert "FastAPI" in pd["technical_skills_json"]
    assert "NLP" in pd["technical_skills_json"]
    assert pd["email"] == "siddharth.verma@example.com"
    assert pd["total_experience_years"] >= 4.0

    # Clean up uploaded resume & candidate
    cand_id = r_pdf.json()["candidate_id"]
    client.delete(f"/api/v1/resumes/{r_pdf.json()['id']}", headers=h)
    client.delete(f"/api/v1/candidates/{cand_id}", headers=h)

    # Valid DOCX resume
    docx_bytes = _make_docx_bytes([
        "Kavya Menon",
        "kavya.menon@example.com | +91 9123456789",
        "SKILLS",
        "React, TypeScript, Tailwind CSS, Node.js, PostgreSQL, Git",
        "EXPERIENCE",
        "Frontend Developer | PixelCraft (2022 - 2025)",
        "EDUCATION",
        "Bachelor of Engineering in IT, 2022",
    ])
    r_docx = client.post(
        "/api/v1/resumes/upload",
        headers=h,
        files={"file": ("kavya_menon.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert r_docx.status_code == 201, r_docx.text
    assert r_docx.json()["parsing_status"] == "completed"
    assert "React" in r_docx.json()["parsed_data"]["technical_skills_json"]
    assert "TypeScript" in r_docx.json()["parsed_data"]["technical_skills_json"]
    cand_id2 = r_docx.json()["candidate_id"]
    client.delete(f"/api/v1/resumes/{r_docx.json()['id']}", headers=h)
    client.delete(f"/api/v1/candidates/{cand_id2}", headers=h)


def test_job_crud_matching_pipeline_interview_assistant_analytics():
    rec = _login("recruiter@novatech.ai", "Recruiter@123")
    h = _headers(rec["access_token"])

    # Create job
    j_res = client.post(
        "/api/v1/jobs",
        headers=h,
        json={
            "title": "Pytest AI Backend Engineer",
            "department": "Engineering",
            "description": "Build FastAPI services with NLP, PostgreSQL, Docker, and Redis.",
            "min_experience_years": 2.0,
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "preferred_skills": ["NLP", "Redis"],
            "location": "Remote",
            "employment_type": "Full-time",
            "is_published": True,
        },
    )
    assert j_res.status_code == 201
    job_id = j_res.json()["id"]

    # Rank talent pool
    rank = client.post(f"/api/v1/matching/job/{job_id}/rank-all?include_talent_pool=true", headers=h)
    assert rank.status_code == 200
    assert rank.json()["total_ranked"] >= 1
    top = rank.json()["rankings"][0]
    assert 0 <= top["overall_score"] <= 100
    assert "explanation" in top

    # AI Assistant summary & questions
    cand_id = top["candidate_id"]
    summ = client.get(f"/api/v1/assistant/candidate/{cand_id}/summary", headers=h)
    assert summ.status_code == 200
    assert "executive_summary" in summ.json()

    qs = client.get(f"/api/v1/assistant/job/{job_id}/candidate/{cand_id}/questions", headers=h)
    assert qs.status_code == 200
    assert len(qs.json()["technical_questions"]) >= 1

    # Analytics
    an = client.get("/api/v1/analytics/dashboard", headers=h)
    assert an.status_code == 200
    assert an.json()["kpis"]["total_jobs"] >= 1
    assert len(an.json()["funnel"]) == 8

    # Cleanup test job
    del_res = client.delete(f"/api/v1/jobs/{job_id}", headers=h)
    assert del_res.status_code == 200
