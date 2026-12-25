from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class GenieState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

    selected_restaurant_id: str | None

    pending_confirmation_id: str | None
    pending_order_total: float | None
    pending_order_expiry: str | None

    awaiting_confirmation: bool
    awaiting_high_value_confirmation: bool

    user_approved: bool
    high_value_approved: bool

    placed_order_id: str | None

    # Authenticated user's saved profile
    user_profile: dict | None