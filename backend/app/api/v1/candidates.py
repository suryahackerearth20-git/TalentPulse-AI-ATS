from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.ai.skills_taxonomy import normalize_skill
from app.api.deps import get_current_user, log_audit, require_roles
from app.database.session import get_db
from app.models import Candidate, CandidateProfile, CandidateSkill, MatchingResult, User

router = APIRouter(prefix="/candidates", tags=["Candidates"])


class CandidateProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    highest_education: Optional[str] = None
    current_company: Optional[str] = None
    current_title: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    expected_salary: Optional[str] = None
    notice_period: Optional[str] = None
    preferred_locations: Optional[str] = None
    skills: Optional[List[str]] = None
    consent_data_retention: Optional[bool] = None


class CandidateCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    skills: List[str] = []


def _serialize_candidate(cand: Candidate, include_details: bool = False) -> dict:
    p = cand.profile
    data = {
        "id": cand.id,
        "user_id": cand.user_id,
        "organization_id": cand.organization_id,
        "full_name": cand.full_name,
        "email": cand.email,
        "phone": cand.phone,
        "location": cand.location,
        "headline": cand.headline,
        "consent_data_retention": cand.consent_data_retention,
        "total_experience_years": p.total_experience_years if p else 0.0,
        "highest_education": p.highest_education if p else None,
        "current_company": p.current_company if p else None,
        "current_title": p.current_title if p else None,
        "skills": [{"name": s.skill_name, "category": s.category} for s in cand.skills],
        "resume_count": len(cand.resumes),
        "application_count": len(cand.applications),
        "created_at": cand.created_at.isoformat() if cand.created_at else None,
    }
    if include_details:
        data["profile"] = {
            "summary": p.summary if p else None,
            "total_experience_years": p.total_experience_years if p else 0.0,
            "highest_education": p.highest_education if p else None,
            "current_company": p.current_company if p else None,
            "current_title": p.current_title if p else None,
            "linkedin_url": p.linkedin_url if p else None,
            "github_url": p.github_url if p else None,
            "portfolio_url": p.portfolio_url if p else None,
            "expected_salary": p.expected_salary if p else None,
            "notice_period": p.notice_period if p else None,
            "preferred_locations": p.preferred_locations if p else None,
        }
        data["resumes"] = [
            {
                "id": r.id,
                "original_filename": r.original_filename,
                "file_type": r.file_type,
                "file_size_bytes": r.file_size_bytes,
                "parsing_status": r.parsing_status,
                "parsed_data": {
                    "candidate_name": r.parsed_data.candidate_name,
                    "email": r.parsed_data.email,
                    "phone": r.parsed_data.phone,
                    "location": r.parsed_data.location,
                    "summary": r.parsed_data.summary,
                    "total_experience_years": r.parsed_data.total_experience_years,
                    "education_json": r.parsed_data.education_json,
                    "experience_json": r.parsed_data.experience_json,
                    "technical_skills_json": r.parsed_data.technical_skills_json,
                    "programming_languages_json": r.parsed_data.programming_languages_json,
                    "frameworks_tools_json": r.parsed_data.frameworks_tools_json,
                    "certifications_json": r.parsed_data.certifications_json,
                    "projects_json": r.parsed_data.projects_json,
                    "achievements_json": r.parsed_data.achievements_json,
                    "links_json": r.parsed_data.links_json,
                    "confidence_score": r.parsed_data.confidence_score,
                    "is_reviewed_by_human": r.parsed_data.is_reviewed_by_human,
                } if r.parsed_data else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in sorted(cand.resumes, key=lambda x: x.created_at, reverse=True)
        ]
        data["applications"] = [
            {
                "id": a.id,
                "job_id": a.job_id,
                "job_title": a.job.title if a.job else "",
                "stage": a.stage,
                "is_withdrawn": a.is_withdrawn,
                "match_score": a.matching_result.overall_score if a.matching_result else None,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in cand.applications
        ]
    return data


@router.get("/me")
def get_my_candidate_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = current_user.candidate
    if not cand:
        cand = Candidate(
            user_id=current_user.id,
            organization_id=current_user.organization_id,
            full_name=current_user.full_name,
            email=current_user.email,
            phone=current_user.phone,
        )
        db.add(cand)
        db.flush()
        db.add(CandidateProfile(candidate_id=cand.id))
        db.commit()
        db.refresh(cand)
    return _serialize_candidate(cand, include_details=True)


@router.patch("/me")
def update_my_candidate_profile(
    payload: CandidateProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
    _apply_candidate_update(db, cand, payload)
    db.commit()
    db.refresh(cand)
    return _serialize_candidate(cand, include_details=True)


def _apply_candidate_update(db: Session, cand: Candidate, payload: CandidateProfileUpdate) -> None:
    for f in ["full_name", "phone", "location", "headline", "consent_data_retention"]:
        val = getattr(payload, f)
        if val is not None:
            setattr(cand, f, val)
    profile = cand.profile
    if not profile:
        profile = CandidateProfile(candidate_id=cand.id)
        db.add(profile)
        db.flush()
    for f in [
        "summary", "total_experience_years", "highest_education",
        "current_company", "current_title", "linkedin_url", "github_url",
        "portfolio_url", "expected_salary", "notice_period", "preferred_locations",
    ]:
        val = getattr(payload, f)
        if val is not None:
            setattr(profile, f, val)
    if payload.skills is not None:
        db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cand.id).delete()
        seen = set()
        for s in payload.skills:
            canon, cat = normalize_skill(s)
            if canon and canon.lower() not in seen:
                db.add(CandidateSkill(candidate_id=cand.id, skill_name=canon, category=cat, source="manual"))
                seen.add(canon.lower())


@router.get("")
def list_candidates(
    q: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    query = db.query(Candidate)
    if current_user.role.name == "recruiter" and current_user.organization_id:
        query = query.filter(
            or_(
                Candidate.organization_id == current_user.organization_id,
                Candidate.organization_id.is_(None),
            )
        )
    if q:
        like_q = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Candidate.full_name.ilike(like_q),
                Candidate.email.ilike(like_q),
                Candidate.headline.ilike(like_q),
            )
        )
    if skill:
        query = query.join(CandidateSkill).filter(CandidateSkill.skill_name.ilike(f"%{skill.strip()}%"))
    candidates = query.order_by(Candidate.created_at.desc()).distinct().all()
    return [_serialize_candidate(c) for c in candidates]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_candidate(
    payload: CandidateCreate,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    cand = Candidate(
        organization_id=current_user.organization_id,
        full_name=payload.full_name.strip(),
        email=payload.email.lower(),
        phone=payload.phone,
        location=payload.location,
        headline=payload.headline,
    )
    db.add(cand)
    db.flush()
    db.add(CandidateProfile(candidate_id=cand.id))
    seen = set()
    for s in payload.skills:
        canon, cat = normalize_skill(s)
        if canon and canon.lower() not in seen:
            db.add(CandidateSkill(candidate_id=cand.id, skill_name=canon, category=cat, source="manual"))
            seen.add(canon.lower())
    db.commit()
    db.refresh(cand)
    return _serialize_candidate(cand, include_details=True)


@router.get("/{candidate_id}")
def get_candidate(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    if current_user.role.name == "candidate" and cand.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return _serialize_candidate(cand, include_details=True)


@router.patch("/{candidate_id}")
def update_candidate(
    candidate_id: int,
    payload: CandidateProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    if current_user.role.name == "candidate" and cand.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    _apply_candidate_update(db, cand, payload)
    db.commit()
    db.refresh(cand)
    return _serialize_candidate(cand, include_details=True)


@router.delete("/{candidate_id}")
def delete_candidate(
    candidate_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    if current_user.role.name == "candidate" and cand.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    db.query(MatchingResult).filter(MatchingResult.candidate_id == cand.id).delete()
    db.delete(cand)
    log_audit(db, action="candidate_data_deleted", resource_type="candidate", resource_id=candidate_id, user=current_user, request=request)
    db.commit()
    return {"message": "Candidate and associated data permanently deleted."}
