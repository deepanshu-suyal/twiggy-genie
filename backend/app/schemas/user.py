
from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, ConfigDict , Field


class UserProfileResponse(BaseModel):
    user_id: UUID
    address: str | None
    city: str
    diet: str
    allergens: list[str]
    default_budget: Decimal

    model_config = ConfigDict(from_attributes=True)

class UserProfileUpdate(BaseModel):
    address: str = Field(min_length=5, max_length=500)

    model_config = ConfigDict(str_strip_whitespace=True)
