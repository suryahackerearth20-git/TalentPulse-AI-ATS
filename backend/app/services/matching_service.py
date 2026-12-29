from typing import Optional

from sqlalchemy.orm import Session

from app.ai.matcher import compute_match_result
from app.models import Application, Candidate, Job, MatchingResult, Resume


def compute_and_save_match(
    db: Session,
    *,
    job: Job,
    candidate: Candidate,
    application: Optional[Application] = None,
) -> MatchingResult:
    required_skills = [s.skill_name for s in job.skills if s.is_required]
    preferred_skills = [s.skill_name for s in job.skills if not s.is_required]

    latest_resume = (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    parsed = latest_resume.parsed_data if (latest_resume and latest_resume.parsed_data) else None

    cand_skills = list({cs.skill_name for cs in candidate.skills})
    if parsed:
        for sk in (parsed.technical_skills_json or []):
            if sk not in cand_skills:
                cand_skills.append(sk)

    profile = candidate.profile
    exp_years = max(
        float(profile.total_experience_years if profile else 0.0),
        float(parsed.total_experience_years if parsed else 0.0),
    )

    education_entries = list(parsed.education_json) if (parsed and parsed.education_json) else []
    if not education_entries and profile and profile.highest_education:
        education_entries = [{"raw": profile.highest_education, "degree": profile.highest_education}]

    result_data = compute_match_result(
        job_title=job.title,
        job_description=f"{job.description}\n{job.responsibilities or ''}",
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        min_experience_years=float(job.min_experience_years or 0.0),
        education_requirement=job.education_requirement,
        candidate_skills=cand_skills,
        candidate_experience_years=exp_years,
        candidate_education=education_entries,
        candidate_experience=list(parsed.experience_json) if (parsed and parsed.experience_json) else [],
        candidate_projects=list(parsed.projects_json) if (parsed and parsed.projects_json) else [],
        candidate_summary=(parsed.summary if parsed else None) or (profile.summary if profile else None),
        resume_raw_text=latest_resume.raw_text if latest_resume else None,
    )

    existing = (
        db.query(MatchingResult)
        .filter(MatchingResult.job_id == job.id, MatchingResult.candidate_id == candidate.id)
        .first()
    )
    if existing:
        for k, v in result_data.items():
            setattr(existing, k, v)
        if application and not existing.application_id:
            existing.application_id = application.id
        db.commit()
        db.refresh(existing)
        return existing

    match = MatchingResult(
        application_id=application.id if application else None,
        job_id=job.id,
        candidate_id=candidate.id,
        **result_data,
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return match
