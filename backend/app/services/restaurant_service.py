
from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant

from app.models.dish import Dish


def search_restaurants(
    db: Session,
    city: str | None = None,
    cuisine: str | None = None
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(Restaurant.city.ilike(city))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(cuisine))

    return query.all()




def get_restaurant_menu(db: Session, restaurant_id: str):
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if not restaurant:
        return None, []

    dishes = (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant_id)
        .all()
    )

    return restaurant, dishes