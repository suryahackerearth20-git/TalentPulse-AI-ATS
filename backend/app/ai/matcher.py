"""Explainable NLP Candidate-Job Matching Engine.

Combines:
- Semantic similarity (Sentence Transformers if enabled & installed, otherwise scikit-learn TF-IDF cosine similarity)
- Required & preferred skill matching
- Experience relevance
- Education requirement matching
- Relevant project experience

Fairness Guarantee:
Protected characteristics (gender, religion, ethnicity, age, disability, photo) are NEVER used.
"""

from __future__ import annotations

import re
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.skills_taxonomy import normalize_skill
from app.core.config import settings

DEGREE_LEVELS = {
    "phd": 4,
    "ph.d": 4,
    "doctorate": 4,
    "master": 3,
    "m.s": 3,
    "ms": 3,
    "m.sc": 3,
    "msc": 3,
    "m.tech": 3,
    "mtech": 3,
    "mba": 3,
    "mca": 3,
    "bachelor": 2,
    "b.s": 2,
    "bs": 2,
    "b.sc": 2,
    "bsc": 2,
    "b.tech": 2,
    "btech": 2,
    "b.e": 2,
    "bca": 2,
    "associate": 1,
    "diploma": 1,
}

_st_model = None


def _get_sentence_transformer():
    global _st_model
    if not settings.ENABLE_SENTENCE_TRANSFORMERS:
        return None
    if _st_model is None:
        try:
            from sentence_transformers import SentenceTransformer

            _st_model = SentenceTransformer(settings.SENTENCE_TRANSFORMER_MODEL)
        except Exception:
            return None
    return _st_model


def compute_semantic_similarity(text_a: str, text_b: str) -> tuple[float, str]:
    """Return (score_0_to_100, engine_name)."""
    a = (text_a or "").strip()
    b = (text_b or "").strip()
    if not a or not b:
        return 0.0, "empty-input"

    st = _get_sentence_transformer()
    if st is not None:
        emb = st.encode([a, b], normalize_embeddings=True)
        sim = float(emb[0] @ emb[1])
        return round(max(0.0, min(100.0, sim * 100.0)), 1), f"sentence-transformers:{settings.SENTENCE_TRANSFORMER_MODEL}"

    # Genuine scikit-learn TF-IDF (unigram + bigram) cosine similarity with sublinear TF
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    tfidf_matrix = vectorizer.fit_transform([a, b])
    raw_sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    # Scale moderately because raw TF-IDF cosine across long docs tends to sit in [0.05, 0.70]
    scaled = min(100.0, raw_sim * 165.0)
    return round(max(0.0, scaled), 1), "sklearn-tfidf-cosine-ngram"


def _degree_rank(text: str | None) -> int:
    if not text:
        return 0
    low = text.lower()
    best = 0
    for key, rank in DEGREE_LEVELS.items():
        if re.search(rf"\b{re.escape(key)}\b", low):
            best = max(best, rank)
    return best


def _extract_candidate_skill_set(candidate_skills: list[str], resume_text: str) -> dict[str, str]:
    norm_map: dict[str, str] = {}
    for s in candidate_skills:
        canon, _ = normalize_skill(s)
        norm_map[canon.lower()] = canon
    return norm_map


