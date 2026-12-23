from pydantic import BaseModel

from app.schemas.restaurant import RestaurantResponse
from app.schemas.dish import DishResponse


class MenuResponse(BaseModel):
    restaurant: RestaurantResponse
    dishes: list[DishResponse]