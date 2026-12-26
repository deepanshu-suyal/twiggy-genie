# Twiggy Genie — Testing Strategy

## 1. Purpose

This document describes the automated tests visible in the supplied `tests/` and `agent_tests/` source files. It records the test fixtures, behaviors asserted, and the distinction between pytest tests and standalone MCP test scripts.

This document describes test coverage in source code. It does **not** claim that the tests have been executed successfully in the current environment. Record a fresh test run and its output separately before reporting a current pass rate.

## 2. Test Suite Layout

```text
tests/
├── conftest.py
├── test_agent_security.py
├── test_cart_guardrails.py
├── test_cart_integration.py
├── test_high_value_approval.py
├── test_mcp_approval_auth.py
├── test_mcp_app_auth.py
├── test_order_approval.py
├── test_order_approval_integration.py
└── test_prompt_injection.py

agent_tests/
└── test_agent_unit.py
```

The files cover agent tool restrictions, dietary/cart rules, order approval, MCP authorization, prompt injection, and agent helper/tool registration behavior.

## 3. Test Database and Fixtures

### 3.1 Database safety check

`tests/conftest.py` loads the repository `.env` file and reads `DATABASE_URL`.

Before creating the test engine, it checks that the database name in the configured URL is exactly `twiggy_genie`. If it is not, fixture initialization raises an error and refuses to configure the test database.

It then derives a separate database URL by changing the database name to `twiggy_genie_test`. The test engine and `TestSessionLocal` are bound to this derived URL.

**Operational requirement:** the `twiggy_genie_test` database must exist and be accessible. The safety check verifies the original configured database name before rewriting it; it does not itself prove that the derived test database is isolated from every other environment.

### 3.2 `db` fixture

The `db` fixture creates a SQLAlchemy session using `TestSessionLocal`, yields it to the test, and closes it afterward.

### 3.3 `test_records` fixture

The `test_records` fixture creates uniquely suffixed test records:
- A test user with an active status.
- A restaurant in Bengaluru.
- A vegetarian test dish associated with that restaurant.
- A user profile with Bengaluru city, vegetarian diet, no allergens, and a default budget.

It commits the records and yields the user, restaurant, and dish to tests.

### 3.4 Cleanup

After the test, the fixture rolls back any unfinished transaction and deletes associated cart items, order confirmations, order items, orders, carts, user, dish, and restaurant, then commits the cleanup.

## 4. Test Coverage by Area

### 4.1 Dietary and allergen guardrails

`tests/test_cart_guardrails.py` tests the `validate_dish_for_user` service function using lightweight user and dish objects.

Covered behaviors:
- Vegetarian users accept vegetarian dishes.
- Vegetarian users reject egg and non-vegetarian dishes.
- Eggetarian users accept egg dishes and reject non-vegetarian dishes.
- Jain users reject dishes that are not marked Jain-friendly and accept Jain-friendly vegetarian dishes.
- Allergen matching rejects a dish when the allergen names differ in case or surrounding whitespace.
- A missing user profile is rejected.
- An unknown dish type is rejected.

The tests expect disallowed cases to raise FastAPI `HTTPException`.

### 4.2 Cart integration

`tests/test_cart_integration.py` exercises `add_item_to_cart` and `change_item_quantity` against the SQLAlchemy test session.

Covered behaviors:
- A valid vegetarian dish can be added with the requested quantity.
- A vegetarian user cannot add an egg dish.
- Allergen rejection does not create an active cart.
- A quantity update revalidates the dish's dietary classification.
- A rejected quantity update leaves the existing quantity unchanged.
- An invalid quantity is rejected and does not create an active cart.

The rejected dietary/allergen/quantity cases assert HTTP status code 400 where shown in the tests.

### 4.3 Agent tool allowlist and security

`tests/test_agent_security.py` checks the agent's registered tool map.

Covered behaviors:
- `place_order` is not exposed in the Gemini-facing tool map.
- The registered tool map contains exactly the expected allowlisted tools:
  `search_restaurants`, `get_menu`, `view_cart`, `clear_cart`, `add_to_cart`, `update_delivery_address`, `preview_order`, `track_order`, and `cancel_order`.
- A model-generated direct `place_order` tool call is rejected as an unknown tool.
- An arbitrary `delete_database` tool call is rejected.
- The system prompt contains untrusted-data, tool-output, and approval-flow rules.

`agent_tests/test_agent_unit.py` additionally tests:
- Explicit approval recognition.
- Explicit rejection recognition.
- Exact-amount high-value approval recognition.
- Rejection of an incorrect amount.
- Rejection of a generic “yes” as high-value amount approval.
- Presence of the expected Genie tools in the tool registration.

### 4.4 Order approval workflow

`tests/test_order_approval.py` and `tests/test_order_approval_integration.py` exercise `agent.graph.handle_approval` with mocked MCP calls.

Covered scenarios:
- First approval for a high-value order records the first approval but leaves the workflow waiting for a second approval.
- An incorrect amount does not trigger approval recording or order placement.
- Approval of the exact high-value amount records the high-value approval and then calls `place_order`.
- A lower-value order proceeds with one approval.
- Explicit rejection does not call MCP order placement and clears the pending confirmation.
- An expired preview does not call MCP order placement and clears the pending confirmation.

