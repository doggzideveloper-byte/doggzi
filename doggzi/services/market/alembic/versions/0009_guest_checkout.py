"""Guest checkout: no OTP wall. Orders can belong to a guest identity (phone_verified flips true
only once a payment is captured for that order) instead of a logged-in user.

Revision ID: 0009
Revises: 0008

Additive only: four new columns on orders, two of them NOT NULL with a default that is correct for
every existing row (is_guest=false, phone_verified=true -- every pre-existing order was placed by a
logged-in, OTP-verified user). Nothing dropped.
"""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("customer_name", sa.String(80)))
    op.add_column("orders", sa.Column("customer_email", sa.String(120)))
    op.add_column("orders", sa.Column("is_guest", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("orders", sa.Column("phone_verified", sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade() -> None:
    # Reversal drops data; ask before running this on a real database.
    op.drop_column("orders", "phone_verified")
    op.drop_column("orders", "is_guest")
    op.drop_column("orders", "customer_email")
    op.drop_column("orders", "customer_name")
