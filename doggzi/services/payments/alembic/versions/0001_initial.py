"""payments, refunds, payment_links, webhook_events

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
        "payments", *_ts(),
        sa.Column("source_service", sa.String(20), nullable=False), sa.Column("source_order_id", sa.Uuid(), nullable=False),
        sa.Column("razorpay_order_id", sa.String(64), nullable=False, unique=True), sa.Column("razorpay_payment_id", sa.String(64), unique=True),
        sa.Column("amount_paise", sa.Integer(), nullable=False), sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("status", sa.String(20), nullable=False, server_default="created"), sa.Column("method", sa.String(20)),
        sa.Column("refunded_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("status in ('created','captured','failed','refunded','partially_refunded','cancelled')", name="ck_payments_status"),
    )
    op.create_index("ix_payments_source_service", "payments", ["source_service"])
    op.create_index("ix_payments_source_order_id", "payments", ["source_order_id"])
    op.create_table(
        "refunds", *_ts(),
        sa.Column("payment_id", sa.Uuid(), sa.ForeignKey("payments.id"), nullable=False), sa.Column("razorpay_refund_id", sa.String(64)),
        sa.Column("amount_paise", sa.Integer(), nullable=False), sa.Column("reason", sa.String(300), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="processed"), sa.Column("created_by", sa.String(80), nullable=False),
    )
    op.create_index("ix_refunds_payment_id", "refunds", ["payment_id"])
    op.create_table(
        "payment_links", *_ts(),
        sa.Column("razorpay_payment_link_id", sa.String(64), nullable=False, unique=True), sa.Column("short_url", sa.String(300)),
        sa.Column("amount_paise", sa.Integer(), nullable=False), sa.Column("bill_note", sa.String(200)),
        sa.Column("customer_name", sa.String(80)), sa.Column("customer_phone", sa.String(16)), sa.Column("customer_email", sa.String(120)),
        sa.Column("status", sa.String(16), nullable=False, server_default="created"), sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("linked_order_id", sa.Uuid()), sa.Column("linked_booking_id", sa.Uuid()), sa.Column("created_by", sa.String(80), nullable=False, server_default=""),
    )
    op.create_table(
        "webhook_events", *_ts(),
        sa.Column("razorpay_event_id", sa.String(80), nullable=False, unique=True), sa.Column("event_type", sa.String(40), nullable=False),
    )


def downgrade() -> None:
    for t in ("webhook_events", "payment_links", "refunds", "payments"):
        op.drop_table(t)
