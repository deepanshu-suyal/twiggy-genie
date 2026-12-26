# API Documentation

## 1. Overview

Twiggy Genie exposes HTTP APIs through its FastAPI backend. The routes documented below are based on the supplied router source excerpts.

The API uses JSON request and response bodies. Protected endpoints use Bearer-token authentication through the backend's `get_current_user` dependency, unless otherwise noted.

**Important scope note:** The supplied PowerShell output could not read `restaurants.py`, `dishes.py`, or `orders.py` because those exact paths do not exist. Their endpoint details are therefore not guessed here. The restaurant, dish, and order router files must be located and inspected before this API reference is considered complete.

## 2. Authentication

Base path: `/api/auth`

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register a user and issue an access token. |
| POST | `/api/auth/login` | Public | Authenticate credentials and issue an access token. |
| POST | `/api/auth/logout` | Bearer token | Revoke the current access token. |
| GET | `/api/auth/me` | Bearer token | Retrieve the current user's profile. |
| PATCH | `/api/auth/me/address` | Bearer token | Update the current user's delivery address. |
| PATCH | `/api/auth/me/preferences` | Bearer token | Update city, diet, allergens, and default budget. |

### POST `/api/auth/register`

Registers a user using a `RegisterRequest` body.

**Success:** HTTP `201 Created`.

Response model: `AuthTokenResponse`.

```json
{
  "access_token": "<issued-token>",
  "token_type": "bearer",
  "user_id": "<user-id>"
}
```

A registration `ValueError` is converted to HTTP `409 Conflict`.

### POST `/api/auth/login`

Accepts a `LoginRequest` body containing credentials.

**Success:** `AuthTokenResponse`.

```json
{
  "access_token": "<issued-token>",
  "token_type": "bearer",
  "user_id": "<user-id>"
}
```

Invalid credentials produce HTTP `401 Unauthorized` with the detail `Invalid email or password`.

### POST `/api/auth/logout`

Requires a Bearer token. The route revokes the supplied token.

**Success:**

```json
{
  "message": "Successfully logged out"
}
```

If the token is invalid or already revoked, the route returns HTTP `401 Unauthorized`.

### GET `/api/auth/me`

Requires a Bearer token.

Response model: `UserProfileResponse`.

The response contains:
- `user_id`
- `email`
- `address`
- `city`
- `diet`
- `allergens`
- `default_budget`

If the user has no profile, the route returns HTTP `404 Not Found`.

### PATCH `/api/auth/me/address`

Requires a Bearer token and a `UserProfileUpdate` request body.

Updates the profile's address and returns the `UserProfileResponse`.

If the profile does not exist, the route returns HTTP `404 Not Found`. Database errors trigger a rollback and are re-raised.

### PATCH `/api/auth/me/preferences`

Requires a Bearer token and a `UserPreferencesUpdate` request body.

Updates:
- `city`
- `diet`
- `allergens`
- `default_budget`

Returns the `UserProfileResponse`. A missing profile returns HTTP `404 Not Found`.

## 3. Cart API

Base path: `/cart`

All supplied cart routes require a Bearer token through `get_current_user`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/cart/` | Retrieve the current user's cart. |
| POST | `/cart/items` | Add a dish to the cart. |
| PATCH | `/cart/items/{dish_id}` | Change the quantity of a cart item. |
| DELETE | `/cart/items/{dish_id}` | Remove a dish from the cart. |

### GET `/cart/`

Response model: `CartResponse`.

Calls the cart service with the database session and authenticated user.

### POST `/cart/items`

Request model: `CartItemCreate`.

Adds the specified dish and quantity to the authenticated user's cart.

Response model: `CartResponse`.

### PATCH `/cart/items/{dish_id}`

Path parameter:
- `dish_id` — dish identifier.

Request model: `CartItemUpdate`.

Changes the quantity of the specified dish in the authenticated user's cart.

Response model: `CartResponse`.

### DELETE `/cart/items/{dish_id}`

Path parameter:
- `dish_id` — dish identifier.

Removes the specified dish from the authenticated user's cart.

Response model: `CartResponse`.

## 4. Genie Chat API

Base path: `/chat`

### POST `/chat/`

<badge color="success">Bearer authentication required</badge>

Accepts a chat message and conversation identifier.

**Request body:**

```json
{
  "message": "Find vegetarian restaurants",
  "conversation_id": "conversation-001"
}
```

Validation:
- `message`: minimum 1 character, maximum 5,000 characters.
- `conversation_id`: minimum 1 character, maximum 100 characters.

The route:
1. Validates the Bearer token and resolves the current user.
2. Builds a thread ID using the authenticated user ID and conversation ID.
3. Sets the user's token in the request-scoped `user_access_token` context variable.
4. Invokes the LangGraph `genie_graph` asynchronously.
5. Extracts the latest AI response.
6. Resets the request-scoped token in a `finally` block.

**Success response:**

```json
{
  "success": true,
  "conversation_id": "conversation-001",
  "response": "Assistant response text",
  "awaiting_confirmation": false,
  "awaiting_high_value_confirmation": false,
  "placed_order_id": null
}
```

If the graph does not produce an assistant response, the route returns a fallback message.

Unexpected processing errors are logged and converted to HTTP `500` with a generic message. Existing `HTTPException` errors are re-raised.

## 5. Evaluation Token API

Base path: `/api/eval`

### POST `/api/eval/token`

The supplied route does not declare a Bearer-token dependency. It accepts an `EvalTokenRequest` body and calls `create_eval_user`.

**Request body:** defined by the `EvalTokenRequest` schema. The exact fields were not included in the supplied router excerpt.

**Response model:** `EvalTokenResponse`.

```json
{
  "token": "<evaluation-token>"
}
```

This endpoint is intended to create an evaluation user/token for automated evaluation. The route implementation shown returns the token created by `create_eval_user`.

## 6. Authentication Convention

Protected routes use FastAPI dependencies such as:

```python
current_user: User = Depends(get_current_user)
```

The client should send the token in the HTTP Authorization header:

```http
Authorization: Bearer <access-token>
```

The chat route also reads the Bearer credentials and passes the current user's token into the request-scoped context used by the agent's MCP calls.

Do not put real tokens in documentation, source control, screenshots, or client-side configuration.

## 7. Router Coverage Still Required

The following requested source paths were not found by the supplied PowerShell command:

- `backend/app/routers/restaurants.py`
- `backend/app/routers/dishes.py`
- `backend/app/routers/orders.py`

Their endpoints, request schemas, response schemas, and authentication requirements are intentionally omitted rather than inferred from service names or previous summaries.

To complete this API reference, locate the actual router filenames and inspect their contents. Also inspect the relevant schema files to document exact request fields and validation constraints.

## 8. Verification Checklist

Before treating this API reference as final, verify:

- Registration returns a usable token and handles duplicate registration.
- Login issues a token for valid credentials and rejects invalid credentials.
- Logout revokes the token.
- Protected endpoints reject missing, invalid, expired, and revoked tokens.
- Profile endpoints enforce authenticated-user isolation.
- Cart endpoints cannot read or modify another user's cart.
- Chat uses the current user's token for MCP requests and isolates conversation thread IDs by user.
- The evaluation token endpoint creates a fresh evaluation user/token as required.
- Restaurant, dish, and order endpoints are added after their actual router files are located.
- OpenAPI documentation matches the deployed API.

---

*End of API Documentation draft. Restaurant, dish, and order route sections remain pending source inspection.*
