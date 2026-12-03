"""Coupons on bookings (existing bookings get discount_paise=0, coupon_code=null)

Revision ID: 0005
Revises: 0004

Additive only: two new columns with defaults. No rows are deleted.
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("discount_paise", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("bookings", sa.Column("coupon_code", sa.String(32)))


def downgrade() -> None:
    op.drop_column("bookings", "coupon_code")
    op.drop_column("bookings", "discount_paise")
