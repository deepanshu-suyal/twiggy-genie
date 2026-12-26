
from decimal import Decimal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)
from pydantic import BaseModel, ConfigDict, Field, field_validator
from decimal import Decimal
from uuid import UUID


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


from pydantic import BaseModel, ConfigDict, Field, field_validator


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    diet: str
    allergens: list[str] = Field(default_factory=list, max_length=30)
    city: str
    budget: Decimal = Field(gt=0, le=100000)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.lower()

        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")

        return value

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, value):
        value = value.lower()
        allowed = {"veg", "jain", "eggetarian", "nonveg"}

        if value not in allowed:
            raise ValueError("Invalid diet preference")

        return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID


class MessageResponse(BaseModel):
    message: str
