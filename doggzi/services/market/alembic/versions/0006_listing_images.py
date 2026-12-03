"""Real marketplace images: listing_images table, Product.barcode (for Open Pet Food Facts import)

Revision ID: 0006
Revises: 0005

Additive only: a new table plus one new nullable column. No rows are deleted. Listing.photo_url/
photo_status/photo_meta are left untouched (older single-photo metadata-only placeholder, kept for
backwards compatibility but superseded by listing_images going forward).
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("barcode", sa.String(14)))
    op.create_index("ix_products_barcode", "products", ["barcode"])
    op.create_table(
        "listing_images",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("listing_id", sa.Uuid(), sa.ForeignKey("listings.id"), nullable=False),
        sa.Column("url", sa.String(300), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="pending"),
        sa.Column("licence", sa.String(80)),
        sa.Column("attribution", sa.String(200)),
    )
    op.create_index("ix_listing_images_listing_id", "listing_images", ["listing_id"])
    op.create_check_constraint("ck_listing_images_source", "listing_images", "source in ('upload','url_import','open_pet_food_facts')")
    op.create_check_constraint("ck_listing_images_status", "listing_images", "status in ('pending','approved','rejected')")


def downgrade() -> None:
    op.drop_constraint("ck_listing_images_status", "listing_images", type_="check")
    op.drop_constraint("ck_listing_images_source", "listing_images", type_="check")
    op.drop_table("listing_images")
    op.drop_index("ix_products_barcode", table_name="products")
    op.drop_column("products", "barcode")
