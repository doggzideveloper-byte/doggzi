"""Live Razorpay payment for grooming/spa/training bookings (boarding/pickup stay WhatsApp-only,
no payment, and never reach this status machine).

Revision ID: 0007
Revises: 0006

Additive only: three new nullable/defaulted columns, and payment_pending + expired added to the
status check constraint. Every existing row is a pre-payment booking, already requested/further
along, so the new "payment_pending"/"expired" statuses never retroactively apply to it.
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

OLD = ("requested", "confirmed", "completed", "cancelled")
NEW = ("payment_pending", "requested", "confirmed", "completed", "cancelled", "expired")


def upgrade() -> None:
    op.add_column("bookings", sa.Column("payment_mode", sa.String(16), nullable=False, server_default="mock"))
    op.add_column("bookings", sa.Column("razorpay_order_id", sa.String(64)))
    op.add_column("bookings", sa.Column("expires_at", sa.DateTime(timezone=True)))
    op.add_column("bookings", sa.Column("refund_status", sa.String(12), nullable=False, server_default="none"))
    op.add_column("bookings", sa.Column("refunded_paise", sa.Integer()))
    op.add_column("bookings", sa.Column("refunded_at", sa.DateTime(timezone=True)))
    op.add_column("bookings", sa.Column("refund_reason", sa.String(300)))
    op.drop_constraint("ck_bookings_status", "bookings", type_="check")
    op.create_check_constraint("ck_bookings_status", "bookings", "status in (" + ", ".join(repr(v) for v in NEW) + ")")


def downgrade() -> None:
    op.drop_constraint("ck_bookings_status", "bookings", type_="check")
    op.create_check_constraint("ck_bookings_status", "bookings", "status in (" + ", ".join(repr(v) for v in OLD) + ")")
    op.drop_column("bookings", "refund_reason")
    op.drop_column("bookings", "refunded_at")
    op.drop_column("bookings", "refunded_paise")
    op.drop_column("bookings", "refund_status")
    op.drop_column("bookings", "expires_at")
    op.drop_column("bookings", "razorpay_order_id")
    op.drop_column("bookings", "payment_mode")
