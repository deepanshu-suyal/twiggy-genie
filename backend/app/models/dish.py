from sqlalchemy import (
    String,
    Boolean,
    SmallInteger,
    Numeric,
    ForeignKey,
    ARRAY,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)

    restaurant_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)

    veg_type: Mapped[str] = mapped_column(String(20), nullable=False)

    jain_friendly: Mapped[bool] = mapped_column(Boolean, default=False)

    spice_level: Mapped[int] = mapped_column(SmallInteger)

    allergens: Mapped[list[str]] = mapped_column(ARRAY(String))

    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    prep_minutes: Mapped[int] = mapped_column(SmallInteger)

    rating: Mapped[float] = mapped_column(Numeric(2, 1))
