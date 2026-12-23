from fastapi import APIRouter, Depends , HTTPException
from sqlalchemy.orm import Session
from typing import Optional


from app.database.session import engine
from app.models.restaurant import Restaurant
from app.schemas.restaurant import RestaurantResponse
from app.models.dish import Dish
from app.schemas.menu import MenuResponse
from app.services.restaurant_service import search_restaurants

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])


def get_db():
    with Session(engine) as session:
        yield session


# Get all restaurants with optional filters

@router.get("/", response_model=list[RestaurantResponse])
def get_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return search_restaurants(
        db=db,
        city=city,
        cuisine=cuisine
    )


# Get menu of a particular restaurant
@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def get_restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

     # Step 2: Check restaurant existence
    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Step 3: Fetch restaurant dishes
    dishes = (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant_id)
        .all()
    )
    # Step 4: Return restaurant and menu
    return {
        "restaurant": restaurant,
        "dishes": dishes
    }