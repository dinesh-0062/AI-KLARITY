"""add user onboarding and personalized roadmap tables

Revision ID: c8d4f2036a15
Revises: a92c38f1d4b2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c8d4f2036a15"
down_revision: Union[str, Sequence[str], None] = "a92c38f1d4b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("field", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("target_role", sa.String(length=160), nullable=True))
    op.add_column("users", sa.Column("experience_level", sa.String(length=40), nullable=True))
    op.add_column("users", sa.Column("preferred_language", sa.String(length=20), server_default="English", nullable=False))
    op.add_column("users", sa.Column("daily_study_minutes", sa.Integer(), server_default="60", nullable=False))
    op.add_column("users", sa.Column("onboarding_completed", sa.Boolean(), server_default=sa.false(), nullable=False))

    op.create_table(
        "roadmaps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("field", sa.String(length=100), nullable=False),
        sa.Column("experience_level", sa.String(length=40), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("daily_study_minutes", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_roadmaps_user_id", "roadmaps", ["user_id"])
    op.create_index("ix_roadmaps_user_created", "roadmaps", ["user_id", "created_at"])
    op.create_table(
        "roadmap_days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("roadmap_id", sa.Integer(), sa.ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("scheduled_for", sa.Date(), nullable=False),
        sa.Column("goal", sa.String(length=500), nullable=False),
        sa.Column("topics_text", sa.Text(), server_default="", nullable=False),
        sa.Column("resources_text", sa.Text(), server_default="", nullable=False),
        sa.Column("practice_task", sa.Text(), nullable=False),
        sa.Column("mini_quiz_text", sa.Text(), server_default="", nullable=False),
        sa.Column("interview_questions_text", sa.Text(), server_default="", nullable=False),
        sa.Column("completed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("roadmap_id", "day_number", name="uq_roadmap_day_number"),
    )
    op.create_index("ix_roadmap_days_roadmap_id", "roadmap_days", ["roadmap_id"])
    op.create_index("ix_roadmap_days_roadmap_date", "roadmap_days", ["roadmap_id", "scheduled_for"])


def downgrade() -> None:
    op.drop_index("ix_roadmap_days_roadmap_date", table_name="roadmap_days")
    op.drop_index("ix_roadmap_days_roadmap_id", table_name="roadmap_days")
    op.drop_table("roadmap_days")
    op.drop_index("ix_roadmaps_user_created", table_name="roadmaps")
    op.drop_index("ix_roadmaps_user_id", table_name="roadmaps")
    op.drop_table("roadmaps")
    op.drop_column("users", "onboarding_completed")
    op.drop_column("users", "daily_study_minutes")
    op.drop_column("users", "preferred_language")
    op.drop_column("users", "experience_level")
    op.drop_column("users", "target_role")
    op.drop_column("users", "field")
