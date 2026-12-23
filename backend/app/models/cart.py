
import uuid

from sqlalchemy import (
    String,
    ForeignKey,
    Integer,
    CheckConstraint,
    UniqueConstraint,
    Index,
    text
)
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan"
    )

    user: Mapped["User"] = relationship(
        back_populates="carts"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'checked_out', 'abandoned')",
            name="check_cart_status"
        ),
        Index(
            "uq_one_active_cart_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active'")
        )
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    cart_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False
    )

    dish_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    cart: Mapped["Cart"] = relationship(
        back_populates="items"
    )

    dish: Mapped["Dish"] = relationship()

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_cart_item_quantity"
        ),
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="uq_cart_dish"
        )
    )
