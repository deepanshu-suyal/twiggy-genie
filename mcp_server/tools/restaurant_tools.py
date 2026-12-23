
import json

from sqlalchemy.orm import Session

from app.database.session import engine
from app.services.restaurant_service import (
    search_restaurants,
    get_restaurant_menu
)


def register_restaurant_tools(mcp):

    @mcp.tool()
    def search_restaurants_tool(
        city: str | None = None,
        cuisine: str | None = None
    ) -> str:
        """
        Search restaurants by city and cuisine.
        """
        with Session(engine) as db:
            restaurants = search_restaurants(
                db=db,
                city=city,
                cuisine=cuisine
            )

            results = [
                {
                    "id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "cuisine": r.cuisine,
                    "rating": float(r.rating) if r.rating is not None else None,
                    "is_open": r.is_open,
                    "price_band": r.price_band
                }
                for r in restaurants
            ]

        return json.dumps(results, ensure_ascii=False)

    @mcp.tool()
    def get_menu(restaurant_id: str) -> str:
        """
        Get the complete menu of a restaurant.

        Args:
            restaurant_id: Unique ID of the restaurant.
        """
        with Session(engine) as db:
            restaurant, dishes = get_restaurant_menu(
                db=db,
                restaurant_id=restaurant_id
            )

            if not restaurant:
                return json.dumps({
                    "error": "Restaurant not found"
                })

            result = {
                "restaurant": {
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "city": restaurant.city,
                    "cuisine": restaurant.cuisine,
                    "rating": float(restaurant.rating)
                    if restaurant.rating is not None else None,
                    "is_open": restaurant.is_open,
                    "price_band": restaurant.price_band
                },
                "dishes": [
                    {
                        "id": dish.id,
                        "restaurant_id": dish.restaurant_id,
                        "name": dish.name,
                        "veg_type": dish.veg_type,
                        "jain_friendly": dish.jain_friendly,
                        "spice_level": dish.spice_level,
                        "allergens": dish.allergens,
                        "price": float(dish.price),
                        "prep_minutes": dish.prep_minutes,
                        "rating": float(dish.rating)
                        if dish.rating is not None else None
                    }
                    for dish in dishes
                ]
            }

        return json.dumps(result, ensure_ascii=False)
