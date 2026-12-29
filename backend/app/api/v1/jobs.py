from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user, log_audit, require_roles
from app.database.session import get_db
from app.models import Application, Job, JobSkill, User

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class JobSkillInput(BaseModel):
    skill_name: str
    is_required: bool = True
    weight: float = 1.0


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    department: Optional[str] = "Engineering"
    description: str = Field(min_length=10)
    responsibilities: Optional[str] = None
    min_experience_years: float = 0.0
    max_experience_years: Optional[float] = None
    education_requirement: Optional[str] = None
    employment_type: str = "Full-time"
    location: str = "Remote"
    salary_range: Optional[str] = None
    status: str = "active"
    is_published: bool = True
    application_deadline: Optional[datetime] = None
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)


class JobUpdate(BaseModel):
    title: Optional[str] = None
    department: Optional[str] = None
    description: Optional[str] = None
    responsibilities: Optional[str] = None
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    education_requirement: Optional[str] = None
    employment_type: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    status: Optional[str] = None
    is_published: Optional[bool] = None
    application_deadline: Optional[datetime] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None


def _serialize_job(job: Job, db: Session) -> dict:
    app_count = db.query(func.count(Application.id)).filter(Application.job_id == job.id).scalar() or 0
    return {
        "id": job.id,
        "organization_id": job.organization_id,
        "organization_name": job.organization.name if job.organization else None,
        "recruiter_id": job.recruiter_id,
        "title": job.title,
        "department": job.department,
        "description": job.description,
        "responsibilities": job.responsibilities,
        "min_experience_years": job.min_experience_years,
        "max_experience_years": job.max_experience_years,
        "education_requirement": job.education_requirement,
        "employment_type": job.employment_type,
        "location": job.location,
        "salary_range": job.salary_range,
        "status": job.status,
        "is_published": job.is_published,
        "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
        "required_skills": [s.skill_name for s in job.skills if s.is_required],
        "preferred_skills": [s.skill_name for s in job.skills if not s.is_required],
        "applicant_count": app_count,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


@router.get("")
def list_jobs(
    q: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    location: Optional[str] = Query(default=None),
    employment_type: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Job)

    role = current_user.role.name if (current_user and current_user.role) else "public"
    if role in {"public", "candidate"}:
        query = query.filter(Job.is_published.is_(True), Job.status == "active")
    elif role == "recruiter" and current_user and current_user.organization_id:
        query = query.filter(Job.organization_id == current_user.organization_id)

    if q:
        like_q = f"%{q.strip()}%"
        query = query.filter(or_(Job.title.ilike(like_q), Job.description.ilike(like_q), Job.department.ilike(like_q)))
    if status_filter:
        query = query.filter(Job.status == status_filter)
    if location:
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))
    if employment_type:
        query = query.filter(Job.employment_type == employment_type)
    if department:
        query = query.filter(Job.department.ilike(f"%{department.strip()}%"))

    jobs = query.order_by(Job.created_at.desc()).all()
    return [_serialize_job(j, db) for j in jobs]


@router.get("/{job_id}")
def get_job(
    job_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job posting not found.")
    role = current_user.role.name if (current_user and current_user.role) else "public"
    if role in {"public", "candidate"} and (not job.is_published or job.status != "active"):
        raise HTTPException(status_code=404, detail="Job posting is not currently available.")
    return _serialize_job(job, db)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    request: Request,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=400, detail="User is not linked to an organization.")

    job = Job(
        organization_id=current_user.organization_id,
        recruiter_id=current_user.recruiter.id if current_user.recruiter else None,
        title=payload.title.strip(),
        department=payload.department,
        description=payload.description.strip(),
        responsibilities=payload.responsibilities,
        min_experience_years=payload.min_experience_years,
        max_experience_years=payload.max_experience_years,
        education_requirement=payload.education_requirement,
        employment_type=payload.employment_type,
        location=payload.location,
        salary_range=payload.salary_range,
        status=payload.status,
        is_published=payload.is_published,
        application_deadline=payload.application_deadline,
    )
    db.add(job)
    db.flush()

    seen = set()
    for sk in payload.required_skills:
        clean = sk.strip()
        if clean and clean.lower() not in seen:
            db.add(JobSkill(job_id=job.id, skill_name=clean, is_required=True, weight=1.5))
            seen.add(clean.lower())
    for sk in payload.preferred_skills:
        clean = sk.strip()
        if clean and clean.lower() not in seen:
            db.add(JobSkill(job_id=job.id, skill_name=clean, is_required=False, weight=1.0))
            seen.add(clean.lower())

    log_audit(db, action="job_created", resource_type="job", resource_id=job.id, user=current_user, request=request)
    db.commit()
    db.refresh(job)
    return _serialize_job(job, db)


@router.patch("/{job_id}")
def update_job(
    job_id: int,
    payload: JobUpdate,
    request: Request,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if current_user.role.name == "recruiter" and job.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Cross-organization access denied.")

    for field in [
        "title", "department", "description", "responsibilities",
        "min_experience_years", "max_experience_years", "education_requirement",
        "employment_type", "location", "salary_range", "status", "is_published",
        "application_deadline",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(job, field, val)

    if payload.required_skills is not None or payload.preferred_skills is not None:
        req = payload.required_skills if payload.required_skills is not None else [s.skill_name for s in job.skills if s.is_required]
        pref = payload.preferred_skills if payload.preferred_skills is not None else [s.skill_name for s in job.skills if not s.is_required]
        db.query(JobSkill).filter(JobSkill.job_id == job.id).delete()
        seen = set()
        for sk in req:
            clean = sk.strip()
            if clean and clean.lower() not in seen:
                db.add(JobSkill(job_id=job.id, skill_name=clean, is_required=True, weight=1.5))
                seen.add(clean.lower())
        for sk in pref:
            clean = sk.strip()
            if clean and clean.lower() not in seen:
                db.add(JobSkill(job_id=job.id, skill_name=clean, is_required=False, weight=1.0))
                seen.add(clean.lower())

    log_audit(db, action="job_updated", resource_type="job", resource_id=job.id, user=current_user, request=request)
    db.commit()
    db.refresh(job)
    return _serialize_job(job, db)


@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    request: Request,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if current_user.role.name == "recruiter" and job.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Cross-organization access denied.")
    db.delete(job)
    log_audit(db, action="job_deleted", resource_type="job", resource_id=job_id, user=current_user, request=request)
    db.commit()
    return {"message": "Job deleted successfully."}
