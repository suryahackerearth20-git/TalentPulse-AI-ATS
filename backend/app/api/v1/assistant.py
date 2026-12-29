from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.assistant import (
    compare_candidates,
    generate_interview_questions,
    summarize_candidate_profile,
    summarize_interview_feedback,
)
from app.api.deps import require_roles
from app.database.session import get_db
from app.models import Candidate, InterviewFeedback, InterviewSchedule, Job, MatchingResult, Resume, User

router = APIRouter(prefix="/assistant", tags=["AI Recruitment Assistant"])


class CompareRequest(BaseModel):
    job_id: int
    candidate_ids: List[int]


@router.get("/candidate/{candidate_id}/summary")
def candidate_summary(
    candidate_id: int,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    cand = db.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    latest = db.query(Resume).filter(Resume.candidate_id == cand.id).order_by(Resume.created_at.desc()).first()
    parsed = latest.parsed_data if latest else None
    skills = [s.skill_name for s in cand.skills]
    return summarize_candidate_profile(
        candidate_name=cand.full_name,
        headline=cand.headline,
        summary=(parsed.summary if parsed else None) or (cand.profile.summary if cand.profile else None),
        skills=skills,
        experience_years=cand.profile.total_experience_years if cand.profile else 0.0,
        experience=list(parsed.experience_json) if (parsed and parsed.experience_json) else [],
        education=list(parsed.education_json) if (parsed and parsed.education_json) else [],
        projects=list(parsed.projects_json) if (parsed and parsed.projects_json) else [],
    )


@router.get("/job/{job_id}/candidate/{candidate_id}/questions")
def interview_questions(
    job_id: int,
    candidate_id: int,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    cand = db.get(Candidate, candidate_id)
    if not job or not cand:
        raise HTTPException(status_code=404, detail="Job or candidate not found.")
    mr = (
        db.query(MatchingResult)
        .filter(MatchingResult.job_id == job.id, MatchingResult.candidate_id == cand.id)
        .first()
    )
    latest = db.query(Resume).filter(Resume.candidate_id == cand.id).order_by(Resume.created_at.desc()).first()
    parsed = latest.parsed_data if latest else None
    return generate_interview_questions(
        job_title=job.title,
        required_skills=[s.skill_name for s in job.skills if s.is_required],
        missing_skills=list(mr.missing_required_skills_json) if mr else [],
        matched_skills=list(mr.matched_skills_json) if mr else [s.skill_name for s in cand.skills],
        projects=list(parsed.projects_json) if (parsed and parsed.projects_json) else [],
    )


@router.get("/interview/{interview_id}/feedback-summary")
def feedback_summary(
    interview_id: int,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    interview = db.get(InterviewSchedule, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    entries = [
        {
            "interviewer_name": f.interviewer_name,
            "technical_score": f.technical_score,
            "communication_score": f.communication_score,
            "problem_solving_score": f.problem_solving_score,
            "culture_fit_score": f.culture_fit_score,
            "overall_rating": f.overall_rating,
            "recommendation": f.recommendation,
            "strengths": f.strengths,
            "concerns": f.concerns,
        }
        for f in interview.feedback_entries
    ]
    return summarize_interview_feedback(entries)


@router.post("/compare")
def compare(
    payload: CompareRequest,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    items = []
    for cid in payload.candidate_ids:
        cand = db.get(Candidate, cid)
        if not cand:
            continue
        mr = db.query(MatchingResult).filter(MatchingResult.job_id == job.id, MatchingResult.candidate_id == cid).first()
        items.append({
            "candidate_id": cand.id,
            "candidate_name": cand.full_name,
            "experience_years": cand.profile.total_experience_years if cand.profile else 0.0,
            "overall_score": mr.overall_score if mr else 0.0,
            "skill_score": mr.skill_score if mr else 0.0,
            "semantic_score": mr.semantic_score if mr else 0.0,
            "matched_skills": mr.matched_skills_json if mr else [],
            "missing_required_skills": mr.missing_required_skills_json if mr else [],
        })
    return compare_candidates(items)
