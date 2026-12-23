from pydantic import BaseModel


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float

    model_config = {"from_attributes": True}