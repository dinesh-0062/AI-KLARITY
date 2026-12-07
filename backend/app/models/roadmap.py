from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Roadmap(Base):
    __tablename__ = "roadmaps"
    __table_args__ = (Index("ix_roadmaps_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    field: Mapped[str] = mapped_column(String(100), nullable=False)
    experience_level: Mapped[str] = mapped_column(String(40), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    daily_study_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    days: Mapped[list["RoadmapDay"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan", order_by="RoadmapDay.scheduled_for")


class RoadmapDay(Base):
    __tablename__ = "roadmap_days"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "day_number", name="uq_roadmap_day_number"),
        Index("ix_roadmap_days_roadmap_date", "roadmap_id", "scheduled_for"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("roadmaps.id", ondelete="CASCADE"), index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    scheduled_for: Mapped[date] = mapped_column(Date, nullable=False)
    goal: Mapped[str] = mapped_column(String(500), nullable=False)
    topics_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resources_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    practice_task: Mapped[str] = mapped_column(Text, nullable=False)
    mini_quiz_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    interview_questions_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    roadmap: Mapped[Roadmap] = relationship(back_populates="days")
