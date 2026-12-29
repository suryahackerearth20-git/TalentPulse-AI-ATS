from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, log_audit, require_roles
from app.database.session import get_db
from app.models import Application, InterviewFeedback, InterviewSchedule, Interviewer, User
from app.services.notification_service import create_notification

router = APIRouter(prefix="/interviews", tags=["Interview Scheduling"])


class InterviewerInput(BaseModel):
    name: str
    email: str
    role_title: Optional[str] = "Interviewer"


class InterviewCreate(BaseModel):
    application_id: int
    title: str
    interview_type: str = "Technical"
    mode: str = "online"  # online | offline
    scheduled_at: datetime
    duration_minutes: int = 60
    meeting_link_or_location: Optional[str] = None
    instructions: Optional[str] = None
    interviewers: List[InterviewerInput] = Field(default_factory=list)


class InterviewUpdate(BaseModel):
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    mode: Optional[str] = None
    meeting_link_or_location: Optional[str] = None
    instructions: Optional[str] = None
    status: Optional[str] = None  # scheduled | rescheduled | completed | cancelled


class FeedbackCreate(BaseModel):
    technical_score: float = Field(ge=1.0, le=5.0)
    communication_score: float = Field(ge=1.0, le=5.0)
    problem_solving_score: float = Field(ge=1.0, le=5.0)
    culture_fit_score: float = Field(ge=1.0, le=5.0)
    recommendation: str  # strong_hire | hire | hold | no_hire
    strengths: Optional[str] = None
    concerns: Optional[str] = None
    comments: Optional[str] = None


def _serialize_interview(i: InterviewSchedule) -> dict:
    app = i.application
    return {
        "id": i.id,
        "application_id": i.application_id,
        "job_id": app.job_id if app else None,
        "job_title": app.job.title if (app and app.job) else "",
        "candidate_id": app.candidate_id if app else None,
        "candidate_name": app.candidate.full_name if (app and app.candidate) else "",
        "candidate_email": app.candidate.email if (app and app.candidate) else "",
        "title": i.title,
        "interview_type": i.interview_type,
        "mode": i.mode,
        "scheduled_at": i.scheduled_at.isoformat() if i.scheduled_at else None,
        "duration_minutes": i.duration_minutes,
        "meeting_link_or_location": i.meeting_link_or_location,
        "instructions": i.instructions,
        "status": i.status,
        "reminder_sent": i.reminder_sent,
        "google_calendar_event_id": i.google_calendar_event_id,
        "interviewers": [
            {"id": p.id, "name": p.name, "email": p.email, "role_title": p.role_title}
            for p in i.interviewers
        ],
        "feedback_entries": [
            {
                "id": f.id,
                "interviewer_name": f.interviewer_name,
                "technical_score": f.technical_score,
                "communication_score": f.communication_score,
                "problem_solving_score": f.problem_solving_score,
                "culture_fit_score": f.culture_fit_score,
                "overall_rating": f.overall_rating,
                "recommendation": f.recommendation,
                "strengths": f.strengths,
                "concerns": f.concerns,
                "comments": f.comments,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in i.feedback_entries
        ],
        "created_at": i.created_at.isoformat() if i.created_at else None,
    }


@router.get("")
def list_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role.name if current_user.role else "candidate"
    query = db.query(InterviewSchedule)
    if role == "candidate":
        if not current_user.candidate:
            return []
        query = query.join(Application).filter(Application.candidate_id == current_user.candidate.id)
    elif role == "recruiter" and current_user.organization_id:
        query = query.filter(InterviewSchedule.organization_id == current_user.organization_id)
    items = query.order_by(InterviewSchedule.scheduled_at.asc()).all()
    return [_serialize_interview(i) for i in items]


@router.post("", status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: InterviewCreate,
    request: Request,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    app = db.get(Application, payload.application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    interview = InterviewSchedule(
        organization_id=app.organization_id,
        application_id=app.id,
        title=payload.title.strip(),
        interview_type=payload.interview_type,
        mode=payload.mode,
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        meeting_link_or_location=payload.meeting_link_or_location,
        instructions=payload.instructions,
        status="scheduled",
        created_by_user_id=current_user.id,
    )
    db.add(interview)
    db.flush()

    for person in payload.interviewers:
        db.add(
            Interviewer(
                interview_id=interview.id,
                name=person.name,
                email=person.email,
                role_title=person.role_title,
            )
        )

    if app.stage in {"Applied", "Resume Screening", "Shortlisted", "Assessment"}:
        app.stage = "Interview Scheduled"

    if app.candidate and app.candidate.user_id:
        create_notification(
            db,
            user_id=app.candidate.user_id,
            organization_id=app.organization_id,
            title="Interview Scheduled",
            message=f"'{payload.title}' scheduled for {payload.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}.",
            category="interview",
            link="/candidate",
        )

    log_audit(db, action="interview_scheduled", resource_type="interview", resource_id=interview.id, user=current_user, request=request)
    db.commit()
    db.refresh(interview)
    return _serialize_interview(interview)


@router.patch("/{interview_id}")
def update_interview(
    interview_id: int,
    payload: InterviewUpdate,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    interview = db.get(InterviewSchedule, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(interview, field, val)
    if payload.status == "completed" and interview.application:
        interview.application.stage = "Interview Completed"
    db.commit()
    db.refresh(interview)
    return _serialize_interview(interview)


@router.post("/{interview_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    interview_id: int,
    payload: FeedbackCreate,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    interview = db.get(InterviewSchedule, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if payload.recommendation not in {"strong_hire", "hire", "hold", "no_hire"}:
        raise HTTPException(status_code=400, detail="Invalid recommendation value.")

    overall = round(
        (payload.technical_score + payload.communication_score + payload.problem_solving_score + payload.culture_fit_score) / 4.0,
        2,
    )
    fb = InterviewFeedback(
        interview_id=interview.id,
        submitted_by_user_id=current_user.id,
        interviewer_name=current_user.full_name,
        technical_score=payload.technical_score,
        communication_score=payload.communication_score,
        problem_solving_score=payload.problem_solving_score,
        culture_fit_score=payload.culture_fit_score,
        overall_rating=overall,
        recommendation=payload.recommendation,
        strengths=payload.strengths,
        concerns=payload.concerns,
        comments=payload.comments,
    )
    db.add(fb)
    interview.status = "completed"
    if interview.application and interview.application.stage == "Interview Scheduled":
        interview.application.stage = "Interview Completed"
    db.commit()
    db.refresh(fb)
    return {
        "id": fb.id,
        "overall_rating": fb.overall_rating,
        "recommendation": fb.recommendation,
        "interviewer_name": fb.interviewer_name,
    }
