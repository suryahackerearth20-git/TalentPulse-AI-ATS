"""AI-powered Resume Parsing Engine supporting PDF (PyMuPDF) and DOCX (python-docx)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
from docx import Document

from app.ai.skills_taxonomy import CANONICAL_LOOKUP, SKILL_TAXONOMY, SYNONYMS

SECTION_HEADERS: dict[str, list[str]] = {
    "summary": [
        "summary", "professional summary", "executive summary", "objective",
        "career objective", "about me", "profile", "overview",
    ],
    "experience": [
        "experience", "work experience", "employment history", "professional experience",
        "career history", "work history", "relevant experience", "internships",
    ],
    "education": [
        "education", "academic background", "academics", "qualifications",
        "educational qualifications", "degrees",
    ],
    "skills": [
        "skills", "technical skills", "core competencies", "technologies",
        "tech stack", "programming languages", "tools & technologies", "expertise",
    ],
    "projects": [
        "projects", "selected projects", "key projects", "personal projects",
        "academic projects", "portfolio", "notable projects",
    ],
    "certifications": [
        "certifications", "certificates", "licenses & certifications",
        "credentials", "courses", "training",
    ],
    "achievements": [
        "achievements", "accomplishments", "awards", "honors", "publications",
        "honors & awards", "recognition", "highlights",
    ],
}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{2,4}\)?[\s\-.]?)\d{3,4}[\s\-.]?\d{3,4})")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[\w\-]+|github\.com/[\w\-]+|[\w\-]+\.(?:dev|io|me|com|org)(?:/[\w\-]*)?)", re.I)
YEAR_RANGE_RE = re.compile(r"(20\d{2}|19\d{2})\s*[-–—to]+\s*(20\d{2}|19\d{2}|present|current|now)", re.I)
YEARS_EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?", re.I)
DEGREE_RE = re.compile(
    r"\b(ph\.?d\.?|doctorate|master(?:'s|s)?|m\.?s\.?|m\.?sc\.?|m\.?tech\.?|m\.?e\.?|mba|bachelor(?:'s|s)?|b\.?s\.?|b\.?sc\.?|b\.?tech\.?|b\.?e\.?|b\.?ca|mca|associate|diploma)\b",
    re.I,
)


def extract_text_from_file(file_path: str | Path, file_type: str) -> str:
    """Extract plain text from PDF or DOCX with error handling for corrupted files."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")
    if path.stat().st_size == 0:
        raise ValueError("Uploaded resume file is empty.")

    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        try:
            doc = fitz.open(str(path))
            pages_text: list[str] = []
            for page in doc:
                text = page.get_text("text")
                if text:
                    pages_text.append(text)
            doc.close()
            combined = "\n".join(pages_text).strip()
            if not combined:
                raise ValueError("Could not extract readable text from PDF (file may be scanned/image-only).")
            return combined
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted PDF file: {exc}") from exc

    if ext == "docx":
        try:
            doc = Document(str(path))
            parts: list[str] = []
            for para in doc.paragraphs:
                if para.text.strip():
                    parts.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_vals = [c.text.strip() for c in row.cells if c.text.strip()]
                    if row_vals:
                        parts.append(" | ".join(row_vals))
            combined = "\n".join(parts).strip()
            if not combined:
                raise ValueError("Could not extract readable text from DOCX document.")
            return combined
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted DOCX file: {exc}") from exc

    raise ValueError(f"Unsupported resume file type: {file_type}. Allowed: pdf, docx.")


def _identify_section(line: str) -> str | None:
    cleaned = re.sub(r"[:\-\u2013\u2014_|*#]+$", "", line.strip()).strip().lower()
    if len(cleaned) == 0 or len(cleaned) > 45:
        return None
    for section, aliases in SECTION_HEADERS.items():
        if cleaned in aliases:
            return section
    return None


def split_into_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        sec = _identify_section(line)
        if sec:
            current = sec
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _extract_name(header_lines: list[str], email: str | None) -> str | None:
    for line in header_lines[:5]:
        cleaned = line.strip()
        if not cleaned:
            continue
        if "@" in cleaned or "http" in cleaned.lower() or "linkedin" in cleaned.lower():
            continue
        if re.search(r"\d{4,}", cleaned):
            continue
        words = cleaned.split()
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            return cleaned.title() if cleaned.isupper() else cleaned
    if email:
        local = email.split("@")[0]
        parts = re.split(r"[._\-]+", local)
        if parts:
            return " ".join(p.capitalize() for p in parts if p.isalpha())
    return None


