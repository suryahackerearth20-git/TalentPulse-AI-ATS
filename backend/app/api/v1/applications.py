from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, log_audit, require_roles
from app.core.ws_manager import ws_manager
from app.database.session import get_db
from app.models import Application, Candidate, CandidateProfile, Job, PIPELINE_STAGES, RecruiterNote, Resume, User
from app.services.matching_service import compute_and_save_match
from app.services.notification_service import create_notification

router = APIRouter(prefix="/applications", tags=["Applications & Pipeline"])


class ApplyRequest(BaseModel):
    job_id: int
    resume_id: Optional[int] = None
    cover_letter: Optional[str] = None


class StageUpdateRequest(BaseModel):
    stage: str
    rejection_reason: Optional[str] = None
    recruiter_override_decision: Optional[str] = None
    recruiter_override_reason: Optional[str] = None


class NoteCreateRequest(BaseModel):
    content: str


def _serialize_application(a: Application) -> dict:
    mr = a.matching_result
    return {
        "id": a.id,
        "organization_id": a.organization_id,
        "job_id": a.job_id,
        "job_title": a.job.title if a.job else "",
        "job_department": a.job.department if a.job else "",
        "candidate_id": a.candidate_id,
        "candidate_name": a.candidate.full_name if a.candidate else "",
        "candidate_email": a.candidate.email if a.candidate else "",
        "candidate_headline": a.candidate.headline if a.candidate else "",
        "candidate_experience_years": a.candidate.profile.total_experience_years if (a.candidate and a.candidate.profile) else 0.0,
        "candidate_skills": [s.skill_name for s in a.candidate.skills[:8]] if a.candidate else [],
        "resume_id": a.resume_id,
        "stage": a.stage,
        "cover_letter": a.cover_letter,
        "rejection_reason": a.rejection_reason,
        "stage_history": a.stage_history_json or [],
        "recruiter_override_decision": a.recruiter_override_decision,
        "recruiter_override_reason": a.recruiter_override_reason,
        "is_withdrawn": a.is_withdrawn,
        "match_score": mr.overall_score if mr else None,
        "matched_skills": mr.matched_skills_json if mr else [],
        "missing_required_skills": mr.missing_required_skills_json if mr else [],
        "notes": [
            {
                "id": n.id,
                "author_name": n.author_name,
                "content": n.content,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in sorted(a.notes, key=lambda x: x.created_at, reverse=True)
        ],
        "interview_count": len(a.interviews),
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
    }


@router.get("/stages")
def get_pipeline_stages():
    return PIPELINE_STAGES


@router.get("")
def list_applications(
    job_id: Optional[int] = Query(default=None),
    stage: Optional[str] = Query(default=None),
    include_withdrawn: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role.name if current_user.role else "candidate"
    query = db.query(Application)

    if role == "candidate":
        if not current_user.candidate:
            return []
        query = query.filter(Application.candidate_id == current_user.candidate.id)
    elif role == "recruiter" and current_user.organization_id:
        query = query.filter(Application.organization_id == current_user.organization_id)

    if job_id is not None:
        query = query.filter(Application.job_id == job_id)
    if stage:
        query = query.filter(Application.stage == stage)
    if not include_withdrawn and role != "candidate":
        query = query.filter(Application.is_withdrawn.is_(False))

    apps = query.order_by(Application.updated_at.desc()).all()
    return [_serialize_application(a) for a in apps]


@router.post("", status_code=status.HTTP_201_CREATED)
async def apply_for_job(
    payload: ApplyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(Job, payload.job_id)
    if not job or not job.is_published or job.status != "active":
        raise HTTPException(status_code=404, detail="Job posting is not open for applications.")

    cand = current_user.candidate
    if not cand:
        cand = Candidate(
            user_id=current_user.id,
            organization_id=job.organization_id,
            full_name=current_user.full_name,
            email=current_user.email,
            phone=current_user.phone,
        )
        db.add(cand)
        db.flush()
        db.add(CandidateProfile(candidate_id=cand.id))

    existing = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_id == cand.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="You have already applied for this job.")

    resume_id = payload.resume_id
    if not resume_id:
        latest = (
            db.query(Resume)
            .filter(Resume.candidate_id == cand.id)
            .order_by(Resume.created_at.desc())
            .first()
        )
        resume_id = latest.id if latest else None

    now_iso = datetime.now(timezone.utc).isoformat()
    app = Application(
        organization_id=job.organization_id,
        job_id=job.id,
        candidate_id=cand.id,
        resume_id=resume_id,
        stage="Applied",
        cover_letter=payload.cover_letter,
        stage_history_json=[{"stage": "Applied", "at": now_iso, "by": current_user.full_name}],
    )
    db.add(app)
    db.flush()

    # Automatically compute explainable AI match score on application
    compute_and_save_match(db, job=job, candidate=cand, application=app)

    create_notification(
        db,
        user_id=current_user.id,
        organization_id=job.organization_id,
        title="Application Submitted",
        message=f"Your application for '{job.title}' has been received.",
        category="application",
        link="/candidate",
    )
    log_audit(db, action="application_submitted", resource_type="application", resource_id=app.id, user=current_user, request=request)
    db.commit()
    db.refresh(app)

    await ws_manager.broadcast_to_org(
        job.organization_id,
        "pipeline_updated",
        {"application_id": app.id, "job_id": job.id, "stage": app.stage},
    )
    return _serialize_application(app)


@router.patch("/{application_id}/stage")
async def update_application_stage(
    application_id: int,
    payload: StageUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    if current_user.role.name == "recruiter" and app.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Cross-organization access denied.")
    if payload.stage not in PIPELINE_STAGES:
        raise HTTPException(status_code=400, detail=f"Invalid stage. Must be one of: {PIPELINE_STAGES}")

    old_stage = app.stage
    app.stage = payload.stage
    if payload.stage == "Rejected" and payload.rejection_reason:
        app.rejection_reason = payload.rejection_reason
    if payload.stage == "Selected":
        app.hired_at = datetime.now(timezone.utc)
    if payload.recruiter_override_decision is not None:
        app.recruiter_override_decision = payload.recruiter_override_decision
    if payload.recruiter_override_reason is not None:
        app.recruiter_override_reason = payload.recruiter_override_reason

    history = list(app.stage_history_json or [])
    history.append({
        "stage": payload.stage,
        "from_stage": old_stage,
        "at": datetime.now(timezone.utc).isoformat(),
        "by": current_user.full_name,
        "note": payload.rejection_reason or payload.recruiter_override_reason or "",
    })
    app.stage_history_json = history

    if app.candidate and app.candidate.user_id:
        create_notification(
            db,
            user_id=app.candidate.user_id,
            organization_id=app.organization_id,
            title=f"Application Update: {payload.stage}",
            message=f"Your application for '{app.job.title}' moved to {payload.stage}.",
            category="application",
            link="/candidate",
        )

    log_audit(
        db,
        action="application_stage_changed",
        resource_type="application",
        resource_id=app.id,
        user=current_user,
        details={"from": old_stage, "to": payload.stage},
        request=request,
    )
    db.commit()
    db.refresh(app)

    await ws_manager.broadcast_to_org(
        app.organization_id,
        "pipeline_updated",
        {"application_id": app.id, "job_id": app.job_id, "stage": app.stage},
    )
    return _serialize_application(app)


@router.post("/{application_id}/withdraw")
def withdraw_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    if current_user.role.name == "candidate" and (not current_user.candidate or app.candidate_id != current_user.candidate.id):
        raise HTTPException(status_code=403, detail="Access denied.")
    app.is_withdrawn = True
    history = list(app.stage_history_json or [])
    history.append({"stage": "Withdrawn", "at": datetime.now(timezone.utc).isoformat(), "by": current_user.full_name})
    app.stage_history_json = history
    db.commit()
    return {"message": "Application withdrawn successfully."}


@router.post("/{application_id}/notes", status_code=status.HTTP_201_CREATED)
def add_recruiter_note(
    application_id: int,
    payload: NoteCreateRequest,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    note = RecruiterNote(
        application_id=app.id,
        author_user_id=current_user.id,
        author_name=current_user.full_name,
        content=payload.content.strip(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {
        "id": note.id,
        "author_name": note.author_name,
        "content": note.content,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }
