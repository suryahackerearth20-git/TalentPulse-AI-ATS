from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.skills_taxonomy import normalize_skill
from app.api.deps import get_current_user, log_audit
from app.database.session import get_db
from app.models import Candidate, CandidateProfile, CandidateSkill, ParsedResumeData, Resume, User
from app.services.resume_service import process_resume_parsing, save_validated_resume_file

router = APIRouter(prefix="/resumes", tags=["Resumes & AI Parsing"])


class ParsedResumeCorrection(BaseModel):
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    technical_skills_json: Optional[list] = None
    programming_languages_json: Optional[list] = None
    frameworks_tools_json: Optional[list] = None
    education_json: Optional[list] = None
    experience_json: Optional[list] = None
    projects_json: Optional[list] = None
    certifications_json: Optional[list] = None
    achievements_json: Optional[list] = None


def _serialize_resume(r: Resume) -> dict:
    p = r.parsed_data
    return {
        "id": r.id,
        "candidate_id": r.candidate_id,
        "candidate_name": r.candidate.full_name if r.candidate else None,
        "original_filename": r.original_filename,
        "file_type": r.file_type,
        "file_size_bytes": r.file_size_bytes,
        "parsing_status": r.parsing_status,
        "parsing_error": r.parsing_error,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "parsed_data": {
            "candidate_name": p.candidate_name,
            "email": p.email,
            "phone": p.phone,
            "location": p.location,
            "summary": p.summary,
            "total_experience_years": p.total_experience_years,
            "education_json": p.education_json,
            "experience_json": p.experience_json,
            "technical_skills_json": p.technical_skills_json,
            "programming_languages_json": p.programming_languages_json,
            "frameworks_tools_json": p.frameworks_tools_json,
            "certifications_json": p.certifications_json,
            "projects_json": p.projects_json,
            "achievements_json": p.achievements_json,
            "links_json": p.links_json,
            "confidence_score": p.confidence_score,
            "is_reviewed_by_human": p.is_reviewed_by_human,
        } if p else None,
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    candidate_id: Optional[int] = Form(default=None),
    candidate_name: Optional[str] = Form(default=None),
    candidate_email: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    safe_name, stored_name, target_path, ext, size, sha256 = await save_validated_resume_file(file)

    cand: Optional[Candidate] = None
    role = current_user.role.name if current_user.role else "candidate"
    if role == "candidate":
        cand = current_user.candidate
        if not cand:
            cand = Candidate(
                user_id=current_user.id,
                organization_id=current_user.organization_id,
                full_name=current_user.full_name,
                email=current_user.email,
            )
            db.add(cand)
            db.flush()
            db.add(CandidateProfile(candidate_id=cand.id))
    else:
        if candidate_id:
            cand = db.get(Candidate, candidate_id)
            if not cand:
                raise HTTPException(status_code=404, detail="Candidate not found.")
        else:
            fallback_name = (candidate_name or Path(safe_name).stem.replace("_", " ").replace("-", " ")).strip() or "New Candidate"
            fallback_email = (candidate_email or f"parsed.{stored_name[:8]}@candidate.local").lower()
            cand = Candidate(
                organization_id=current_user.organization_id,
                full_name=fallback_name,
                email=fallback_email,
            )
            db.add(cand)
            db.flush()
            db.add(CandidateProfile(candidate_id=cand.id))

    resume = Resume(
        candidate_id=cand.id,
        organization_id=current_user.organization_id or cand.organization_id,
        original_filename=safe_name,
        stored_filename=stored_name,
        file_path=str(target_path),
        file_type=ext,
        file_size_bytes=size,
        sha256_hash=sha256,
        parsing_status="pending",
        uploaded_by_user_id=current_user.id,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    # Parse immediately via PyMuPDF / python-docx + NLP extractor
    parsed_resume = process_resume_parsing(db, resume.id)

    # If recruiter uploaded a fresh anonymous resume, enrich candidate name/email from parsed data
    if role != "candidate" and not candidate_id and parsed_resume and parsed_resume.parsed_data:
        pd = parsed_resume.parsed_data
        if pd.candidate_name and not candidate_name:
            cand.full_name = pd.candidate_name
        if pd.email and not candidate_email:
            cand.email = pd.email
        db.commit()
        db.refresh(parsed_resume)

    log_audit(
        db,
        action="resume_uploaded_and_parsed",
        resource_type="resume",
        resource_id=resume.id,
        user=current_user,
        details={"filename": safe_name, "status": parsed_resume.parsing_status if parsed_resume else "failed"},
        request=request,
    )
    db.commit()
    return _serialize_resume(parsed_resume or resume)


@router.get("")
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role.name if current_user.role else "candidate"
    query = db.query(Resume)
    if role == "candidate":
        if not current_user.candidate:
            return []
        query = query.filter(Resume.candidate_id == current_user.candidate.id)
    elif role == "recruiter" and current_user.organization_id:
        query = query.filter(Resume.organization_id == current_user.organization_id)
    resumes = query.order_by(Resume.created_at.desc()).all()
    return [_serialize_resume(r) for r in resumes]


@router.get("/{resume_id}")
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.get(Resume, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if current_user.role.name == "candidate" and (not current_user.candidate or r.candidate_id != current_user.candidate.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    return _serialize_resume(r)


@router.patch("/{resume_id}/parsed")
def correct_parsed_resume(
    resume_id: int,
    payload: ParsedResumeCorrection,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.get(Resume, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if current_user.role.name == "candidate" and (not current_user.candidate or r.candidate_id != current_user.candidate.id):
        raise HTTPException(status_code=403, detail="Access denied.")

    parsed = r.parsed_data
    if not parsed:
        parsed = ParsedResumeData(resume_id=r.id)
        db.add(parsed)
        db.flush()

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(parsed, field, val)
    parsed.is_reviewed_by_human = True

    if payload.technical_skills_json is not None:
        cand = db.get(Candidate, r.candidate_id)
        if cand:
            existing = {s.skill_name.lower() for s in cand.skills}
            for sk in payload.technical_skills_json:
                canon, cat = normalize_skill(str(sk))
                if canon and canon.lower() not in existing:
                    db.add(CandidateSkill(candidate_id=cand.id, skill_name=canon, category=cat, source="human_review"))
                    existing.add(canon.lower())

    db.commit()
    db.refresh(r)
    return _serialize_resume(r)


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.get(Resume, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if current_user.role.name == "candidate" and (not current_user.candidate or r.candidate_id != current_user.candidate.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    path = Path(r.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored resume file missing on disk.")
    return FileResponse(path=str(path), filename=r.original_filename)


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.get(Resume, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if current_user.role.name == "candidate" and (not current_user.candidate or r.candidate_id != current_user.candidate.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    path = Path(r.file_path)
    if path.exists():
        path.unlink(missing_ok=True)
    db.delete(r)
    db.commit()
    return {"message": "Resume deleted successfully."}