def _extract_skills(full_text: str) -> dict[str, list[str]]:
    lower_text = full_text.lower()
    found_all: dict[str, str] = {}  # lower -> canonical
    languages: list[str] = []
    frameworks_tools: list[str] = []

    def add_skill(canonical: str, category: str) -> None:
        key = canonical.lower()
        if key in found_all:
            return
        found_all[key] = canonical
        if category == "language":
            languages.append(canonical)
        elif category in {"framework", "cloud_devops", "data", "testing_security"}:
            frameworks_tools.append(canonical)

    # Check canonical taxonomy terms with safe word boundaries
    for category, skill_list in SKILL_TAXONOMY.items():
        for skill in skill_list:
            s_low = skill.lower()
            if s_low in {"c", "r"}:
                pattern = rf"(?<![A-Za-z0-9+#]){re.escape(skill)}(?![A-Za-z0-9+#])"
                if re.search(pattern, full_text):
                    add_skill(skill, category)
            elif len(s_low) <= 3:
                pattern = rf"\b{re.escape(s_low)}\b"
                if re.search(pattern, lower_text):
                    add_skill(skill, category)
            else:
                pattern = rf"(?<![A-Za-z0-9]){re.escape(s_low)}(?![A-Za-z0-9])"
                if re.search(pattern, lower_text):
                    add_skill(skill, category)

    # Check synonym terms
    for syn, canonical in SYNONYMS.items():
        if len(syn) <= 2:
            continue
        pattern = rf"(?<![A-Za-z0-9]){re.escape(syn)}(?![A-Za-z0-9])"
        if re.search(pattern, lower_text):
            cat = CANONICAL_LOOKUP.get(canonical.lower(), (canonical, "technical"))[1]
            add_skill(canonical, cat)

    return {
        "technical_skills": sorted(found_all.values()),
        "programming_languages": sorted(set(languages)),
        "frameworks_tools": sorted(set(frameworks_tools)),
    }


def _estimate_experience_years(text: str, exp_lines: list[str]) -> float:
    explicit = [float(m.group(1)) for m in YEARS_EXP_RE.finditer(text)]
    current_year = 2026
    total_from_ranges = 0.0
    intervals: list[tuple[int, int]] = []
    source_text = "\n".join(exp_lines) if exp_lines else text
    for m in YEAR_RANGE_RE.finditer(source_text):
        start = int(m.group(1))
        end_raw = m.group(2).lower()
        end = current_year if end_raw in {"present", "current", "now"} else int(end_raw)
        if 1990 <= start <= end <= current_year + 1:
            intervals.append((start, end))

    if intervals:
        intervals.sort()
        merged: list[tuple[int, int]] = [intervals[0]]
        for s, e in intervals[1:]:
            prev_s, prev_e = merged[-1]
            if s <= prev_e:
                merged[-1] = (prev_s, max(prev_e, e))
            else:
                merged.append((s, e))
        total_from_ranges = sum(max(0.5, e - s) for s, e in merged)

    if total_from_ranges > 0 and explicit:
        return round(min(40.0, max(total_from_ranges, max(explicit))), 1)
    if total_from_ranges > 0:
        return round(min(40.0, total_from_ranges), 1)
    if explicit:
        return round(min(40.0, max(explicit)), 1)
    return 0.0


def _parse_education(lines: list[str]) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in lines:
        if DEGREE_RE.search(line) or re.search(r"university|institute|college|school", line, re.I):
            year_match = re.search(r"(19|20)\d{2}", line)
            degree_match = DEGREE_RE.search(line)
            entries.append({
                "raw": line,
                "degree": degree_match.group(0) if degree_match else "",
                "year": year_match.group(0) if year_match else "",
            })
    return entries[:8]


