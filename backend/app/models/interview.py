from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class InterviewSchedule(Base, TimestampMixin):
    __tablename__ = "interview_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    interview_type: Mapped[str] = mapped_column(
        String(80), default="Technical", nullable=False
    )  # Phone Screen | Technical | System Design | Behavioral | Hiring Manager | Final
    mode: Mapped[str] = mapped_column(
        String(30), default="online", nullable=False
    )  # online | offline
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    meeting_link_or_location: Mapped[Optional[str]] = mapped_column(String(400))
    instructions: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(40), default="scheduled", nullable=False, index=True
    )  # scheduled | rescheduled | completed | cancelled
    reminder_sent: Mapped[bool] = mapped_column(default=False, nullable=False)
    google_calendar_event_id: Mapped[Optional[str]] = mapped_column(String(255))
    created_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    application: Mapped["Application"] = relationship(back_populates="interviews")
    interviewers: Mapped[List["Interviewer"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    feedback_entries: Mapped[List["InterviewFeedback"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )


class Interviewer(Base, TimestampMixin):
    __tablename__ = "interviewers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interview_schedules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role_title: Mapped[Optional[str]] = mapped_column(String(120))

    interview: Mapped["InterviewSchedule"] = relationship(back_populates="interviewers")


class InterviewFeedback(Base, TimestampMixin):
    __tablename__ = "interview_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interview_schedules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitted_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    interviewer_name: Mapped[str] = mapped_column(String(160), nullable=False)
    technical_score: Mapped[float] = mapped_column(Float, nullable=False)  # 1-5
    communication_score: Mapped[float] = mapped_column(Float, nullable=False)  # 1-5
    problem_solving_score: Mapped[float] = mapped_column(Float, nullable=False)  # 1-5
    culture_fit_score: Mapped[float] = mapped_column(Float, nullable=False)  # 1-5
    overall_rating: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # strong_hire | hire | hold | no_hire
    strengths: Mapped[Optional[str]] = mapped_column(Text)
    concerns: Mapped[Optional[str]] = mapped_column(Text)
    comments: Mapped[Optional[str]] = mapped_column(Text)

    interview: Mapped["InterviewSchedule"] = relationship(back_populates="feedback_entries")


class RecruiterNote(Base, TimestampMixin):
    __tablename__ = "recruiter_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    author_name: Mapped[str] = mapped_column(String(160), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="notes")
