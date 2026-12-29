from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database.session import get_db
from app.models import Application, Candidate, Job, MatchingResult, User
from app.services.matching_service import compute_and_save_match

router = APIRouter(prefix="/matching", tags=["AI Candidate Matching & Ranking"])


def _serialize_match(mr: MatchingResult) -> dict:
    cand = mr.job  # unused
    return {
        "id": mr.id,
        "application_id": mr.application_id,
        "job_id": mr.job_id,
        "candidate_id": mr.candidate_id,
        "overall_score": mr.overall_score,
        "semantic_score": mr.semantic_score,
        "skill_score": mr.skill_score,
        "experience_score": mr.experience_score,
        "education_score": mr.education_score,
        "project_score": mr.project_score,
        "matched_skills": mr.matched_skills_json,
        "missing_required_skills": mr.missing_required_skills_json,
        "matched_preferred_skills": mr.matched_preferred_skills_json,
        "relevant_experience": mr.relevant_experience_json,
        "relevant_projects": mr.relevant_projects_json,
        "education_match_detail": mr.education_match_detail,
        "explanation": mr.explanation,
        "engine_used": mr.engine_used,
        "fairness_notice": mr.fairness_notice,
        "updated_at": mr.updated_at.isoformat() if mr.updated_at else None,
    }


@router.post("/job/{job_id}/candidate/{candidate_id}")
def score_candidate_for_job(
    job_id: int,
    candidate_id: int,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    cand = db.get(Candidate, candidate_id)
    if not job or not cand:
        raise HTTPException(status_code=404, detail="Job or candidate not found.")
    app = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_id == cand.id)
        .first()
    )
    mr = compute_and_save_match(db, job=job, candidate=cand, application=app)
    out = _serialize_match(mr)
    out["candidate_name"] = cand.full_name
    out["candidate_email"] = cand.email
    out["candidate_headline"] = cand.headline
    out["candidate_experience_years"] = cand.profile.total_experience_years if cand.profile else 0.0
    out["stage"] = app.stage if app else None
    return out


@router.post("/job/{job_id}/rank-all")
def rank_all_candidates_for_job(
    job_id: int,
    include_talent_pool: bool = False,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if current_user.role.name == "recruiter" and job.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Cross-organization access denied.")

    apps = db.query(Application).filter(Application.job_id == job.id, Application.is_withdrawn.is_(False)).all()
    app_by_cand = {a.candidate_id: a for a in apps}

    if include_talent_pool:
        candidates = db.query(Candidate).all()
    else:
        candidates = [a.candidate for a in apps if a.candidate]

    results = []
    for cand in candidates:
        mr = compute_and_save_match(db, job=job, candidate=cand, application=app_by_cand.get(cand.id))
        item = _serialize_match(mr)
        item["candidate_name"] = cand.full_name
        item["candidate_email"] = cand.email
        item["candidate_headline"] = cand.headline
        item["candidate_experience_years"] = cand.profile.total_experience_years if cand.profile else 0.0
        item["stage"] = app_by_cand[cand.id].stage if cand.id in app_by_cand else "Talent Pool"
        results.append(item)

    results.sort(key=lambda x: x["overall_score"], reverse=True)
    return {
        "job_id": job.id,
        "job_title": job.title,
        "total_ranked": len(results),
        "rankings": results,
    }


@router.get("/job/{job_id}")
def get_job_rankings(
    job_id: int,
    current_user: User = Depends(require_roles("recruiter", "super_admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    rows = (
        db.query(MatchingResult)
        .filter(MatchingResult.job_id == job.id)
        .order_by(MatchingResult.overall_score.desc())
        .all()
    )
    rankings = []
    for mr in rows:
        cand = db.get(Candidate, mr.candidate_id)
        if not cand:
            continue
        item = _serialize_match(mr)
        item["candidate_name"] = cand.full_name
        item["candidate_email"] = cand.email
        item["candidate_headline"] = cand.headline
        item["candidate_experience_years"] = cand.profile.total_experience_years if cand.profile else 0.0
        item["stage"] = mr.application.stage if mr.application else "Talent Pool"
        item["override_decision"] = mr.application.recruiter_override_decision if mr.application else None
        rankings.append(item)

    return {
        "job_id": job.id,
        "job_title": job.title,
        "total_ranked": len(rankings),
        "rankings": rankings,
    }
