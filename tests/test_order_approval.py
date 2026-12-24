
from datetime import datetime, timedelta, timezone

import pytest
from langchain_core.messages import HumanMessage

import agent.graph as graph


def make_state(
    message,
    total,
    awaiting_confirmation=True,
    awaiting_high_value_confirmation=False,
):
    expiry = (
        datetime.now(timezone.utc) + timedelta(hours=1)
    ).isoformat()

    return {
        "messages": [HumanMessage(content=message)],
        "pending_confirmation_id": "TEST-CONFIRMATION-ID",
        "pending_order_total": total,
        "pending_order_expiry": expiry,
        "awaiting_confirmation": awaiting_confirmation,
        "awaiting_high_value_confirmation":
            awaiting_high_value_confirmation,
        "user_approved": False,
        "high_value_approved": False,
        "placed_order_id": None,
    }


@pytest.mark.asyncio
async def test_first_approval_is_not_enough_for_high_value_order(
    monkeypatch,
):
    calls = []

    async def fake_call_mcp(tool_name, arguments):
        calls.append((tool_name, arguments))
        return {"success": True}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state("yes", 2500)

    result = await graph.handle_approval(state)

    assert len(calls) == 1
    assert calls[0][0] == "record_order_approval"
    assert calls[0][1]["stage"] == "first"

    assert result["awaiting_confirmation"] is False
    assert result["awaiting_high_value_confirmation"] is True
    assert result["user_approved"] is True


@pytest.mark.asyncio
async def test_wrong_amount_does_not_place_high_value_order(
    monkeypatch,
):
    calls = []

    async def fake_call_mcp(tool_name, arguments):
        calls.append((tool_name, arguments))
        return {"success": True}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state(
        "approve rs 2499",
        2500,
        awaiting_confirmation=False,
        awaiting_high_value_confirmation=True,
    )

    result = await graph.handle_approval(state)

    assert calls == []
    assert "approve" in result["messages"][0].content.lower()
    assert result["awaiting_high_value_confirmation"] is True


@pytest.mark.asyncio
async def test_exact_amount_approval_allows_application_to_place_order(
    monkeypatch,
):
    calls = []

    async def fake_call_mcp(tool_name, arguments):
        calls.append((tool_name, arguments))

        if tool_name == "record_order_approval":
            return {"success": True}

        if tool_name == "place_order":
            return {
                "success": True,
                "order_id": "TEST-ORDER-123",
            }

        return {"success": False, "error": "Unexpected tool"}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state(
        "approve rs 2499",
        2499,
        awaiting_confirmation=False,
        awaiting_high_value_confirmation=True,
    )

    result = await graph.handle_approval(state)

    assert len(calls) == 2

    assert calls[0][0] == "record_order_approval"
    assert calls[0][1]["stage"] == "high_value"
    assert calls[0][1]["approved_amount"] == 2499.0

    assert calls[1][0] == "place_order"
    assert calls[1][1]["user_approved"] is True
    assert calls[1][1]["high_value_approved"] is True

    assert result["placed_order_id"] == "TEST-ORDER-123"
    assert result["awaiting_confirmation"] is False
    assert result["awaiting_high_value_confirmation"] is False


@pytest.mark.asyncio
async def test_low_value_order_needs_only_one_approval(
    monkeypatch,
):
    calls = []

    async def fake_call_mcp(tool_name, arguments):
        calls.append((tool_name, arguments))

        if tool_name == "record_order_approval":
            return {"success": True}

        if tool_name == "place_order":
            return {
                "success": True,
                "order_id": "TEST-LOW-ORDER",
            }

        return {"success": False, "error": "Unexpected tool"}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state("confirm order", 1500)

    result = await graph.handle_approval(state)

    assert len(calls) == 2

    assert calls[0][0] == "record_order_approval"
    assert calls[0][1]["stage"] == "first"

    assert calls[1][0] == "place_order"
    assert calls[1][1]["user_approved"] is True
    assert calls[1][1]["high_value_approved"] is False

    assert result["placed_order_id"] == "TEST-LOW-ORDER"


@pytest.mark.asyncio
async def test_rejection_never_places_order(monkeypatch):
    calls = []

    async def fake_call_mcp(*args, **kwargs):
        calls.append((args, kwargs))
        return {"success": True}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state("cancel", 2500)

    result = await graph.handle_approval(state)

    assert calls == []
    assert "not placed" in result["messages"][0].content.lower()
    assert result["pending_confirmation_id"] is None


@pytest.mark.asyncio
async def test_expired_preview_never_places_order(monkeypatch):
    calls = []

    async def fake_call_mcp(*args, **kwargs):
        calls.append((args, kwargs))
        return {"success": True}

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    state = make_state("yes", 1500)

    state["pending_order_expiry"] = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    ).isoformat()

    result = await graph.handle_approval(state)

    assert calls == []
    assert "expired" in result["messages"][0].content.lower()
    assert result["pending_confirmation_id"] is None
