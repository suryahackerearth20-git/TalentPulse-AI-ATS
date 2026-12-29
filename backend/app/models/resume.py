from typing import Optional

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

JSONType = JSON().with_variant(JSONB(), "postgresql")


class Resume(Base, TimestampMixin):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)  # pdf | docx
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    parsing_status: Mapped[str] = mapped_column(
        String(40), default="pending", nullable=False, index=True
    )  # pending | processing | completed | failed
    parsing_error: Mapped[Optional[str]] = mapped_column(Text)
    uploaded_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    candidate: Mapped["Candidate"] = relationship(back_populates="resumes")
    parsed_data: Mapped[Optional["ParsedResumeData"]] = relationship(
        back_populates="resume", uselist=False, cascade="all, delete-orphan"
    )


class ParsedResumeData(Base, TimestampMixin):
    __tablename__ = "parsed_resume_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    candidate_name: Mapped[Optional[str]] = mapped_column(String(200))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(80))
    location: Mapped[Optional[str]] = mapped_column(String(200))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    total_experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    education_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    experience_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    technical_skills_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    programming_languages_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    frameworks_tools_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    certifications_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    projects_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    achievements_json: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    links_json: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_reviewed_by_human: Mapped[bool] = mapped_column(default=False, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="parsed_data")


class CandidateSkill(Base, TimestampMixin):
    __tablename__ = "candidate_skills"
    __table_args__ = (
        UniqueConstraint("candidate_id", "skill_name", name="uq_candidate_skill"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    category: Mapped[str] = mapped_column(
        String(60), default="technical", nullable=False
    )  # language | framework | tool | cloud | ai_ml | data | soft | technical
    proficiency_years: Mapped[Optional[float]] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(40), default="resume_parser", nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="skills")
