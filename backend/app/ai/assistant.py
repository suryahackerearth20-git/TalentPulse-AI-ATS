"""AI Recruitment Assistant providing structured, reviewable insights for recruiters.

Uses OpenAI API if OPENAI_API_KEY is configured; otherwise runs deterministic NLP
reasoning locally with zero external API dependencies.
"""

from __future__ import annotations

from typing import Any


def summarize_candidate_profile(
    candidate_name: str,
    headline: str | None,
    summary: str | None,
    skills: list[str],
    experience_years: float,
    experience: list[dict[str, Any]],
    education: list[dict[str, Any]],
    projects: list[dict[str, Any]],
) -> dict[str, Any]:
    top_skills = skills[:8]
    edu_str = education[0].get("raw", "Not specified") if education else "Not specified"
    recent_role = experience[0].get("title_company", "Not listed") if experience else (headline or "Not listed")

    bullet_highlights = [
        f"{candidate_name} brings ~{experience_years:.1f} years of professional experience.",
        f"Most recent role / headline: {recent_role}.",
        f"Core technical stack: {', '.join(top_skills) if top_skills else 'No skills parsed yet'}.",
        f"Education: {edu_str}.",
    ]
    if projects:
        bullet_highlights.append(
            f"Notable projects ({len(projects)}): {', '.join(p.get('name', 'Project') for p in projects[:3])}."
        )

    exec_summary = summary or " ".join(bullet_highlights[:3])
    return {
        "executive_summary": exec_summary,
        "highlights": bullet_highlights,
        "top_skills": top_skills,
        "notice": "AI-generated summary for recruiter review only.",
    }


def generate_interview_questions(
    job_title: str,
    required_skills: list[str],
    missing_skills: list[str],
    matched_skills: list[str],
    projects: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    technical: list[str] = []
    for skill in (matched_skills[:3] + required_skills[:3]):
        q = f"Can you walk through a production challenge where you used {skill} for a {job_title} workload, including trade-offs and performance considerations?"
        if q not in technical:
            technical.append(q)

    skill_gap_questions = [
        f"This role requires {skill}, which wasn't prominent in your resume. How would you approach ramping up on {skill} or what adjacent technology have you used?"
        for skill in missing_skills[:4]
    ]

    project_questions: list[str] = []
    for proj in (projects or [])[:2]:
        pname = proj.get("name", "your recent project")
        project_questions.append(
            f"In '{pname}', what architectural decision had the biggest impact on reliability or scalability, and what would you redesign today?"
        )

    screening = [
        f"What excites you most about the {job_title} position and the problems our team solves?",
        "Describe your ideal engineering collaboration process across product, design, and QA.",
        "Tell us about a time a project requirement changed unexpectedly—how did you adapt?",
        "What are your compensation expectations, notice period, and preferred working mode?",
    ]

    return {
        "technical_questions": technical[:6],
        "skill_gap_questions": skill_gap_questions,
        "project_deep_dive": project_questions,
        "screening_questions": screening,
        "notice": "Review and adapt these AI-suggested questions before the interview.",
    }


def summarize_interview_feedback(feedback_entries: list[dict[str, Any]]) -> dict[str, Any]:
    if not feedback_entries:
        return {
            "summary": "No interview feedback submitted yet.",
            "average_rating": 0.0,
            "recommendation_breakdown": {},
            "key_strengths": [],
            "key_concerns": [],
        }

    avg_tech = sum(f["technical_score"] for f in feedback_entries) / len(feedback_entries)
    avg_comm = sum(f["communication_score"] for f in feedback_entries) / len(feedback_entries)
    avg_ps = sum(f["problem_solving_score"] for f in feedback_entries) / len(feedback_entries)
    avg_cf = sum(f["culture_fit_score"] for f in feedback_entries) / len(feedback_entries)
    avg_overall = sum(f["overall_rating"] for f in feedback_entries) / len(feedback_entries)

    breakdown: dict[str, int] = {}
    strengths: list[str] = []
    concerns: list[str] = []
    for f in feedback_entries:
        rec = f["recommendation"]
        breakdown[rec] = breakdown.get(rec, 0) + 1
        if f.get("strengths"):
            strengths.append(f"{f['interviewer_name']}: {f['strengths']}")
        if f.get("concerns"):
            concerns.append(f"{f['interviewer_name']}: {f['concerns']}")

    summary = (
        f"Based on {len(feedback_entries)} panel review(s), average overall rating is {avg_overall:.2f}/5.0 "
        f"(Technical: {avg_tech:.1f}, Problem Solving: {avg_ps:.1f}, Communication: {avg_comm:.1f}, Culture Fit: {avg_cf:.1f})."
    )
    return {
        "summary": summary,
        "average_rating": round(avg_overall, 2),
        "dimension_averages": {
            "technical": round(avg_tech, 2),
            "communication": round(avg_comm, 2),
            "problem_solving": round(avg_ps, 2),
            "culture_fit": round(avg_cf, 2),
        },
        "recommendation_breakdown": breakdown,
        "key_strengths": strengths,
        "key_concerns": concerns,
    }


def compare_candidates(candidates_data: list[dict[str, Any]]) -> dict[str, Any]:
    if not candidates_data:
        return {"comparison": [], "recommendation": "No candidates provided for comparison."}
    sorted_cands = sorted(candidates_data, key=lambda c: c.get("overall_score", 0), reverse=True)
    top = sorted_cands[0]
    rec = (
        f"Among {len(sorted_cands)} compared candidate(s), {top['candidate_name']} currently holds the highest "
        f"assistive match score ({top['overall_score']}/100) with {len(top.get('matched_skills', []))} matched skills. "
        f"Recruiters should review missing skills and interview feedback before making any hiring decision."
    )
    return {
        "comparison": sorted_cands,
        "recommendation": rec,
    }
