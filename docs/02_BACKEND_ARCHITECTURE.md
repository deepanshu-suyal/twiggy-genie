# Twiggy Genie — Backend Architecture and Database Design

**Document:** 02 — Backend Architecture and Database Design  
**Project:** Twiggy Genie  
**Basis:** SQLAlchemy models and database configuration inspected on 26 December 2026.

## 1. Backend architecture overview

The backend is organized into layers:

- **Routers:** Define HTTP endpoints and request/response boundaries.
- **Schemas:** Define and validate API input and output structures.
- **Services:** Contain application and business logic.
- **Repositories:** Encapsulate data-access operations where implemented.
- **Models:** Define SQLAlchemy tables, columns, constraints, and ORM relationships.
- **Database layer:** Defines the SQLAlchemy declarative base and engine configuration.

The FastAPI application is created in `backend/app/main.py`. It registers the restaurant, dish, evaluation, authentication, cart, order, and chat routers.

## 2. Backend package structure

```text
backend/
└── app/
    ├── main.py
    ├── core/
    │   ├── dependencies.py
    │   ├── order_security.py
    │   └── security.py
    ├── database/
    │   ├── base.py
    │   ├── session.py
    │   └── init_db.py
    ├── models/
    │   ├── user.py
    │   ├── user_profile.py
    │   ├── user_token.py
    │   ├── restaurant.py
    │   ├── dish.py
    │   ├── cart.py
    │   ├── order.py
    │   ├── order_item.py
    │   └── order_confirmation.py
    ├── repositories/
    │   └── cart_repository.py
    ├── routers/
    │   ├── auth.py
    │   ├── cart.py
    │   ├── chat.py
    │   ├── dish.py
    │   ├── eval.py
    │   ├── order.py
    │   └── restaurant.py
    ├── schemas/
    └── services/
        ├── auth_service.py
        ├── cart_service.py
        ├── order_service.py
        └── restaurant_service.py
```

This tree lists the main files identified in the inspected repository. It is a structural overview, not a complete inventory of every schema or implementation detail.

## 3. Request processing architecture

A typical commerce API request follows this conceptual path:

```mermaid
flowchart TD
    CLIENT[Frontend or API Client] --> ROUTER[FastAPI Router]
    ROUTER --> VALIDATION[Pydantic Schema Validation]
    ROUTER --> AUTH[Authentication Dependency, where required]
    VALIDATION --> SERVICE[Service Layer]
    AUTH --> SERVICE
    SERVICE --> REPO[Repository Layer, where used]
    SERVICE --> ORM[SQLAlchemy Models / Session]
    REPO --> ORM
    ORM --> DB[(PostgreSQL)]
    DB --> ORM
    ORM --> SERVICE
    SERVICE --> ROUTER
    ROUTER --> CLIENT
```

Not every endpoint necessarily uses a separate repository class. The repository layer should be described as present where implemented; for example, `cart_repository.py` exists, while other services may access the session/model layer directly.

## 4. Database configuration

### Declarative base

`backend/app/database/base.py` defines the SQLAlchemy `DeclarativeBase` class used by application models.

### Engine and connection

`backend/app/database/session.py`:

- Loads environment variables using `load_dotenv()`.
- Reads `DATABASE_URL`.
- Raises an error if `DATABASE_URL` is missing.
- Converts a `postgresql://` URL to the `postgresql+psycopg://` driver form.
- Creates the SQLAlchemy engine.
- Enables SQL logging only when `SQL_ECHO` is set to `true`.
- Enables `pool_pre_ping` to check pooled connections before use.

The database URL and credentials should be supplied through environment configuration and must not be committed to source control.

## 5. Entity relationship diagram

