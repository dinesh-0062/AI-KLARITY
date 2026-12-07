"""Add coding bank, test cases, and submissions."""
from alembic import op
import sqlalchemy as sa

revision = "f6c31a8b204d"
down_revision = "e45f9d281a6c"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "coding_problems",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("topic", sa.String(40), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("kind", sa.String(20), server_default="code", nullable=False),
        sa.Column("constraints_text", sa.Text(), server_default="", nullable=False),
        sa.Column("hints_text", sa.Text(), server_default="", nullable=False),
        sa.Column("solution_text", sa.Text(), server_default="", nullable=False),
        sa.Column("complexity_time", sa.String(80), server_default="", nullable=False),
        sa.Column("complexity_space", sa.String(80), server_default="", nullable=False),
        sa.Column("review_keywords", sa.Text(), server_default="", nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.UniqueConstraint("slug", name="uq_coding_problem_slug"),
    )
    op.create_index("ix_coding_problems_topic", "coding_problems", ["topic"])
    op.create_index("ix_coding_problems_difficulty", "coding_problems", ["difficulty"])
    op.create_table(
        "coding_problem_languages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("problem_id", sa.Integer(), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.UniqueConstraint("problem_id", "language", name="uq_coding_problem_language"),
    )
    op.create_index("ix_coding_problem_languages_problem_id", "coding_problem_languages", ["problem_id"])
    op.create_table(
        "coding_test_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("problem_id", sa.Integer(), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("input_data", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.Text(), nullable=False),
        sa.Column("hidden", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.UniqueConstraint("problem_id", "ordinal", name="uq_coding_test_ordinal"),
    )
    op.create_index("ix_coding_test_cases_problem_id", "coding_test_cases", ["problem_id"])
    op.create_index("ix_coding_test_problem_hidden", "coding_test_cases", ["problem_id", "hidden"])
    op.create_table(
        "coding_submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("problem_id", sa.Integer(), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("submission_type", sa.String(20), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("execution_message", sa.Text(), server_default="", nullable=False),
        sa.Column("passed_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("runtime_ms", sa.Integer()),
        sa.Column("memory_mb", sa.Float()),
        sa.Column("review_correctness", sa.Text(), server_default="", nullable=False),
        sa.Column("review_complexity", sa.Text(), server_default="", nullable=False),
        sa.Column("review_style", sa.Text(), server_default="", nullable=False),
        sa.Column("review_edge_cases", sa.Text(), server_default="", nullable=False),
        sa.Column("review_approach", sa.Text(), server_default="", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_coding_submissions_user_id", "coding_submissions", ["user_id"])
    op.create_index("ix_coding_submissions_problem_id", "coding_submissions", ["problem_id"])
    op.create_index("ix_coding_submissions_user_created", "coding_submissions", ["user_id", "created_at"])
    op.create_table(
        "coding_submission_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("coding_submissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_index", sa.Integer(), nullable=False),
        sa.Column("hidden", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("runtime_ms", sa.Integer()),
        sa.Column("actual_output", sa.Text()),
        sa.Column("expected_output", sa.Text()),
        sa.Column("error_type", sa.String(40)),
        sa.UniqueConstraint("submission_id", "test_index", name="uq_coding_submission_test_index"),
    )
    op.create_index("ix_coding_submission_results_submission_id", "coding_submission_results", ["submission_id"])


def downgrade():
    op.drop_index("ix_coding_submission_results_submission_id", table_name="coding_submission_results")
    op.drop_table("coding_submission_results")
    op.drop_index("ix_coding_submissions_user_created", table_name="coding_submissions")
    op.drop_index("ix_coding_submissions_problem_id", table_name="coding_submissions")
    op.drop_index("ix_coding_submissions_user_id", table_name="coding_submissions")
    op.drop_table("coding_submissions")
    op.drop_index("ix_coding_test_problem_hidden", table_name="coding_test_cases")
    op.drop_index("ix_coding_test_cases_problem_id", table_name="coding_test_cases")
    op.drop_table("coding_test_cases")
    op.drop_index("ix_coding_problem_languages_problem_id", table_name="coding_problem_languages")
    op.drop_table("coding_problem_languages")
    op.drop_index("ix_coding_problems_difficulty", table_name="coding_problems")
    op.drop_index("ix_coding_problems_topic", table_name="coding_problems")
    op.drop_table("coding_problems")
