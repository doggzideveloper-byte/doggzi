"""bundles, bundle_items, bundle_orders, bundle_sub_orders

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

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
        "bundles", *_ts(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("price_paise", sa.Integer(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("daily_cap", sa.Integer()),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "bundle_items", *_ts(),
        sa.Column("bundle_id", sa.Uuid(), sa.ForeignKey("bundles.id"), nullable=False),
        sa.Column("vertical", sa.String(12), nullable=False),
        sa.Column("ref", sa.String(80)),
        sa.Column("qty", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("value_paise", sa.Integer()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_bundle_items_bundle_id", "bundle_items", ["bundle_id"])
    op.create_check_constraint("ck_bundle_items_vertical", "bundle_items", "vertical in ('fresh_food', 'grooming', 'accessory')")

    op.create_table(
        "bundle_orders", *_ts(),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("bundle_id", sa.Uuid(), sa.ForeignKey("bundles.id"), nullable=False),
        sa.Column("address_json", postgresql.JSONB().with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column("pet_snapshot", postgresql.JSONB().with_variant(sa.JSON(), "sqlite")),
        sa.Column("selections_json", postgresql.JSONB().with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.Column("coupon_code", sa.String(32)),
        sa.Column("total_paise", sa.Integer(), nullable=False),
        sa.Column("discount_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending_payment"),
    )
    op.create_index("ix_bundle_orders_user_id", "bundle_orders", ["user_id"])
    op.create_check_constraint("ck_bundle_orders_status", "bundle_orders", "status in ('pending_payment', 'paid', 'cancelled')")

    op.create_table(
        "bundle_sub_orders", *_ts(),
        sa.Column("bundle_order_id", sa.Uuid(), sa.ForeignKey("bundle_orders.id"), nullable=False),
        sa.Column("vertical", sa.String(12), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending_payment"),
        sa.Column("ref_booking_id", sa.Uuid()),
        sa.Column("ref_market_order_id", sa.Uuid()),
        sa.Column("ref_market_sub_order_id", sa.Uuid()),
        sa.Column("note", sa.String(300)),
    )
    op.create_index("ix_bundle_sub_orders_order", "bundle_sub_orders", ["bundle_order_id"])
    op.create_check_constraint("ck_bundle_sub_orders_vertical", "bundle_sub_orders", "vertical in ('fresh_food', 'grooming', 'accessory')")


def downgrade() -> None:
    op.drop_table("bundle_sub_orders")
    op.drop_constraint("ck_bundle_orders_status", "bundle_orders", type_="check")
    op.drop_table("bundle_orders")
    op.drop_constraint("ck_bundle_items_vertical", "bundle_items", type_="check")
    op.drop_table("bundle_items")
    op.drop_table("bundles")
