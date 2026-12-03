"""Razorpay live checkout: store the refund reason alongside the amount

Revision ID: 0008
Revises: 0007

Additive only: one nullable column. razorpay_order_id already existed (migration 0001);
the payments_mode value "razorpay" was already accepted (it's a free String column, no CHECK to widen.
"""
import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("sub_orders", sa.Column("refund_reason", sa.String(300)))


def downgrade() -> None:
    op.drop_column("sub_orders", "refund_reason")
