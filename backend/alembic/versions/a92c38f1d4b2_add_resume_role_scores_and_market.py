"""add target-role resume scores and cached market insights

Revision ID: a92c38f1d4b2
Revises: d6f06e9e0c55
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "a92c38f1d4b2"
down_revision: Union[str, Sequence[str], None] = "d6f06e9e0c55"
branch_labels = None
depends_on = None

AI_JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    # Add columns and new tables only; existing user/resume tables are retained.
    op.add_column("resumes", sa.Column("target_role", sa.String(length=160), nullable=True))
    op.create_index("ix_resumes_user_uploaded_at", "resumes", ["user_id", "uploaded_at"])
    for column in (
        sa.Column("overall_score", sa.Integer(), nullable=True),
        sa.Column("role_match_score", sa.Integer(), nullable=True),
        sa.Column("skills_coverage_score", sa.Integer(), nullable=True),
        sa.Column("ats_friendliness_score", sa.Integer(), nullable=True),
        sa.Column("impact_score", sa.Integer(), nullable=True),
        sa.Column("clarity_score", sa.Integer(), nullable=True),
        sa.Column("missing_skills", AI_JSON, nullable=True),
        sa.Column("section_feedback", AI_JSON, nullable=True),
        sa.Column("top_fixes", AI_JSON, nullable=True),
        sa.Column("red_flags", AI_JSON, nullable=True),
        sa.Column("score_improvement", sa.Integer(), nullable=True),
    ):
        op.add_column("resume_analyses", column)

    op.create_table(
        "market_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("role_key", sa.String(length=160), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("source", sa.String(length=200), nullable=False),
        sa.Column("estimated", sa.Boolean(), nullable=False),
        sa.Column("open_positions", sa.Integer(), nullable=False),
        sa.Column("trend", sa.String(length=20), nullable=False),
        sa.Column("salary_min", sa.Integer(), nullable=True),
        sa.Column("salary_max", sa.Integer(), nullable=True),
        sa.Column("salary_currency", sa.String(length=8), nullable=False),
        sa.Column("entry_share", sa.Integer(), nullable=True),
        sa.Column("senior_share", sa.Integer(), nullable=True),
        sa.Column("last_updated", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("role_key", "region", name="uq_market_role_region"),
    )
    op.create_index("ix_market_snapshots_expires_at", "market_snapshots", ["expires_at"])
    op.create_table(
        "market_skill_demands",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("snapshot_id", sa.Integer(), sa.ForeignKey("market_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill", sa.String(length=120), nullable=False),
        sa.Column("demand_rank", sa.Integer(), nullable=False),
    )
    op.create_index("ix_market_skill_demands_snapshot_id", "market_skill_demands", ["snapshot_id"])
    op.create_table(
        "market_locations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("snapshot_id", sa.Integer(), sa.ForeignKey("market_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("location", sa.String(length=120), nullable=False),
        sa.Column("demand_rank", sa.Integer(), nullable=False),
    )
    op.create_index("ix_market_locations_snapshot_id", "market_locations", ["snapshot_id"])
    op.create_table(
        "market_companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("snapshot_id", sa.Integer(), sa.ForeignKey("market_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("company", sa.String(length=160), nullable=False),
        sa.Column("demand_rank", sa.Integer(), nullable=False),
    )
    op.create_index("ix_market_companies_snapshot_id", "market_companies", ["snapshot_id"])


def downgrade() -> None:
    op.drop_index("ix_market_companies_snapshot_id", table_name="market_companies")
    op.drop_table("market_companies")
    op.drop_index("ix_market_locations_snapshot_id", table_name="market_locations")
    op.drop_table("market_locations")
    op.drop_index("ix_market_skill_demands_snapshot_id", table_name="market_skill_demands")
    op.drop_table("market_skill_demands")
    op.drop_index("ix_market_snapshots_expires_at", table_name="market_snapshots")
    op.drop_table("market_snapshots")
    for column_name in (
        "score_improvement", "red_flags", "top_fixes", "section_feedback", "missing_skills", "clarity_score",
        "impact_score", "ats_friendliness_score", "skills_coverage_score", "role_match_score", "overall_score",
    ):
        op.drop_column("resume_analyses", column_name)
    op.drop_index("ix_resumes_user_uploaded_at", table_name="resumes")
    op.drop_column("resumes", "target_role")
