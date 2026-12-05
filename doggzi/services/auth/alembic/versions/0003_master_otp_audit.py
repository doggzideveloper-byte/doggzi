"""master-code login audit log

Revision ID: 0003
Revises: 0002

Additive only: one new table. Never stores the master code itself.
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "master_otp_audit",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("phone_masked", sa.String(16), nullable=False),
        sa.Column("ip", sa.String(45), nullable=False),
        sa.Column("app", sa.String(16), nullable=False),
    )
    op.create_index("ix_master_otp_audit_created_at", "master_otp_audit", ["created_at"])


def downgrade() -> None:
    op.drop_table("master_otp_audit")
