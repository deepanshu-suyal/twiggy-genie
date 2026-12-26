# Twiggy Genie — System Architecture

**Document:** 01 — System Architecture  
**Project:** Twiggy Genie  
**Basis:** Repository entry points inspected on 26 December 2026.

## 1. System overview

Twiggy Genie is an AI-powered food commerce application. It combines a React frontend, a FastAPI backend, a LangGraph conversational agent, and a separate Model Context Protocol (MCP) server.

The FastAPI application provides the user-facing HTTP API, authentication, commerce endpoints, and Genie chat endpoint. The chat endpoint invokes the LangGraph agent. The agent uses Gemini for reasoning and calls business capabilities through MCP tools. The MCP server exposes restaurant, cart, order, and profile operations.

PostgreSQL is used for application data. The exact database access path for each MCP tool is implemented in its individual tool module.

## 2. High-level architecture

```mermaid
flowchart TB
    U[User] --> FE[React + Vite Frontend]
    FE -->|HTTPS REST| API[FastAPI Application]
    API --> AUTH[Authentication and User Context]
    API --> COMMERCE[Commerce API Routers]
    API --> CHAT[Genie Chat Router]
    CHAT --> GRAPH[LangGraph Agent]
    GRAPH --> GEMINI[Gemini Model]
    GRAPH --> TOOLS[Agent Tool Wrappers]
    TOOLS -->|MCP Streamable HTTP| MCP[MCP Server]
    MCP --> RT[Restaurant Tools]
    MCP --> CT[Cart Tools]
    MCP --> OT[Order Tools]
    MCP --> PT[Profile Tools]
    COMMERCE --> DB[(PostgreSQL)]
    RT --> DB
    CT --> DB
    OT --> DB
    PT --> DB
    AUTH -. validates identity .-> DB
    GRAPH --> MEM[MemorySaver Checkpointer]
```

**Diagram notes**

- The frontend communicates with FastAPI.
- The FastAPI chat router invokes the compiled LangGraph graph.
- The graph uses Gemini and application-defined tools.
- Agent tool wrappers connect to the MCP server over Streamable HTTP.
- The MCP server registers restaurant, cart, order, and profile tool groups.
- `MemorySaver` is the in-memory graph checkpointer currently configured in `agent/graph.py`; it is not durable conversation storage across process restarts.

## 3. Main components

| Component | Repository location | Responsibility |
|---|---|---|
| Frontend | `frontend/` | React user interface built with Vite |
| API application | `backend/app/main.py` | Creates FastAPI app, configures CORS, registers routers |
| Authentication | `backend/app/routers/auth.py`, `backend/app/core/` | Authentication and request identity validation |
| Commerce API | `backend/app/routers/` | Restaurant, dish, cart, order, evaluation, and chat endpoints |
| Services | `backend/app/services/` | Authentication, cart, order, and restaurant business logic |
| Repositories | `backend/app/repositories/` | Data access operations |
| Models | `backend/app/models/` | SQLAlchemy application models |
| Agent | `agent/` | LangGraph state, reasoning, tool wrappers, MCP client, request context |
| MCP server | `mcp_server/` | Registers and serves MCP tools over Streamable HTTP |
| Dataset | `dataset/` | Restaurant, dish, and intent data files |
| Tests | `tests/`, `agent_tests/` | Automated tests |
| Evaluation | `evaluation/`, `scripts/` | Evaluation cases, runners, analysis, and reports |

## 4. FastAPI application

The entry point is `backend/app/main.py`. It creates the FastAPI application named **Twiggy Genie API**, configures CORS, exposes a root health/home endpoint, and registers the restaurant, dish, evaluation, authentication, cart, order, and chat routers.

The frontend origin is read from `FRONTEND_ORIGIN`. Local Vite origins are also allowed by the current CORS configuration.

The chat router is mounted at `/chat` and defines a POST endpoint at `/chat/`.

## 5. Conversational request flow

This flow is based on `backend/app/routers/chat.py`, `agent/graph.py`, `agent/tools.py`, and `agent/mcp_client.py`.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React Frontend
    participant API as FastAPI Chat Router
    participant Auth as User Authentication
    participant Graph as LangGraph
    participant LLM as Gemini
    participant Wrapper as Agent Tool Wrapper
    participant MCP as MCP Server
    participant DB as PostgreSQL

    User->>UI: Send message
    UI->>API: POST /chat/ with bearer token
    API->>Auth: Validate current user
    Auth-->>API: Authenticated user
    API->>API: Build user-scoped thread ID
    API->>Graph: Invoke graph with HumanMessage
    Graph->>LLM: Reason over conversation and profile context
    LLM-->>Graph: Response or tool call
    opt Model requests a tool
        Graph->>Wrapper: Execute selected tool
        Wrapper->>MCP: Streamable HTTP call + credentials
        MCP->>DB: Authenticated application operation
        DB-->>MCP: Operation result
        MCP-->>Wrapper: Tool result
        Wrapper-->>Graph: Parsed tool response
        Graph->>LLM: Continue reasoning with tool result
        LLM-->>Graph: Assistant response
    end
    Graph-->>API: Updated graph state
    API-->>UI: Response and approval state
    UI-->>User: Display assistant response
