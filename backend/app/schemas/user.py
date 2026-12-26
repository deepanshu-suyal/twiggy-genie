
from uuid import UUID
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class UserProfileResponse(BaseModel):
    user_id: UUID
    email: str | None = None
    address: str | None
    city: str
    diet: str
    allergens: list[str]
    default_budget: Decimal

    model_config = ConfigDict(from_attributes=True)


class UserProfileUpdate(BaseModel):
    address: str = Field(min_length=5, max_length=500)

    model_config = ConfigDict(str_strip_whitespace=True)


class UserPreferencesUpdate(BaseModel):
    city: str
    diet: str
    allergens: list[str] = Field(default_factory=list, max_length=30)
    default_budget: Decimal = Field(gt=0, le=100000)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value):
        value = value.lower()
        allowed = {"veg", "jain", "eggetarian", "nonveg"}

        if value not in allowed:
            raise ValueError(
                "Diet must be veg, jain, eggetarian or nonveg"
            )

        return value

    @field_validator("city")
    @classmethod
    def validate_city(cls, value):
        allowed = {
            "Bengaluru",
            "Mumbai",
            "Delhi",
            "Hyderabad",
            "Chennai",
            "Pune"
        }

        normalized = value.strip().title()

        # Preserve the correct spelling of Bengaluru.
        if value.strip().lower() == "bengaluru":
            normalized = "Bengaluru"

        if normalized not in allowed:
            raise ValueError(
                "City must be Bengaluru, Mumbai, Delhi, Hyderabad, Chennai or Pune"
            )

        return normalized

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, values):
        cleaned = []

        for allergen in values:
            allergen = allergen.strip().lower()

            if not allergen:
                continue

            if len(allergen) > 50:
                raise ValueError(
                    "Each allergen must be 50 characters or fewer"
                )

            if allergen not in cleaned:
                cleaned.append(allergen)

        return cleaned
