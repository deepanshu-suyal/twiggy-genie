# Twiggy Genie — System Architecture

## 1. Project Overview

Twiggy Genie is an AI-powered food commerce platform that enables users to discover restaurants, explore menus, manage shopping carts and place food orders through natural-language conversations with an AI assistant.

The project uses the Model Context Protocol (MCP) to connect an AI agent with a remote food-commerce backend. Instead of relying on hardcoded responses, the agent interacts with backend tools to retrieve restaurant information, manage carts and perform order-related operations.

### Core Objectives

- Enable conversational food discovery and ordering.
- Connect AI agents with commerce functionality through MCP.
- Provide authenticated and user-specific operations.
- Ensure explicit user approval before order placement.
- Implement security guardrails and automated evaluation.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite |
| Backend API | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Database migrations | Alembic |
| AI model | Google Gemini |
| Agent orchestration | LangGraph |
| Tool integration | Model Context Protocol |
| MCP transport | Streamable HTTP |
| Testing | Pytest |
| Frontend hosting | Vercel |
| Backend and MCP hosting | Render |
| Database hosting | Neon PostgreSQL |

## 3. High-Level Architecture

The system is divided into four primary application components:

1. Frontend application
2. Commerce backend
3. MCP server
4. Genie AI agent

PostgreSQL provides persistent storage for users, restaurants, dishes, carts, orders and related records.

### Architecture Diagram

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]

    FE --> API[FastAPI Backend]

    API --> AUTH[Authentication]
    API --> SERVICES[Commerce Services]

    SERVICES --> DB[(PostgreSQL Database)]

    API --> AGENT[Genie Agent]

    AGENT --> LG[LangGraph Orchestration]
    LG --> GEMINI[Google Gemini]

    LG --> MCPCLIENT[MCP Client]
    MCPCLIENT --> MCPSERVER[Remote MCP Server]

    MCPSERVER --> MCPTOOLS[MCP Tools]
    MCPTOOLS --> SERVICES

    SERVICES --> DB
```

## 4. Frontend Architecture

The frontend provides the user interface for interacting with Twiggy Genie.

### Responsibilities

- User registration and login.
- Restaurant discovery.
- Menu browsing.
- Conversational interaction with the Genie agent.
- Cart and order interaction.
- Displaying order information and responses.

The frontend communicates with the FastAPI backend through HTTP APIs.

The frontend does not directly access the PostgreSQL database or execute privileged commerce operations.

## 5. Backend Architecture

The backend is implemented using FastAPI and follows a modular architecture.

### Main Layers

**Routers**

Handle incoming HTTP requests, validate input and return responses.

**Schemas**

Define request and response structures and validate API data.

**Services**

Contain application and business logic, including authentication, restaurant discovery, menu operations, cart management and order processing.

**Repositories and Models**

Handle database interaction through SQLAlchemy models and queries.

**Database Layer**

Manages database connections and SQLAlchemy sessions.

### Main Functional Modules

- Authentication and user profiles
- Restaurant discovery
- Menu and dish management
- Shopping cart operations
- Order management
- Order confirmation and approval

## 6. Database Architecture

PostgreSQL is used as the primary persistent database.

SQLAlchemy provides ORM-based database operations, while Alembic manages schema migrations.

### Main Entities

| Entity | Responsibility |
|---|---|
| User | Stores user account information |
| UserToken | Stores hashed authentication tokens and expiry information |
| Restaurant | Stores restaurant details |
| Dish | Stores menu items and pricing |
| Cart | Represents a user's active shopping cart |
| CartItem | Stores selected dishes and quantities |
| Order | Stores placed order information |
| OrderItem | Stores individual items belonging to an order |
| OrderConfirmation | Supports the order preview and approval workflow |

A restaurant can contain multiple dishes. Users have their own carts and orders. Order items reference the relevant dishes and order records.

## 7. Authentication and Authorization

Twiggy Genie uses token-based authentication.

### Authentication Flow

1. A user registers or logs in through the authentication API.
2. The backend verifies credentials.
3. A random access token is generated.
4. The database stores its hash rather than the original token.
5. The client receives the access token.
6. Protected requests include the token in the Authorization header.
7. Backend authentication dependencies validate the token, expiry, revocation status and user account.

### Security Principles

- Password hashing.
- Hashed access-token storage.
- Token expiration and revocation.
- User-specific data access.
- Protected API endpoints.
- Separate MCP application-secret validation.

## 8. MCP Server Architecture

The Model Context Protocol connects the Genie agent with backend commerce capabilities.

The MCP server exposes structured tools that allow the agent to interact with the commerce system.

### Communication Flow

1. The Genie agent receives a user request.
2. LangGraph manages the agent workflow.
3. Gemini determines whether a tool is required.
4. The MCP client sends a tool request to the remote MCP server.
5. The MCP server authenticates the request.
6. The selected tool invokes the appropriate backend service.
7. The result is returned to the agent.
8. The agent generates a conversational response.

### MCP Tools

- `search_restaurants`
- `get_my_profile`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `clear_cart`
- `update_delivery_address`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`
- `record_order_approval`

