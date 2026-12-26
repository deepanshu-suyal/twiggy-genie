# MCP Server Architecture

## 1. Purpose

Twiggy Genie uses the Model Context Protocol (MCP) to expose authenticated food-commerce operations to the Genie agent. The MCP server acts as a tool interface between the agent and the backend's database-backed services.

The tools are grouped by responsibility:

- Restaurant discovery and menu retrieval
- User profile retrieval and delivery-address updates
- Cart operations
- Order preview, approval, placement, tracking, and cancellation

The MCP tool functions call existing backend services where applicable instead of duplicating the core commerce logic.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> A[Genie Agent / LangGraph]
    A --> C[MCP Client]
    C -->|HTTPS + Bearer token| S[MCP Server]
    C -->|Trusted app secret for internal approval flow| S
    S --> T[Registered MCP Tools]
    T --> AU[User Authentication]
    AU --> DB[(PostgreSQL)]
    T --> RS[Backend Service Layer]
    RS --> DB
```

The MCP client forwards the user's bearer token to the MCP server. The server validates that token and resolves the authenticated user before executing user-scoped operations.

## 3. Authentication and Request Context

### User authentication

The MCP tool implementations obtain the `authorization` header from the MCP request context:

```python
authorization = (ctx.headers or {}).get("authorization")
```

They pass this value to `get_authenticated_user(...)` before accessing user-specific data.

The visible authentication helper logic checks that:
- The token has not expired.
- The token has not been revoked.
- The associated user exists and is active.

The helper returns the authenticated user. The tool then passes that user into the corresponding service or scopes its database query to that user.

### Trusted application authentication

`record_order_approval` is a privileged application-flow tool. In addition to the user's bearer token, it checks the `x-twiggy-app-secret` request header against the `TWIGGY_MCP_APP_SECRET` environment variable.

The comparison uses `hmac.compare_digest`. The tool rejects the request if either secret is missing or the values do not match. After this application-level check, it also authenticates the user bearer token.

**Security boundary:** the trusted application secret is intended for the Genie application's internal approval flow. It must remain server-side and must never be placed in frontend code, prompts, logs, or public documentation as a secret value.

## 4. Tool Catalogue

The following catalogue reflects the `@mcp.tool()` functions present in the supplied tool modules.

| Tool | Inputs | Purpose |
|---|---|---|
| `search_restaurants` | Optional `cuisine` | Searches restaurants in the authenticated user's profile city; optional cuisine filter. |
| `get_my_profile` | None | Returns the authenticated user's city, diet, address, allergens, and default budget. |
| `get_menu` | `restaurant_id` | Returns restaurant details and its dishes. |
| `add_to_cart` | `dish_id`, `quantity` | Adds a dish and quantity to the authenticated user's cart. |
| `view_cart` | None | Returns the authenticated user's active cart and subtotal. |
| `clear_cart` | None | Clears the authenticated user's active cart. |
| `update_delivery_address` | `address` | Updates the authenticated user's profile delivery address. |
| `preview_order` | None | Builds an order preview from the authenticated user's cart. |
| `place_order` | `confirmation_id` | Places an order only after the required approval flags have been recorded. |
| `track_order` | `order_id` | Retrieves the status and details of an order belonging to the authenticated user. |
| `cancel_order` | `order_id` | Requests cancellation of an eligible order belonging to the authenticated user. |
| `record_order_approval` | `confirmation_id`, `stage`, optional `approved_amount` | Trusted application-flow operation that records first-stage or high-value approval. |

`advance_order_status` appears in the order module as commented-out code and is **not currently registered as an active MCP tool** in the supplied source.

## 5. Restaurant and Profile Tools

### `search_restaurants`

- Requires the authenticated user's profile to contain a delivery city.
- Uses that saved city as the search location rather than accepting a city from model input.
- Accepts an optional cuisine filter.
- Returns restaurant ID, name, city, cuisine, rating, open status, and price band.
- Returns a structured JSON error if the profile city is missing or a request fails.

This design makes the saved profile city the source of truth for restaurant discovery.

### `get_my_profile`

Returns:
- City
- Diet
- Delivery address
- Allergens
- Default budget

The tool reads the profile associated with the authenticated user. If the profile does not exist, it returns an error result.

### `get_menu`

- Accepts a restaurant ID.
- Authenticates the caller before retrieving the menu.
- Returns restaurant metadata and dish details.
- Dish fields include ID, restaurant ID, name, veg type, Jain-friendly flag, spice level, allergens, price, preparation time, and rating.

## 6. Cart Tools

### `add_to_cart`

- Accepts a dish ID and quantity.
- Rejects quantities less than or equal to zero.
- Authenticates the user and calls the cart service with that user.
- Returns cart ID, status, line items, unit prices, item totals, and subtotal.

### `view_cart`

- Resolves the authenticated user.
- Retrieves that user's cart through the cart service.
- Returns cart ID, status, items, and subtotal.

### `clear_cart`

- Clears the authenticated user's active cart.
- Handles an already-empty cart as a successful outcome.
- Returns a success message and an empty item list.

The cart tools do not accept a user ID from the model. The authenticated request context determines which user's cart is accessed.

## 7. Delivery Address Tool

### `update_delivery_address`

- Trims leading and trailing whitespace.
- Rejects an empty address.
- Rejects addresses longer than 500 characters.
- Authenticates the user through the bearer token.
- Updates the address on that user's profile and commits the database transaction.

The tool returns the updated address on success.

## 8. Order Lifecycle and Approval

The order tools implement a preview-first ordering flow.

```mermaid
sequenceDiagram
    participant User
    participant Agent as Genie Agent
    participant MCP as MCP Server
    participant DB as PostgreSQL

    User->>Agent: Request to order
    Agent->>MCP: preview_order
    MCP->>DB: Read authenticated user's cart
    DB-->>MCP: Cart and item data
    MCP-->>Agent: Preview, total, expiry, confirmation ID
    Agent->>User: Present order details and request approval
    User-->>Agent: Explicit approval
    Agent->>MCP: record_order_approval (trusted app flow)
    MCP->>DB: Record first approval
    DB-->>MCP: Approval result
    MCP-->>Agent: Approval recorded
    alt Total exceeds ₹2,000
        Agent->>User: Request approval of exact amount
        User-->>Agent: Confirm exact amount
        Agent->>MCP: record_order_approval (high_value)
        MCP->>DB: Record high-value approval
        DB-->>MCP: Approval result
        MCP-->>Agent: Approval recorded
    end
    Agent->>MCP: place_order with confirmation ID
    MCP->>DB: Verify approval state and create order
    DB-->>MCP: Created order
    MCP-->>Agent: Order result
    Agent-->>User: Order confirmation
