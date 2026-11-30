"""Persist authenticated pasted-code reviews (ticket 23)."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003_review_records"
down_revision = "0002_platform_files"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column("review_id", sa.Text(), primary_key=True),
        sa.Column("creator_id", sa.Text(), nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("submission_id", sa.Text()),
        sa.Column("file_id", sa.Text()),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("rule_version", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("findings", JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.user_id"], name="fk_reviews_creator"),
        sa.ForeignKeyConstraint(["file_id"], ["files.file_id"], name="fk_reviews_file"),
        sa.CheckConstraint(
            "mode = 'paste' AND submission_id IS NULL AND file_id IS NULL",
            name="ck_reviews_paste_only",
        ),
        sa.CheckConstraint("status = 'completed'", name="ck_reviews_completed"),
    )


def downgrade() -> None:
    op.drop_table("reviews")
