from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import engine
from app.models.dish import Dish
from app.schemas.dish import DishResponse


router = APIRouter(
    prefix="/dishes",
    tags=["Dishes"]
)


def get_db():
    with Session(engine) as session:
        yield session


# Get all dishes with optional filters
@router.get("/", response_model=list[DishResponse])
def get_dishes(
    restaurant_id: str | None = None,
    veg_type: str | None = None,
    jain_friendly: bool | None = None,
    max_price: float | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Dish)

    if restaurant_id:
        query = query.filter(Dish.restaurant_id == restaurant_id)

    if veg_type:
        query = query.filter(Dish.veg_type == veg_type.lower())

    if jain_friendly is not None:
        query = query.filter(Dish.jain_friendly == jain_friendly)

    if max_price is not None:
        query = query.filter(Dish.price <= max_price)

    return query.all()


# Get one dish by ID
@router.get("/{dish_id}", response_model=DishResponse)
def get_dish(
    dish_id: str,
    db: Session = Depends(get_db)
):
    dish = db.query(Dish).filter(Dish.id == dish_id).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    return dish