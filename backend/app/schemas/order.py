
from uuid import UUID
from decimal import Decimal
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrderItemResponse(BaseModel):
    id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: UUID
    user_id: UUID
    restaurant_id: str
    status: str
    total_amount: Decimal
    delivery_address: str
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)


class OrderPreviewItem(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderPreviewResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[OrderPreviewItem]
    total_amount: Decimal
    delivery_address: str
    confirmation_id: str
    expires_at: datetime

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=100)

