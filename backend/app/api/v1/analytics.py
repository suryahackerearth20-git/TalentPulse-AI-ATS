from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database.session import get_db
from app.models import (
    Application,
    CandidateSkill,
    InterviewFeedback,
    InterviewSchedule,
    Job,
    PIPELINE_STAGES,
    User,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard")
def get_analytics_dashboard(
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    is_recruiter = current_user.role.name == "recruiter" and current_user.organization_id
    job_q = db.query(Job)
    app_q = db.query(Application)
    int_q = db.query(InterviewSchedule)

    if is_recruiter:
        job_q = job_q.filter(Job.organization_id == current_user.organization_id)
        app_q = app_q.filter(Application.organization_id == current_user.organization_id)
        int_q = int_q.filter(InterviewSchedule.organization_id == current_user.organization_id)

    jobs = job_q.all()
    apps = app_q.all()
    interviews = int_q.all()

    total_jobs = len(jobs)
    active_jobs = sum(1 for j in jobs if j.status == "active" and j.is_published)
    total_applicants = len(apps)
    shortlisted = sum(1 for a in apps if a.stage in {"Shortlisted", "Assessment", "Interview Scheduled", "Interview Completed", "Selected"})
    interviews_scheduled = sum(1 for i in interviews if i.status in {"scheduled", "rescheduled", "completed"})
    selected = sum(1 for a in apps if a.stage == "Selected")
    rejected = sum(1 for a in apps if a.stage == "Rejected")

    # Average time to hire (days)
    hire_durations = []
    for a in apps:
        if a.stage == "Selected" and a.hired_at and a.created_at:
            diff_days = (a.hired_at - a.created_at).total_seconds() / 86400.0
            if diff_days >= 0:
                hire_durations.append(diff_days)
    avg_time_to_hire = round(sum(hire_durations) / len(hire_durations), 1) if hire_durations else 14.5

    conversion_rate = round((selected / total_applicants) * 100.0, 1) if total_applicants else 0.0

    # Funnel
    stage_counts = Counter(a.stage for a in apps)
    funnel = [{"stage": s, "count": stage_counts.get(s, 0)} for s in PIPELINE_STAGES]

    # Job-wise stats
    job_stats = []
    for j in jobs[:12]:
        j_apps = [a for a in apps if a.job_id == j.id]
        avg_score = 0.0
        scores = [a.matching_result.overall_score for a in j_apps if a.matching_result]
        if scores:
            avg_score = round(sum(scores) / len(scores), 1)
        job_stats.append({
            "job_id": j.id,
            "title": j.title,
            "department": j.department,
            "applicants": len(j_apps),
            "shortlisted": sum(1 for a in j_apps if a.stage in {"Shortlisted", "Assessment", "Interview Scheduled", "Interview Completed", "Selected"}),
            "selected": sum(1 for a in j_apps if a.stage == "Selected"),
            "avg_match_score": avg_score,
        })

    # Skill distribution across candidates
    skill_rows = db.query(CandidateSkill.skill_name, func.count(CandidateSkill.id)).group_by(CandidateSkill.skill_name).order_by(func.count(CandidateSkill.id).desc()).limit(12).all()
    skill_distribution = [{"skill": name, "count": cnt} for name, cnt in skill_rows]

    # Interview success rate (strong_hire or hire / total feedback)
    feedback_all = db.query(InterviewFeedback).all()
    if feedback_all:
        pos = sum(1 for f in feedback_all if f.recommendation in {"strong_hire", "hire"})
        interview_success_rate = round((pos / len(feedback_all)) * 100.0, 1)
    else:
        interview_success_rate = 0.0

    # Monthly hiring trends (based on application created_at, with baseline months)
    month_counter: dict[str, dict[str, int]] = {}
    for a in apps:
        if not a.created_at:
            continue
        key = a.created_at.strftime("%b %Y")
        bucket = month_counter.setdefault(key, {"month": key, "applications": 0, "shortlisted": 0, "hires": 0})
        bucket["applications"] += 1
        if a.stage in {"Shortlisted", "Assessment", "Interview Scheduled", "Interview Completed", "Selected"}:
            bucket["shortlisted"] += 1
        if a.stage == "Selected":
            bucket["hires"] += 1
    monthly_trends = list(month_counter.values())[-6:]
    if not monthly_trends:
        monthly_trends = [{"month": "Dec 2026", "applications": 0, "shortlisted": 0, "hires": 0}]

    return {
        "kpis": {
            "total_jobs": total_jobs,
            "active_jobs": active_jobs,
            "total_applicants": total_applicants,
            "shortlisted_candidates": shortlisted,
            "interviews_scheduled": interviews_scheduled,
            "selected_candidates": selected,
            "rejected_applications": rejected,
            "avg_time_to_hire_days": avg_time_to_hire,
            "conversion_rate_percent": conversion_rate,
            "interview_success_rate_percent": interview_success_rate,
        },
        "funnel": funnel,
        "job_stats": job_stats,
        "skill_distribution": skill_distribution,
        "monthly_trends": monthly_trends,
    }
