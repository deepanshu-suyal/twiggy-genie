
from decimal import Decimal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


class EvalTokenRequest(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: Decimal = Field(gt=0)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("diet")
    @classmethod
    def check_diet(cls, value):
        allowed = {"veg", "jain", "eggetarian", "nonveg"}

        if value not in allowed:
            raise ValueError(
                "Diet must be veg, jain, eggetarian or nonveg"
            )

        return value


class EvalTokenResponse(BaseModel):
    token: str
