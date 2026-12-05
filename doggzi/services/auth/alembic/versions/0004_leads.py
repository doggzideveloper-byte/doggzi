"""leads: name+phone captured at the contact step of any checkout, before payment

Revision ID: 0004
Revises: 0003

Additive only: one new table.
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "leads",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("phone", sa.String(16), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("email", sa.String(120)),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("cart_value_paise", sa.Integer()),
        sa.Column("pincode", sa.String(6)),
        sa.Column("step", sa.String(24)),
        sa.Column("status", sa.String(16), nullable=False, server_default="abandoned"),
        sa.Column("order_ref", sa.String(64)),
    )
    op.create_unique_constraint("uq_leads_phone", "leads", ["phone"])
    op.create_index("ix_leads_status", "leads", ["status"])
    op.create_index("ix_leads_created_at", "leads", ["created_at"])


def downgrade() -> None:
    op.drop_table("leads")
