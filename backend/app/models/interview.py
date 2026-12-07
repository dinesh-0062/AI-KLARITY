from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, LargeBinary, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    __table_args__ = (Index("ix_interview_sessions_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(160), nullable=False)
    level: Mapped[str] = mapped_column(String(40), nullable=False)
    interview_type: Mapped[str] = mapped_column(String(32), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    persona: Mapped[str] = mapped_column(String(20), nullable=False)
    mode: Mapped[str] = mapped_column(String(10), default="text", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    main_question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    main_questions_asked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    follow_up_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    turns: Mapped[list["InterviewTurn"]] = relationship(back_populates="session", cascade="all, delete-orphan", order_by="InterviewTurn.turn_number")
    reports: Mapped[list["InterviewReport"]] = relationship(back_populates="session", cascade="all, delete-orphan", order_by="InterviewReport.created_at")


class InterviewTurn(Base):
    __tablename__ = "interview_turns"
    __table_args__ = (
        UniqueConstraint("session_id", "turn_number", name="uq_interview_session_turn_number"),
        Index("ix_interview_turns_session_created", "session_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(24), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    is_scored: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    retry_of_turn_id: Mapped[int | None] = mapped_column(ForeignKey("interview_turns.id", ondelete="SET NULL"), nullable=True)
    relevance_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    structure_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    depth_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    communication_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    role_fit_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    better_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped[InterviewSession] = relationship(back_populates="turns", foreign_keys=[session_id])
    voice_metrics: Mapped["VoiceMetrics | None"] = relationship(back_populates="turn", uselist=False, cascade="all, delete-orphan")


class InterviewReport(Base):
    __tablename__ = "reports"
    __table_args__ = (Index("ix_reports_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    overall_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    strengths_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    weaknesses_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    improvement_plan_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    comparison_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped[InterviewSession] = relationship(back_populates="reports")


class VoiceMetrics(Base):
    __tablename__ = "voice_metrics"
    __table_args__ = (Index("ix_voice_metrics_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    turn_id: Mapped[int] = mapped_column(ForeignKey("interview_turns.id", ondelete="CASCADE"), unique=True, index=True)
    words_per_minute: Mapped[int] = mapped_column(Integer, nullable=False)
    filler_count: Mapped[int] = mapped_column(Integer, nullable=False)
    pause_count: Mapped[int] = mapped_column(Integer, nullable=False)
    average_pause_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    volume_consistency: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarity_estimate: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_estimate: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    audio_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    audio_retention_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    audio_data: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    audio_mime_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    audio_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    audio_deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    turn: Mapped[InterviewTurn] = relationship(back_populates="voice_metrics")
