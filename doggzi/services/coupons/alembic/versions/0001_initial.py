"""coupons, coupon_redemptions

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _ts():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "coupons", *_ts(),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("type", sa.String(8), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("max_discount_paise", sa.Integer()),
        sa.Column("min_order_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("scope", sa.String(16), nullable=False, server_default="all"),
        sa.Column("first_order_only", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("total_limit", sa.Integer()),
        sa.Column("per_user_limit", sa.Integer(), server_default="1"),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("type in ('percent','flat')", name="ck_coupons_type"),
        sa.CheckConstraint("scope in ('services','marketplace','bundle','all')", name="ck_coupons_scope"),
    )
    op.create_index("ix_coupons_code", "coupons", ["code"])
    op.create_table(
        "coupon_redemptions", *_ts(),
        sa.Column("coupon_id", sa.Uuid(), sa.ForeignKey("coupons.id"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("order_ref", sa.String(80), nullable=False),
        sa.Column("discount_paise", sa.Integer(), nullable=False),
    )
    op.create_index("ix_coupon_redemptions_coupon_id", "coupon_redemptions", ["coupon_id"])
    op.create_index("ix_coupon_redemptions_user_id", "coupon_redemptions", ["user_id"])


def downgrade() -> None:
    op.drop_table("coupon_redemptions")
    op.drop_table("coupons")