```

### Request identity and conversation isolation

The chat endpoint:
1. Requires HTTP bearer credentials.
2. Resolves the current user using `get_current_user`.
3. Builds a thread ID in the form `user_id:conversation_id`.
4. Places the bearer token in the `user_access_token` ContextVar for the duration of the request.
5. Invokes the graph.
6. Resets the ContextVar in a `finally` block.

This makes the graph thread identifier user-scoped and provides the user token to the agent's MCP tool-call path.

## 6. Agent and MCP communication

The MCP client in `agent/mcp_client.py` uses the MCP Python client with Streamable HTTP transport. Its HTTP client sends:
- `Authorization: Bearer <user token>`
- `X-Twiggy-App-Secret: <application secret>`

The server in `mcp_server/server.py` registers four tool groups: restaurant, cart, order, and profile. It also exposes the `twiggy_status` health tool.

The LangChain tool wrappers in `agent/tools.py` call MCP tools. The user bearer token is obtained from the request-scoped ContextVar rather than from model-generated arguments.

## 7. Order preview and approval flow

Order placement is application-controlled. The graph handles approval in `agent/graph.py`; the model does not receive direct control of the private confirmation identifier or directly execute final order placement.

```mermaid
flowchart TD
    A[User requests order preview] --> B[Agent invokes preview_order]
    B --> C[Backend prepares preview and confirmation]
    C --> D[Graph stores confirmation ID, total and expiry]
    D --> E[User receives order summary]
    E --> F{Preview still valid?}
    F -->|No| X[Prepare a new preview]
    F -->|Yes| G{Explicit first approval?}
    G -->|No| H[Wait, clarify or cancel]
    G -->|Yes| I[Application records first approval]
    I --> J{Total greater than ₹2,000?}
    J -->|No| K[Application invokes place_order]
    J -->|Yes| L[Wait for amount-specific second approval]
    L --> M{Exact amount approval valid?}
    M -->|No| H
    M -->|Yes| N[Application records high-value approval]
    N --> K
    K --> O[Return order result]
```

The current graph logic implements:
- A first explicit approval for all orders.
- A second amount-specific approval when the order total is greater than ₹2,000.
- Preview expiry checking before approval is processed.
- Explicit rejection handling.
- Application-controlled calls to `record_order_approval` and `place_order`.
- Removal of the private confirmation ID from the model-facing preview result.

The backend and MCP tool implementations enforce additional confirmation and authentication rules. Their detailed checks belong in the dedicated security and order-flow documents.

## 8. Conversation state

`agent/graph.py` compiles the LangGraph workflow with `MemorySaver`. This provides checkpointing in the running process. The inspected configuration does not establish durable persistence across application restarts. The chat endpoint uses the user-scoped thread ID to identify a conversation.

## 9. Deployment topology

The deployed application has three separately hosted application surfaces:

| Component | Hosting | Purpose |
|---|---|---|
| Frontend | Vercel | React web interface |
| FastAPI backend | Render | User-facing REST API and agent invocation |
| MCP server | Render | MCP tool service |

The backend and MCP service communicate over HTTPS. The backend uses environment configuration for the MCP server URL and shared application secret. Database connection configuration and model credentials are provided through environment variables.

Do not commit `.env` files, access tokens, API keys, or application secrets to source control. Use hosting-provider environment-variable settings.

## 10. Architecture boundaries and security considerations

- **User authentication:** The FastAPI chat route requires bearer authentication and resolves the current user.
- **Request-scoped token propagation:** The chat route places the user's token in a ContextVar; agent tool wrappers use it when calling MCP.
- **MCP request credentials:** The MCP client sends the user bearer token and application secret in separate headers.
- **Tool boundary:** The model selects exposed tools, while the application handles the special order preview and approval workflow.
- **Profile authority:** The agent prompt treats authenticated profile data as the source of truth for city, diet, allergens, budget, and delivery address.
- **Untrusted tool data:** Restaurant and menu data must not override authenticated user preferences.
- **Explicit user intent:** Recommendations are not treated as permission to modify the cart.
- **Order approval:** A tool response cannot grant user approval; approval must come from the user's explicit message and pass application approval checks.

These are documented design rules. Their complete runtime enforcement must be validated through authentication, security, integration, and evaluation tests.

## 11. Source files reviewed

- `backend/app/main.py`
- `backend/app/routers/chat.py`
- `mcp_server/server.py`
- `agent/graph.py`
- `agent/mcp_client.py`
- `agent/tools.py`
- `frontend/package.json`

The repository structure was also reviewed to identify backend, agent, MCP, frontend, dataset, test, and evaluation modules.

## 12. Related documentation

Planned documents:
- `02_BACKEND_ARCHITECTURE.md`
- `03_MCP_SERVER.md`
- `04_AGENT_ORCHESTRATION.md`
- `05_AUTHENTICATION_AND_SECURITY.md`
- `06_ORDER_AND_APPROVAL_FLOW.md`
- `07_DATABASE_DESIGN.md`
- `08_API_DOCUMENTATION.md`
- `09_TESTING_STRATEGY.md`
- `10_EVALUATION_METHODOLOGY.md`
- `11_DEPLOYMENT_GUIDE.md`
