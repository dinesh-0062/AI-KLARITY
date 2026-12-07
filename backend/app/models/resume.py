from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, func, JSON, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (Index("ix_resumes_user_uploaded_at", "user_id", "uploaded_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    target_role: Mapped[str | None] = mapped_column(String(160), nullable=True)
    extracted_text: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    analysis: Mapped["ResumeAnalysis"] = relationship(
        back_populates="resume", uselist=False, cascade="all, delete-orphan"
    )


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), unique=True, index=True
    )
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ats_score: Mapped[int] = mapped_column(Integer)
    role_match_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    skills_coverage_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ats_friendliness_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    impact_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarity_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Portable JSON for SQLite tests; PostgreSQL retains JSONB storage.
    ai_json = JSON().with_variant(JSONB, "postgresql")
    skills: Mapped[list] = mapped_column(ai_json, default=list)
    strengths: Mapped[list] = mapped_column(ai_json, default=list)
    weaknesses: Mapped[list] = mapped_column(ai_json, default=list)
    suggestions: Mapped[list] = mapped_column(ai_json, default=list)
    missing_skills: Mapped[list] = mapped_column(ai_json, default=list)
    section_feedback: Mapped[list] = mapped_column(ai_json, default=list)
    top_fixes: Mapped[list] = mapped_column(ai_json, default=list)
    red_flags: Mapped[list] = mapped_column(ai_json, default=list)
    score_improvement: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    resume: Mapped["Resume"] = relationship(back_populates="analysis")