The exact set of tools exposed to the language model is controlled separately from operations invoked by application logic.

## 9. Genie Agent Architecture

The Genie agent uses LangGraph to manage multi-step conversational workflows.

### Responsibilities

- Understand natural-language requests.
- Identify the appropriate commerce operation.
- Select and invoke available tools.
- Maintain conversation state during execution.
- Interpret tool responses.
- Handle order confirmation workflows.
- Generate user-friendly responses.

### Agent Execution Flow

```mermaid
flowchart TD
    A[User Message] --> B[LangGraph Agent]
    B --> C[Gemini Model]
    C --> D{Tool Required?}

    D -->|Yes| E[MCP Client]
    E --> F[Remote MCP Server]
    F --> G[Commerce Tool]
    G --> H[Tool Result]
    H --> B

    D -->|No| I[Final Response]
    B --> I
```

The agent uses conversation state to manage multi-turn interactions. The current in-memory checkpoint implementation does not provide durable conversation persistence across application restarts.

## 10. Order Approval and Safety Architecture

Order placement is treated as a sensitive operation.

The system separates order preview from final order placement.

### Order Workflow

```mermaid
flowchart TD
    A[User Adds Items to Cart] --> B[Preview Order]
    B --> C[Validate Cart and Prices]
    C --> D[Generate Confirmation]
    D --> E[Present Order Summary]
    E --> F{Explicit User Approval?}

    F -->|No| G[Do Not Place Order]
    F -->|Yes| H{High-Value Order?}

    H -->|Yes| I[Require Exact Amount Approval]
    H -->|No| J[Validate Confirmation]

    I --> K{Amount Matches?}
    K -->|No| G
    K -->|Yes| J

    J --> L[Place Order]
    L --> M[Persist Order]
```

### Safety Mechanisms

- Explicit approval is required before placing an order.
- Order previews are time-limited.
- Confirmation identifiers are protected through hashing.
- Cart fingerprints help detect changes after preview.
- Current prices and restaurant availability are revalidated.
- High-value orders require additional amount-specific approval.
- User ownership is checked during order operations.

The AI model cannot independently authorize an order merely because a tool result or recommendation suggests doing so.

## 11. Security and Guardrails

Security is applied across the frontend, backend, MCP server and agent workflow.

Key mechanisms include:

- Authentication before protected operations.
- Bearer-token validation.
- MCP application-secret validation.
- User-level data isolation.
- HTTPS for remote MCP communication.
- Validation of structured tool inputs.
- Explicit order approval.
- Protection against prompt injection and untrusted tool output.
- Separation of model-facing tools from sensitive application-controlled operations.

## 12. Deployment Architecture

Twiggy Genie uses separate hosting services for its frontend, backend, MCP server and database.

| Component | Hosting |
|---|---|
| Frontend | Vercel |
| FastAPI Backend | Render |
| MCP Server | Render |
| PostgreSQL | Neon |

### Deployment Flow

```mermaid
flowchart TD
    USER[User Browser] --> VERCEL[Vercel Frontend]

    VERCEL --> RENDER[Render FastAPI Backend]

    RENDER --> NEON[(Neon PostgreSQL)]

    RENDER --> MCP[Render MCP Server]

    MCP --> NEON

    MCP --> AGENT[Agent Tool Execution]
```

Environment variables are used to configure database connections, API credentials, service URLs and application secrets.

Sensitive credentials must not be committed to the public repository.

## 13. Testing and Evaluation

Pytest is used for automated testing.

The testing strategy includes:

- Agent unit tests.
- Authentication and security tests.
- Order approval tests.
- Prompt-injection tests.
- Backend API tests.
- MCP-related integration tests.

The evaluation framework measures agent behavior, tool execution, response quality and guardrail compliance.

Automated test success and evaluation scores are treated as separate measurements.

## 14. Known Limitations and Future Improvements

Potential improvements include:

- Durable conversation memory.
- More extensive live end-to-end testing.
- Stronger production observability.
- Additional payment integration.
- More comprehensive failure recovery.
- Expanded evaluation datasets.
- Automated CI/CD test execution.

These improvements can be introduced without changing the core separation between the frontend, commerce backend, MCP server and AI agent.

## 15. Project Links

- GitHub Repository: https://github.com/deepanshu-suyal/twiggy-genie
- Frontend: https://twiggy-genie-kappa-umber.vercel.app/
- Backend: https://twiggy-genie-43qq.onrender.com
- MCP Server: https://twiggy-genie-mcp-ij7a.onrender.com

---

**Project:** Twiggy Genie  
**Category:** AI Engineering / Agentic AI / MCP  
**Architecture:** AI Agent + MCP + Commerce Backend  
**Status:** Deployed prototype