def _parse_experience(lines: list[str]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in lines:
        is_bullet = line.startswith(("-", "•", "*", "▪", "◦"))
        has_date = bool(YEAR_RANGE_RE.search(line))
        if (has_date or (not is_bullet and len(line) < 90 and ("|" in line or " at " in line.lower() or "—" in line or " - " in line))):
            if current:
                entries.append(current)
            date_m = YEAR_RANGE_RE.search(line)
            current = {
                "title_company": line,
                "duration": date_m.group(0) if date_m else "",
                "highlights": [],
            }
        elif current:
            current["highlights"].append(line.lstrip("-•*▪◦ ").strip())
        else:
            current = {"title_company": line, "duration": "", "highlights": []}
    if current:
        entries.append(current)
    return entries[:12]


def _parse_projects(lines: list[str]) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in lines:
        is_bullet = line.startswith(("-", "•", "*", "▪", "◦"))
        if not is_bullet and len(line) < 110:
            if current:
                projects.append(current)
            parts = re.split(r"\s*[|\-–:]\s*", line, maxsplit=1)
            current = {
                "name": parts[0].strip(),
                "description": parts[1].strip() if len(parts) > 1 else "",
                "highlights": [],
            }
        elif current:
            current["highlights"].append(line.lstrip("-•*▪◦ ").strip())
        else:
            projects.append({"name": line[:80], "description": line, "highlights": []})
    if current:
        projects.append(current)
    return projects[:10]


def _parse_list_items(lines: list[str], limit: int = 12) -> list[str]:
    items = [line.lstrip("-•*▪◦ ").strip() for line in lines if len(line.strip()) > 3]
    return items[:limit]


def parse_resume_text(raw_text: str) -> dict[str, Any]:
    """Convert raw resume text into structured JSON."""
    sections = split_into_sections(raw_text)
    header_text = "\n".join(sections.get("header", []))

    email_m = EMAIL_RE.search(raw_text)
    email = email_m.group(0) if email_m else None

    phone = None
    for m in PHONE_RE.finditer(header_text or raw_text[:600]):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13:
            phone = m.group(0).strip()
            break

    links: dict[str, str] = {}
    for m in URL_RE.finditer(raw_text):
        u = m.group(0)
        if not u.startswith("http"):
            u_full = f"https://{u}"
        else:
            u_full = u
        if "linkedin.com" in u.lower() and "linkedin" not in links:
            links["linkedin"] = u_full
        elif "github.com" in u.lower() and "github" not in links:
            links["github"] = u_full
        elif "portfolio" not in links and "@" not in u and not u.lower().endswith((".pdf", ".docx")):
            links["portfolio"] = u_full

    name = _extract_name(sections.get("header", []), email)
    skills_data = _extract_skills(raw_text)
    exp_entries = _parse_experience(sections.get("experience", []))
    edu_entries = _parse_education(sections.get("education", []))
    if not edu_entries:
        edu_entries = _parse_education(raw_text.splitlines())

    total_years = _estimate_experience_years(raw_text, sections.get("experience", []))
    projects = _parse_projects(sections.get("projects", []))
    certifications = _parse_list_items(sections.get("certifications", []), 15)
    achievements = _parse_list_items(sections.get("achievements", []), 15)
    summary = " ".join(sections.get("summary", []))[:1200] or None

    location = None
    for line in sections.get("header", [])[:6]:
        if re.search(r",\s*(?:[A-Z]{2}|India|USA|UK|Canada|Germany|Singapore|Remote|Bangalore|Bengaluru|Hyderabad|Mumbai|Pune|Delhi|San Francisco|New York|London|Austin|Seattle)", line, re.I):
            cleaned = EMAIL_RE.sub("", PHONE_RE.sub("", line)).strip(" |•·,-")
            if cleaned and len(cleaned) < 80:
                location = cleaned
                break

    # Confidence score based on completeness of extracted sections
    signals = [
        bool(name),
        bool(email),
        bool(phone),
        len(skills_data["technical_skills"]) >= 3,
        len(exp_entries) >= 1,
        len(edu_entries) >= 1,
        total_years > 0,
        bool(summary or projects),
    ]
    confidence = round((sum(signals) / len(signals)) * 100.0, 1)

    return {
        "candidate_name": name,
        "email": email,
        "phone": phone,
        "location": location,
        "summary": summary,
        "total_experience_years": total_years,
        "education_json": edu_entries,
        "experience_json": exp_entries,
        "technical_skills_json": skills_data["technical_skills"],
        "programming_languages_json": skills_data["programming_languages"],
        "frameworks_tools_json": skills_data["frameworks_tools"],
        "certifications_json": certifications,
        "projects_json": projects,
        "achievements_json": achievements,
        "links_json": links,
        "confidence_score": confidence,
    }
