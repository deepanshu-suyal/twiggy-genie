
"""add approval fields to order confirmations"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d7a91c4e2b10"
down_revision: Union[str, Sequence[str], None] = "c933dd154fe1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "order_confirmations",
        sa.Column(
            "user_approved",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    op.add_column(
        "order_confirmations",
        sa.Column(
            "high_value_approved",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    op.add_column(
        "order_confirmations",
        sa.Column(
            "approved_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.add_column(
        "order_confirmations",
        sa.Column(
            "high_value_approved_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )


def downgrade() -> None:
    op.drop_column("order_confirmations", "high_value_approved_at")
    op.drop_column("order_confirmations", "approved_at")
    op.drop_column("order_confirmations", "high_value_approved")
    op.drop_column("order_confirmations", "user_approved")
