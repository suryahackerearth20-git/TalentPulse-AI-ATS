import hashlib
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.resume_parser import extract_text_from_file, parse_resume_text
from app.ai.skills_taxonomy import normalize_skill
from app.core.config import settings
from app.models import Candidate, CandidateProfile, CandidateSkill, ParsedResumeData, Resume

MAGIC_HEADERS = {
    "pdf": b"%PDF",
    "docx": b"PK\x03\x04",
}


def sanitize_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^A-Za-z0-9._\-]", "_", base)[:180]


async def save_validated_resume_file(file: UploadFile) -> tuple[str, str, Path, str, int, str]:
    """Validate extension, size, and magic header bytes before storing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    safe_name = sanitize_filename(file.filename)
    ext = Path(safe_name).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions_set:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Only PDF and DOCX are allowed.",
        )

    content = await file.read()
    size = len(content)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if size > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    expected_magic = MAGIC_HEADERS.get(ext)
    if expected_magic and not content.startswith(expected_magic):
        raise HTTPException(
            status_code=400,
            detail=f"File content does not match a valid {ext.upper()} document header.",
        )

    sha256 = hashlib.sha256(content).hexdigest()
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    target_path = settings.upload_path / stored_name
    target_path.write_bytes(content)
    return safe_name, stored_name, target_path, ext, size, sha256


def process_resume_parsing(db: Session, resume_id: int) -> Optional[Resume]:
    resume = db.get(Resume, resume_id)
    if not resume:
        return None

    resume.parsing_status = "processing"
    resume.parsing_error = None
    db.commit()

    try:
        raw_text = extract_text_from_file(resume.file_path, resume.file_type)
        parsed_dict = parse_resume_text(raw_text)
        resume.raw_text = raw_text
        resume.parsing_status = "completed"

        existing = resume.parsed_data
        if existing:
            for k, v in parsed_dict.items():
                setattr(existing, k, v)
        else:
            existing = ParsedResumeData(resume_id=resume.id, **parsed_dict)
            db.add(existing)

        # Sync skills and profile metadata onto Candidate
        candidate = db.get(Candidate, resume.candidate_id)
        if candidate:
            if parsed_dict.get("phone") and not candidate.phone:
                candidate.phone = parsed_dict["phone"]
            if parsed_dict.get("location") and not candidate.location:
                candidate.location = parsed_dict["location"]

            profile = candidate.profile
            if not profile:
                profile = CandidateProfile(candidate_id=candidate.id)
                db.add(profile)
                db.flush()
            if parsed_dict.get("total_experience_years", 0) > (profile.total_experience_years or 0):
                profile.total_experience_years = parsed_dict["total_experience_years"]
            if parsed_dict.get("summary") and not profile.summary:
                profile.summary = parsed_dict["summary"]
            if parsed_dict.get("education_json") and not profile.highest_education:
                first_edu = parsed_dict["education_json"][0]
                profile.highest_education = first_edu.get("degree") or first_edu.get("raw", "")[:180]
            links = parsed_dict.get("links_json") or {}
            if links.get("linkedin") and not profile.linkedin_url:
                profile.linkedin_url = links["linkedin"]
            if links.get("github") and not profile.github_url:
                profile.github_url = links["github"]
            if links.get("portfolio") and not profile.portfolio_url:
                profile.portfolio_url = links["portfolio"]

            existing_skills = {cs.skill_name.lower() for cs in candidate.skills}
            for raw_skill in parsed_dict.get("technical_skills_json", []):
                canon, cat = normalize_skill(raw_skill)
                if canon.lower() not in existing_skills:
                    db.add(
                        CandidateSkill(
                            candidate_id=candidate.id,
                            skill_name=canon,
                            category=cat,
                            source="resume_parser",
                        )
                    )
                    existing_skills.add(canon.lower())

        db.commit()
        db.refresh(resume)
        return resume
    except Exception as exc:
        resume.parsing_status = "failed"
        resume.parsing_error = str(exc)
        db.commit()
        db.refresh(resume)
        return resume
