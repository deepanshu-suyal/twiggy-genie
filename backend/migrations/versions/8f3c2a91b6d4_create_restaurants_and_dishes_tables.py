
"""create restaurants and dishes tables"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "8f3c2a91b6d4"
down_revision: Union[str, Sequence[str], None] = "ca0c48ddb9e4"
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.create_table(
        "restaurants",
        sa.Column("id", sa.String(10), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("cuisine", sa.String(80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("lat", sa.Numeric(9, 6), nullable=False),
        sa.Column("lng", sa.Numeric(9, 6), nullable=False),
        sa.Column("rating", sa.Numeric(2, 1), nullable=False),
        sa.Column("open_hours", sa.String(30), nullable=False),
        sa.Column("is_open", sa.Boolean(), nullable=False),
        sa.Column("price_band", sa.SmallInteger(), nullable=False),
    )

    op.create_table(
        "dishes",
        sa.Column("id", sa.String(10), primary_key=True),
        sa.Column("restaurant_id", sa.String(10), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("veg_type", sa.String(20), nullable=False),
        sa.Column("jain_friendly", sa.Boolean(), nullable=False),
        sa.Column("spice_level", sa.SmallInteger(), nullable=False),
        sa.Column(
            "allergens",
            postgresql.ARRAY(sa.String()),
            nullable=False
        ),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("prep_minutes", sa.SmallInteger(), nullable=False),
        sa.Column("rating", sa.Numeric(2, 1), nullable=False),

        sa.ForeignKeyConstraint(
            ["restaurant_id"],
            ["restaurants.id"]
        ),
    )


def downgrade() -> None:

    op.drop_table("dishes")
    op.drop_table("restaurants")
