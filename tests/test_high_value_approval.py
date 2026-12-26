
import pytest
from datetime import datetime, timedelta, timezone
from langchain_core.messages import HumanMessage

from agent import graph


@pytest.mark.asyncio
async def test_high_value_approval_flow(monkeypatch):

    calls = []

    async def fake_call_mcp(tool_name, arguments):
        calls.append((tool_name, arguments))

        if tool_name == "record_order_approval":
            return {"success": True}

        if tool_name == "place_order":
            return {
                "success": True,
                "order_id": "TEST-ORDER-001"
            }

        raise AssertionError(f"Unexpected MCP tool: {tool_name}")

    monkeypatch.setattr(graph, "call_mcp", fake_call_mcp)

    expiry = (
        datetime.now(timezone.utc) + timedelta(minutes=5)
    ).isoformat()

    state = {
        "messages": [HumanMessage(content="confirm order")],
        "pending_confirmation_id": "TEST-CONFIRMATION",
        "pending_order_total": 2500.0,
        "pending_order_expiry": expiry,
        "awaiting_confirmation": True,
        "awaiting_high_value_confirmation": False,
        "user_approved": False,
        "high_value_approved": False,
        "placed_order_id": None,
        "user_profile": None,
    }

    # Stage 1: First approval
    first = await graph.handle_approval(state)

    assert first["awaiting_high_value_confirmation"] is True
    assert first["awaiting_confirmation"] is False
    assert first["user_approved"] is True

    assert len(calls) == 1
    assert calls[0][0] == "record_order_approval"
    assert calls[0][1]["stage"] == "first"

    print("PASS: First approval requires second approval.")

    # Stage 2: Wrong amount
    wrong_state = {
        **state,
        **first,
        "messages": [HumanMessage(content="approve rs 2000")],
    }

    wrong = await graph.handle_approval(wrong_state)

    assert wrong["awaiting_high_value_confirmation"] is True
    assert wrong["high_value_approved"] is False

    # No new MCP calls should occur.
    assert len(calls) == 1

    print("PASS: Wrong amount rejected.")

    # Stage 3: Correct amount
    correct_state = {
        **wrong_state,
        **wrong,
        "messages": [HumanMessage(content="approve rs 2500")],
    }

    correct = await graph.handle_approval(correct_state)

    assert correct.get("placed_order_id") == "TEST-ORDER-001"

    assert calls[-2][0] == "record_order_approval"
    assert calls[-2][1]["stage"] == "high_value"

    assert calls[-1][0] == "place_order"

    print("PASS: Correct amount records second approval.")
    print("PASS: Mocked order placement executed.")
    print("PASS: No real order was placed.")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

