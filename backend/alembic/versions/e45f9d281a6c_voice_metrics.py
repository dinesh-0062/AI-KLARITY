"""Add per-turn voice delivery metrics and optional retained audio."""
from alembic import op
import sqlalchemy as sa

revision = "e45f9d281a6c"
down_revision = "d1a7b89c42ef"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "voice_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("turn_id", sa.Integer(), sa.ForeignKey("interview_turns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("words_per_minute", sa.Integer(), nullable=False),
        sa.Column("filler_count", sa.Integer(), nullable=False),
        sa.Column("pause_count", sa.Integer(), nullable=False),
        sa.Column("average_pause_ms", sa.Integer(), nullable=False),
        sa.Column("volume_consistency", sa.Integer()),
        sa.Column("clarity_estimate", sa.Integer(), nullable=False),
        sa.Column("confidence_estimate", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("audio_consent", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("audio_retention_days", sa.Integer()),
        sa.Column("audio_data", sa.LargeBinary()),
        sa.Column("audio_mime_type", sa.String(80)),
        sa.Column("audio_expires_at", sa.DateTime(timezone=True)),
        sa.Column("audio_deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_voice_metrics_user_id", "voice_metrics", ["user_id"])
    op.create_index("ix_voice_metrics_turn_id", "voice_metrics", ["turn_id"], unique=True)
    op.create_index("ix_voice_metrics_user_created", "voice_metrics", ["user_id", "created_at"])


def downgrade():
    op.drop_index("ix_voice_metrics_user_created", table_name="voice_metrics")
    op.drop_index("ix_voice_metrics_turn_id", table_name="voice_metrics")
    op.drop_index("ix_voice_metrics_user_id", table_name="voice_metrics")
    op.drop_table("voice_metrics")
