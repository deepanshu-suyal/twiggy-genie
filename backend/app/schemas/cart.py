
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CartItemCreate(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, gt=0)


class CartItemUpdate(BaseModel):
    quantity: int = Field(gt=0)


class CartItemResponse(BaseModel):
    id: UUID
    dish_id: str
    quantity: int

    model_config = ConfigDict(from_attributes=True)


class CartResponse(BaseModel):
    id: UUID
    user_id: UUID
    status: str
    items: list[CartItemResponse]

    model_config = ConfigDict(from_attributes=True)
