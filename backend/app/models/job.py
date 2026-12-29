from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

JSONType = JSON().with_variant(JSONB(), "postgresql")

PIPELINE_STAGES = [
    "Applied",
    "Resume Screening",
    "Shortlisted",
    "Assessment",
    "Interview Scheduled",
    "Interview Completed",
    "Selected",
    "Rejected",
]


class Job(Base, TimestampMixin):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recruiter_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recruiters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(120), default="Engineering")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[Optional[str]] = mapped_column(Text)
    min_experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_experience_years: Mapped[Optional[float]] = mapped_column(Float)
    education_requirement: Mapped[Optional[str]] = mapped_column(String(255))
    employment_type: Mapped[str] = mapped_column(
        String(60), default="Full-time", nullable=False
    )  # Full-time | Part-time | Contract | Internship | Remote
    location: Mapped[str] = mapped_column(String(200), default="Remote", nullable=False)
    salary_range: Mapped[Optional[str]] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(
        String(40), default="draft", nullable=False, index=True
    )  # draft | active | closed | archived
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    application_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    organization: Mapped["Organization"] = relationship(back_populates="jobs")
    recruiter: Mapped[Optional["Recruiter"]] = relationship(back_populates="jobs")
    skills: Mapped[List["JobSkill"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    matching_results: Mapped[List["MatchingResult"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobSkill(Base, TimestampMixin):
    __tablename__ = "job_skills"
    __table_args__ = (
        UniqueConstraint("job_id", "skill_name", name="uq_job_skill"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    job: Mapped["Job"] = relationship(back_populates="skills")


class Application(Base, TimestampMixin):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("job_id", "candidate_id", name="uq_job_candidate_application"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )
    stage: Mapped[str] = mapped_column(
        String(60), default="Applied", nullable=False, index=True
    )
    cover_letter: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    stage_history_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    recruiter_override_decision: Mapped[Optional[str]] = mapped_column(String(80))
    recruiter_override_reason: Mapped[Optional[str]] = mapped_column(Text)
    is_withdrawn: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hired_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    job: Mapped["Job"] = relationship(back_populates="applications")
    candidate: Mapped["Candidate"] = relationship(back_populates="applications")
    matching_result: Mapped[Optional["MatchingResult"]] = relationship(
        back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    interviews: Mapped[List["InterviewSchedule"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    notes: Mapped[List["RecruiterNote"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class MatchingResult(Base, TimestampMixin):
    __tablename__ = "matching_results"
    __table_args__ = (
        UniqueConstraint("job_id", "candidate_id", name="uq_job_candidate_match"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, nullable=True
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    semantic_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    skill_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    education_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    project_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    matched_skills_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    missing_required_skills_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    matched_preferred_skills_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    relevant_experience_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    relevant_projects_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    education_match_detail: Mapped[Optional[str]] = mapped_column(String(255))
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    engine_used: Mapped[str] = mapped_column(String(80), default="tfidf-cosine-nlp", nullable=False)
    fairness_notice: Mapped[str] = mapped_column(
        String(300),
        default="Assistive decision-support signal only. Protected characteristics are excluded from scoring.",
        nullable=False,
    )

    job: Mapped["Job"] = relationship(back_populates="matching_results")
    application: Mapped[Optional["Application"]] = relationship(back_populates="matching_result")