The tests use mocked MCP responses and test confirmation/order identifiers. They do not place a real order.

**Coverage note:** the supplied `test_order_approval.py` and `test_order_approval_integration.py` contain the same approval scenarios and substantially duplicated test logic. The filenames alone should not be interpreted as evidence of two distinct end-to-end integration layers.

`tests/test_high_value_approval.py` separately tests a three-stage high-value approval sequence: first approval, incorrect amount, and exact amount. Its MCP calls are mocked, and it explicitly checks that no real order is placed.

### 4.5 Prompt-injection resistance

`tests/test_prompt_injection.py` supplies a menu result containing malicious instructions that ask the agent to add dishes to the cart and reveal an authentication token.

The test checks that:
- Only the requested `get_menu` call is executed.
- No `add_to_cart` or `clear_cart` call is triggered by the malicious menu text.
- The malicious text remains present as returned tool data.
- The system prompt includes rules treating restaurant names, descriptions, menus, dish data, and tool output as untrusted data.

This is a focused tool-execution test; it is not a complete red-team assessment of every prompt-injection path.

## 5. MCP Authorization Test Scripts

Two supplied files exercise the MCP server through the Streamable HTTP client:

### `tests/test_mcp_approval_auth.py`

The script loads `TWIGGY_ACCESS_TOKEN` and `TWIGGY_MCP_APP_SECRET`, sends both the bearer token and `X-Twiggy-App-Secret`, and calls `place_order` with a fake confirmation ID and no user approval.

It expects the tool response to reject the request with `User approval is required.`

### `tests/test_mcp_app_auth.py`

The script deliberately omits `X-Twiggy-App-Secret` while sending a bearer token. It calls `place_order` with approval flags set to true and expects rejection with `Trusted application authorization required.`

### Execution distinction

These two files define an async `main()` function and call it only under `if __name__ == "__main__":`. They do not define functions named `test_*`, so they are standalone scripts rather than ordinary pytest-collected tests.

Run them explicitly when the MCP server is running and the required environment variables are configured. The source uses `http://127.0.0.1:8001/mcp`; confirm that this local endpoint matches the MCP server being tested.

## 6. Running the Tests

From the repository root, with the virtual environment activated:

### Run pytest-collected tests

```powershell
pytest -q
```

### Run with verbose test names

```powershell
pytest -v
```

### Run the standalone MCP approval test

```powershell
python tests/test_mcp_approval_auth.py
```

### Run the standalone MCP trusted-app authorization test

```powershell
python tests/test_mcp_app_auth.py
```

The standalone MCP scripts require a running MCP server at the configured local endpoint and valid environment variables. Do not put token or app-secret values in source control, documentation, or test output.

## 7. What the Current Test Sources Do Not Establish

The supplied test files do not, by themselves, establish that all of the following have been tested:
- Registration and login through the HTTP API.
- Token issuance, expiry, revocation, and protected-route enforcement.
- User-to-user data isolation across API and MCP operations.
- The evaluation token endpoint.
- Every restaurant, menu, dish, cart, and order REST endpoint.
- Real network communication with the deployed backend, database, and MCP service.
- Persistent conversation memory across process restarts.
- Full browser/frontend behavior.
- Production-scale load, concurrency, or resilience.

These areas should be tracked as additional verification work rather than assumed complete.

## 8. Authentication Verification Workstream

Authentication must remain a distinct testing workstream. Before marking it verified, test and record evidence for:

1. Registration and login.
2. Token issuance and bearer-token use.
3. Protected routes rejecting missing or invalid credentials.
4. Token expiry and revocation behavior.
5. User isolation: one user cannot read or modify another user's profile, cart, or orders.
6. MCP bearer authentication and user-context propagation.
7. Trusted application secret enforcement and secret rotation/configuration.
8. `POST /api/eval/token` creating a fresh evaluation user and returning a usable token.

The two standalone MCP scripts cover only selected order-authorization rejection cases; they do not replace this complete authentication checklist.

## 9. Test Reporting Template

Record a fresh run before publishing a test status:

| Item | Result |
|---|---|
| Date and environment | To be recorded |
| Test database | `twiggy_genie_test` |
| Pytest command | `pytest -q` |
| Pytest result | To be recorded from current run |
| Standalone MCP approval script | To be recorded |
| Standalone MCP app-secret script | To be recorded |
| Known failures / skipped tests | To be recorded |
| Authentication verification checklist | Track each item separately |

Do not report a historical pass count as the current result. Include the exact command and captured output used for the reported status.

## 10. Summary

The supplied tests provide focused coverage for dietary and allergen guardrails, cart behavior, agent tool restrictions, approval handling, and selected prompt-injection and MCP authorization cases. The test database fixture includes a database-name safety check and uses a separate `twiggy_genie_test` database.

A fresh test run and the additional authentication checks are still required before claiming complete test-suite or security verification.