def compute_match_result(
    *,
    job_title: str,
    job_description: str,
    required_skills: list[str],
    preferred_skills: list[str],
    min_experience_years: float,
    education_requirement: str | None,
    candidate_skills: list[str],
    candidate_experience_years: float,
    candidate_education: list[dict[str, Any]],
    candidate_experience: list[dict[str, Any]],
    candidate_projects: list[dict[str, Any]],
    candidate_summary: str | None,
    resume_raw_text: str | None,
) -> dict[str, Any]:
    """Compute explainable matching score (0-100) between a candidate and a job."""
    job_text = f"{job_title}\n{job_description}\nRequired: {' '.join(required_skills)}\nPreferred: {' '.join(preferred_skills)}"

    cand_parts = [candidate_summary or ""]
    cand_parts.append(" ".join(candidate_skills))
    for exp in candidate_experience:
        cand_parts.append(str(exp.get("title_company", "")))
        cand_parts.extend(exp.get("highlights", []))
    for proj in candidate_projects:
        cand_parts.append(f"{proj.get('name', '')} {proj.get('description', '')}")
        cand_parts.extend(proj.get("highlights", []))
    cand_text = "\n".join(p for p in cand_parts if p).strip() or (resume_raw_text or "")

    # 1. Semantic similarity (weight: 28%)
    semantic_score, engine_used = compute_semantic_similarity(job_text, cand_text)

    # 2. Skill matching (weight: 38%)
    cand_map = _extract_candidate_skill_set(candidate_skills, cand_text)
    cand_text_low = cand_text.lower()

    matched_required: list[str] = []
    missing_required: list[str] = []
    for skill in required_skills:
        canon, _ = normalize_skill(skill)
        if canon.lower() in cand_map or re.search(rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])", cand_text_low):
            matched_required.append(canon)
        else:
            missing_required.append(canon)

    matched_preferred: list[str] = []
    for skill in preferred_skills:
        canon, _ = normalize_skill(skill)
        if canon.lower() in cand_map or re.search(rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])", cand_text_low):
            matched_preferred.append(canon)

    req_ratio = (len(matched_required) / len(required_skills)) if required_skills else 1.0
    pref_ratio = (len(matched_preferred) / len(preferred_skills)) if preferred_skills else 0.7
    skill_score = round((req_ratio * 80.0) + (pref_ratio * 20.0), 1)

    # 3. Experience relevance (weight: 18%)
    if min_experience_years <= 0:
        exp_years_score = 100.0
    elif candidate_experience_years >= min_experience_years:
        exp_years_score = 100.0
    else:
        exp_years_score = (candidate_experience_years / min_experience_years) * 100.0

    # Check title/role relevance in experience bullets
    jd_keywords = set(w for w in re.findall(r"[a-zA-Z]{3,}", job_title.lower()) if w not in {"senior", "junior", "lead", "staff", "the", "and", "for"})
    relevant_exp: list[dict[str, Any]] = []
    for exp in candidate_experience:
        blob = f"{exp.get('title_company', '')} {' '.join(exp.get('highlights', []))}".lower()
        hits = [kw for kw in jd_keywords if kw in blob]
        skill_hits = [s for s in matched_required + matched_preferred if s.lower() in blob]
        if hits or skill_hits:
            relevant_exp.append({
                "title_company": exp.get("title_company", ""),
                "duration": exp.get("duration", ""),
                "matched_keywords": list(set(hits + skill_hits))[:6],
            })
    experience_score = round(min(100.0, exp_years_score * 0.8 + (20.0 if relevant_exp else 8.0)), 1)

    # 4. Education match (weight: 8%)
    req_rank = _degree_rank(education_requirement)
    cand_edu_text = " ".join(
        f"{e.get('degree', '')} {e.get('raw', '')}" for e in candidate_education
    )
    cand_rank = _degree_rank(cand_edu_text)
    if req_rank == 0:
        education_score = 90.0 if cand_rank > 0 else 75.0
        edu_detail = "No strict degree gate specified; candidate education reviewed."
    elif cand_rank >= req_rank:
        education_score = 100.0
        edu_detail = f"Meets or exceeds requirement ({education_requirement})."
    elif cand_rank == req_rank - 1 and cand_rank > 0:
        education_score = 72.0
        edu_detail = f"Close match; requirement is {education_requirement}."
    else:
        education_score = 40.0 if cand_rank == 0 else 55.0
        edu_detail = f"Below stated requirement ({education_requirement})."

    # 5. Relevant project experience (weight: 8%)
    relevant_projects: list[dict[str, Any]] = []
    target_skills_low = [s.lower() for s in required_skills + preferred_skills]
    for proj in candidate_projects:
        blob = f"{proj.get('name', '')} {proj.get('description', '')} {' '.join(proj.get('highlights', []))}".lower()
        hits = [s for s in target_skills_low if s in blob]
        if hits:
            relevant_projects.append({
                "name": proj.get("name", "Project"),
                "description": proj.get("description", ""),
                "matched_skills": list(set(hits))[:6],
            })
    if relevant_projects:
        project_score = round(min(100.0, 65.0 + len(relevant_projects) * 15.0), 1)
    elif candidate_projects:
        project_score = 55.0
    else:
        project_score = 35.0

    # Weighted overall score (0-100)
    overall = (
        semantic_score * 0.28
        + skill_score * 0.38
        + experience_score * 0.18
        + education_score * 0.08
        + project_score * 0.08
    )
    overall = round(max(0.0, min(100.0, overall)), 1)

    matched_all = list(dict.fromkeys(matched_required + matched_preferred))
    explanation_parts = [
        f"Overall assistive match score is {overall}/100 ({engine_used}).",
        f"Matched {len(matched_required)}/{len(required_skills)} required skills"
        + (f" ({', '.join(matched_required[:6])})." if matched_required else "."),
    ]
    if missing_required:
        explanation_parts.append(f"Missing required skills to probe during screening: {', '.join(missing_required[:6])}.")
    if matched_preferred:
        explanation_parts.append(f"Bonus preferred skills found: {', '.join(matched_preferred[:5])}.")
    explanation_parts.append(
        f"Experience: {candidate_experience_years:.1f} yrs vs {min_experience_years:.1f} yrs required."
    )
    explanation_parts.append(f"Education: {edu_detail}")

    return {
        "overall_score": overall,
        "semantic_score": semantic_score,
        "skill_score": skill_score,
        "experience_score": experience_score,
        "education_score": education_score,
        "project_score": project_score,
        "matched_skills_json": matched_all,
        "missing_required_skills_json": missing_required,
        "matched_preferred_skills_json": matched_preferred,
        "relevant_experience_json": relevant_exp,
        "relevant_projects_json": relevant_projects,
        "education_match_detail": edu_detail,
        "explanation": " ".join(explanation_parts),
        "engine_used": engine_used,
    }
