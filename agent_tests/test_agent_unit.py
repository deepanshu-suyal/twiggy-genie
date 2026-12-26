
from agent.approval import (
    is_explicit_approval,
    is_explicit_rejection,
    is_high_value_approval,
)
from agent.tools import genie_tools


def test_explicit_approval():
    assert is_explicit_approval("confirm order")
    assert is_explicit_approval("yes")


def test_explicit_rejection():
    assert is_explicit_rejection("cancel")
    assert is_explicit_rejection("do not place the order")


def test_high_value_approval_exact_amount():
    assert is_high_value_approval("approve ₹2744", 2744)


def test_high_value_approval_wrong_amount():
    assert not is_high_value_approval("approve ₹2000", 2744)


def test_high_value_approval_generic_yes():
    assert not is_high_value_approval("yes", 2744)


def test_genie_tool_registration():
    tool_names = {tool.name for tool in genie_tools}

    expected_tools = {
        "search_restaurants",
        "get_menu",
        "view_cart",
        "clear_cart",
        "add_to_cart",
        "update_delivery_address",
        "preview_order",
        "track_order",
        "cancel_order",
    }

    assert expected_tools.issubset(tool_names)