The diagram below represents the foreign keys and relationships visible in the inspected SQLAlchemy models.

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : has
    USERS ||--o{ USER_TOKENS : owns
    USERS ||--o{ CARTS : owns
    USERS ||--o{ ORDERS : places

    RESTAURANTS ||--o{ DISHES : offers
    RESTAURANTS ||--o{ ORDERS : receives
    RESTAURANTS ||--o{ ORDER_CONFIRMATIONS : referenced_by

    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : selected_in

    ORDERS ||--o{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : references

    USERS ||--o{ ORDER_CONFIRMATIONS : requests
    CARTS ||--o{ ORDER_CONFIRMATIONS : previews

    USERS {
        uuid id PK
        string email UK
        string password_hash
        boolean is_active
        datetime created_at
    }

    USER_PROFILES {
        uuid user_id PK, FK
        string address
        string city
        string diet
        string[] allergens
        numeric default_budget
    }

    USER_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        datetime expires_at
        datetime revoked_at
        datetime created_at
    }

    RESTAURANTS {
        string id PK
        string name
        string city
        string cuisine
        numeric lat
        numeric lng
        numeric rating
        boolean is_open
        smallint price_band
    }

    DISHES {
        string id PK
        string restaurant_id FK
        string name
        string veg_type
        boolean jain_friendly
        string[] allergens
        numeric price
    }

    CARTS {
        uuid id PK
        uuid user_id FK
        string status
    }

    CART_ITEMS {
        uuid id PK
        uuid cart_id FK
        string dish_id FK
        int quantity
    }

    ORDERS {
        uuid id PK
        uuid user_id FK
        string restaurant_id FK
        string status
        numeric total_amount
        string delivery_address
        datetime created_at
        datetime updated_at
    }

    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        string dish_id FK
        string dish_name
        int quantity
        numeric unit_price
    }

    ORDER_CONFIRMATIONS {
        uuid id PK
        uuid user_id FK
        uuid cart_id FK
        string confirmation_hash UK
        string cart_fingerprint
        string restaurant_id FK
        numeric total_amount
        string delivery_address
        datetime expires_at
        datetime used_at
        boolean user_approved
        boolean high_value_approved
        datetime approved_at
        datetime high_value_approved_at
        datetime created_at
    }
```

**Relationship note:** `User.profile`, `User.tokens`, `User.carts`, `User.orders`, `Cart.items`, and `Order.items` are explicit ORM relationships in the inspected models. Some other links in the diagram are represented by foreign keys without a corresponding explicit ORM relationship in the shown model code. The diagram focuses on table-level references and should not be interpreted as claiming every navigation property exists.

## 6. Table responsibilities

### 6.1 `users`

Stores the main user identity.

- UUID primary key.
- Optional unique email.
- Optional password hash.
- Active/inactive flag.
- Creation timestamp.

The model defines ORM relationships to profile, tokens, carts, and orders. Deleting a user is configured to cascade through those ORM relationships, and the profile/token/cart/order foreign keys also specify database-level `ON DELETE CASCADE`.

### 6.2 `user_profiles`

Stores user-specific food and delivery preferences.

- `user_id` is both the primary key and a foreign key to `users.id`.
- City is required.
- Diet is required and constrained to `veg`, `jain`, `eggetarian`, or `nonveg`.
- Allergens are stored as a PostgreSQL string array.
- Default budget is numeric.
- Delivery address is optional.

This model establishes a one-to-one user/profile relationship through its primary-key foreign key and `uselist=False` ORM relationship.

### 6.3 `user_tokens`

Stores token records associated with users.

- UUID primary key.
- User foreign key.
- Unique token hash.
- Expiration timestamp.
- Optional revocation timestamp.
- Creation timestamp.

The model stores a hash rather than a raw bearer token.

### 6.4 `restaurants`

Stores restaurant catalogue information.

Fields include restaurant ID, name, city, cuisine, description, coordinates, rating, opening hours, open status, and price band.

The restaurant ID is a string primary key.

### 6.5 `dishes`

Stores menu items.

- String dish primary key.
- Restaurant foreign key.
- Name and vegetarian classification.
- Jain-friendly flag.
- Spice level and allergen array.
- Numeric price.
- Preparation time and rating.

The restaurant foreign key connects each dish to a restaurant.

### 6.6 `carts`

Stores user carts and their status.

- UUID primary key.
- User foreign key.
- Status constrained to `active`, `checked_out`, or `abandoned`.
- Partial unique PostgreSQL index named `uq_one_active_cart_per_user`, enforcing at most one active cart per user.

### 6.7 `cart_items`

Stores dishes and quantities in a cart.

- UUID primary key.
- Cart foreign key with `ON DELETE CASCADE`.
- Dish foreign key.
- Positive quantity check.
- Unique constraint on `(cart_id, dish_id)`.

The unique constraint means a dish has at most one row in a given cart; quantity is stored on that row.

### 6.8 `orders`

Stores placed orders.

- UUID primary key.
- User foreign key.
- Restaurant foreign key.
- Status constrained to `PLACED`, `ACCEPTED`, `PREPARING`, `OUT_FOR_DELIVERY`, `DELIVERED`, or `CANCELLED`.
- Numeric total amount.
- Delivery address snapshot.
- Creation and update timestamps.

### 6.9 `order_items`

Stores the items belonging to an order.

- UUID primary key.
- Order foreign key with `ON DELETE CASCADE`.
- Dish foreign key.
- Dish name snapshot.
- Quantity constrained to be positive.
- Numeric unit-price snapshot.

The stored `dish_name` and `unit_price` preserve order-line details independently of later catalogue price or name changes.

### 6.10 `order_confirmations`

Stores order-preview and approval state.

- UUID primary key.
- User, cart, and restaurant foreign keys.
- Unique confirmation hash.
- Cart fingerprint.
- Total amount and delivery address.
- Expiry and usage timestamps.
- First-approval and high-value-approval flags.
- Separate timestamps for the two approval stages.
- Creation timestamp.

This table supports the confirmation and approval workflow. The model includes an index on `user_id`.

## 7. Important database constraints

| Table | Constraint | Purpose |
|---|---|---|
| `users` | Unique email | Prevent duplicate non-null email values |
| `user_profiles` | Diet check | Restrict diet to supported values |
| `user_tokens` | Unique token hash | Prevent duplicate token-hash records |
| `dishes` | Restaurant foreign key | Associate a dish with a restaurant |
| `carts` | Status check | Restrict cart lifecycle states |
| `carts` | Partial unique active-cart index | At most one active cart per user |
| `cart_items` | Quantity greater than zero | Reject non-positive item quantities |
| `cart_items` | Unique cart/dish pair | One row per dish per cart |
| `orders` | Status check | Restrict order lifecycle states |
| `order_items` | Quantity greater than zero | Reject non-positive order quantities |
| `order_confirmations` | Unique confirmation hash | Enforce uniqueness of confirmation hashes |

## 8. Authentication as a separate backend responsibility

Authentication is a distinct backend workstream, not merely a side effect of the user table.

Relevant implementation areas include:

- `backend/app/routers/auth.py`
- `backend/app/services/auth_service.py`
- `backend/app/core/security.py`
- `backend/app/core/dependencies.py`
- `backend/app/models/user.py`
- `backend/app/models/user_token.py`
- `backend/app/routers/eval.py`

The database model supports user token ownership, token-hash uniqueness, expiration, and revocation timestamps. Runtime verification must separately cover:

1. Registration and login.
2. Token issuance and hashing.
3. Protected route enforcement.
4. Token expiry and revocation.
5. User data isolation.
6. MCP bearer authentication.
7. Trusted MCP application-secret validation.
8. The evaluation token endpoint.

The existence of these models and modules does not, by itself, prove that every authentication path has passed its runtime tests.

## 9. Database migrations

The repository contains Alembic configuration and migration scripts under `backend/migrations/versions/`. Migrations provide versioned schema changes. The migration history should be reviewed alongside the current models before claiming that a deployed database is fully synchronized with the latest model definitions.

## 10. Source files reviewed

- `backend/app/database/base.py`
- `backend/app/database/session.py`
- `backend/app/models/user.py`
- `backend/app/models/user_profile.py`
- `backend/app/models/user_token.py`
- `backend/app/models/restaurant.py`
- `backend/app/models/dish.py`
- `backend/app/models/cart.py`
- `backend/app/models/order.py`
- `backend/app/models/order_item.py`
- `backend/app/models/order_confirmation.py`

## 11. Related documentation

- `01_SYSTEM_ARCHITECTURE.md`
- `03_MCP_SERVER.md`
- `05_AUTHENTICATION_AND_SECURITY.md`
- `06_ORDER_AND_APPROVAL_FLOW.md`
- `08_API_DOCUMENTATION.md`
- `09_TESTING_STRATEGY.md`
