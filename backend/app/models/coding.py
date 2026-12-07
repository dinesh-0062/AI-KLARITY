from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class CodingProblem(Base):
    __tablename__ = "coding_problems"
    __table_args__ = (UniqueConstraint("slug", name="uq_coding_problem_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(20), default="code", nullable=False)
    constraints_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    hints_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    solution_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    complexity_time: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    complexity_space: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    review_keywords: Mapped[str] = mapped_column(Text, default="", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    tests: Mapped[list["CodingTestCase"]] = relationship(back_populates="problem", cascade="all, delete-orphan", order_by="CodingTestCase.ordinal")
    languages: Mapped[list["CodingProblemLanguage"]] = relationship(back_populates="problem", cascade="all, delete-orphan", order_by="CodingProblemLanguage.language")


class CodingProblemLanguage(Base):
    __tablename__ = "coding_problem_languages"
    __table_args__ = (UniqueConstraint("problem_id", "language", name="uq_coding_problem_language"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(20), nullable=False)

    problem: Mapped[CodingProblem] = relationship(back_populates="languages")


class CodingTestCase(Base):
    __tablename__ = "coding_test_cases"
    __table_args__ = (UniqueConstraint("problem_id", "ordinal", name="uq_coding_test_ordinal"), Index("ix_coding_test_problem_hidden", "problem_id", "hidden"))

    id: Mapped[int] = mapped_column(primary_key=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    input_data: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    problem: Mapped[CodingProblem] = relationship(back_populates="tests")


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"
    __table_args__ = (Index("ix_coding_submissions_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    submission_type: Mapped[str] = mapped_column(String(20), nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    execution_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    passed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    runtime_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_mb: Mapped[float | None] = mapped_column(nullable=True)
    review_correctness: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_complexity: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_style: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_edge_cases: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_approach: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    problem: Mapped[CodingProblem] = relationship()
    results: Mapped[list["CodingSubmissionResult"]] = relationship(back_populates="submission", cascade="all, delete-orphan", order_by="CodingSubmissionResult.test_index")


class CodingSubmissionResult(Base):
    __tablename__ = "coding_submission_results"
    __table_args__ = (UniqueConstraint("submission_id", "test_index", name="uq_coding_submission_test_index"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("coding_submissions.id", ondelete="CASCADE"), index=True)
    test_index: Mapped[int] = mapped_column(Integer, nullable=False)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    runtime_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_type: Mapped[str | None] = mapped_column(String(40), nullable=True)

    submission: Mapped[CodingSubmission] = relationship(back_populates="results")