```

### `preview_order`

Creates a preview from the authenticated user's cart and returns:
- Restaurant ID and name
- Items, quantities, unit prices, and subtotals
- Total amount
- Delivery address
- Confirmation ID
- Expiration timestamp
- Whether additional confirmation is required

The tool marks additional confirmation as required when the total exceeds ₹2,000.

### `record_order_approval`

This operation is protected by the trusted application secret as well as the user's bearer token.

Supported stages:

- `first`: records the user's initial approval for the preview.
- `high_value`: records approval of the exact order amount. `approved_amount` is required for this stage and is converted to `Decimal` before being passed to the order service.

Any other stage is rejected.

### `place_order`

The order-placement tool:
1. Requires an MCP authentication context.
2. Authenticates the user.
3. Retrieves the confirmation for that user.
4. Checks that first-stage approval has been recorded.
5. If the total exceeds ₹2,000, checks that high-value approval has also been recorded.
6. Calls the order service to create the order.

The tool returns the created order ID, restaurant ID, status, total, delivery address, and a success message.

The approval checks are performed in the MCP tool before calling the order-creation service. The service also receives the confirmation ID and authenticated user.

### `track_order`

- Parses the supplied order ID as a UUID.
- Authenticates the user.
- Calls the tracking service with both the authenticated user and order ID.
- Returns order status, restaurant, total, and delivery address.

Invalid UUID input produces an explicit invalid-order-ID response.

### `cancel_order`

- Parses the order ID as a UUID.
- Authenticates the user.
- Calls the cancellation service with the authenticated user and order ID.
- Returns the resulting status or a structured error.

The exact cancellation eligibility rules belong to the order service and are not inferred in this document.

## 9. Tool Response and Error Handling

The supplied tool implementations generally serialize results as JSON strings using `json.dumps`.

Common response conventions include:
- `success: true` for successful operations.
- `success: false` with an `error` message for handled failures.
- HTTP exceptions are caught and converted into JSON error results.
- Unexpected exceptions are logged with `logger.exception(...)` and returned as generic error messages.

This avoids exposing internal exception details in ordinary tool responses.

## 10. Data Access Pattern

Most tools follow this pattern:

1. Read request headers from the MCP `Context`.
2. Extract the user's bearer token.
3. Open a SQLAlchemy `Session` using the shared database engine.
4. Resolve the authenticated user.
5. Call a backend service or update the user's profile.
6. Serialize the result as JSON.

The tools reuse backend services such as restaurant search, menu retrieval, cart operations, and order operations. This keeps business rules in the backend service layer rather than embedding all business logic inside the MCP interface.

## 11. Important Security Properties

The supplied code demonstrates these controls:

- **Authenticated user context:** user-scoped tools resolve the user from the bearer token rather than trusting a model-supplied user ID.
- **Token state validation:** expired and revoked tokens are rejected by the authentication helper.
- **Active-user validation:** inactive or missing users are rejected.
- **Profile-derived city:** restaurant search uses the user's saved city.
- **Cart ownership:** cart services receive the authenticated user.
- **Order ownership:** tracking, cancellation, preview, and placement use the authenticated user.
- **Trusted approval flow:** recording order approval requires the server-side application secret and user authentication.
- **High-value approval:** orders above ₹2,000 require a second approval for the exact amount before placement.
- **Confirmation checks:** placement verifies approval state before creating an order.

These properties should also be covered by automated security and integration tests; source-code presence alone does not establish that every scenario has passed.

## 12. Configuration and Deployment Notes

The code references the following environment variable for trusted application authorization:

- `TWIGGY_MCP_APP_SECRET`

The MCP server also uses the shared backend database engine through `app.database.session`.

The deployed MCP endpoint and deployment topology are documented in the project-level system architecture document. Keep all secret values out of this file and out of version control.

## 13. Verification Notes and Scope

This document is based on the supplied source excerpts for:
- `mcp_server/auth.py`
- `mcp_server/tools/restaurant_tools.py`
- `mcp_server/tools/cart_tools.py`
- `mcp_server/tools/order_tools.py`
- `mcp_server/tools/profile_tools.py`

The excerpts show the tool implementations and the visible token-validation checks. They do not, by themselves, prove that every tool is registered in the running server, that every deployment environment is configured correctly, or that all authentication and approval tests pass.

Before declaring the MCP workstream complete, verify at least:
- Missing, malformed, expired, and revoked bearer tokens are rejected.
- Inactive users are rejected.
- One user cannot access another user's cart or orders.
- The trusted application secret is required and correctly configured only on server-side services.
- The evaluation token endpoint works with a fresh user.
- First-stage approval is required for every order.
- Exact-amount approval is required for orders above ₹2,000.
- Expired, reused, or user-mismatched confirmations cannot place an order.
- The running MCP endpoint exposes the intended active tools.

---

*End of MCP Server Architecture.*
