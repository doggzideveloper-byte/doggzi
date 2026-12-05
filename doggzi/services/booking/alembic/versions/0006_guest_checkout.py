"""Guest checkout: no OTP wall. Bookings can belong to a guest identity (phone_verified flips true
once the provider collects payment) instead of a logged-in user.

Revision ID: 0006
Revises: 0005

Additive only: four new columns on bookings, two of them NOT NULL with a default that is correct for
every existing row (is_guest=false, phone_verified=true -- every pre-existing booking was requested by
a logged-in, OTP-verified user). Nothing dropped.
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("customer_name", sa.String(80)))
    op.add_column("bookings", sa.Column("customer_email", sa.String(120)))
    op.add_column("bookings", sa.Column("is_guest", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("bookings", sa.Column("phone_verified", sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade() -> None:
    # Reversal drops data; ask before running this on a real database.
    op.drop_column("bookings", "phone_verified")
    op.drop_column("bookings", "is_guest")
    op.drop_column("bookings", "customer_email")
    op.drop_column("bookings", "customer_name")
