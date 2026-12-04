"""saved addresses (Page 3/4/5 checkout). Additive only: one new table, nothing dropped.

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "addresses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(40)),
        sa.Column("line1", sa.String(120), nullable=False),
        sa.Column("line2", sa.String(120)),
        sa.Column("landmark", sa.String(120)),
        sa.Column("city", sa.String(60), nullable=False),
        sa.Column("pincode", sa.String(6), nullable=False),
        sa.Column("lat", sa.Float()),
        sa.Column("lng", sa.Float()),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_addresses_owner_user_id", "addresses", ["owner_user_id"])


def downgrade() -> None:
    # Reversal drops data; ask before running this on a real database.
    op.drop_table("addresses")
