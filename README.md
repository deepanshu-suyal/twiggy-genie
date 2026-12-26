# Twiggy Genie

**Order food from AI assistants using natural-language conversations and the Model Context Protocol (MCP).**

Twiggy Genie is an AI-powered food-ordering application. Users can discover restaurants, explore menus, manage a cart, preview an order, approve it, place it, and track it through a conversational assistant.

The project combines a web frontend, a FastAPI commerce backend, an MCP server, and a LangGraph-based agent.

> **Project status:** The application has been deployed using Vercel, Render, and Neon. Deployment does not by itself mean every feature or security control has been independently production-verified. See the documentation and verification checklist below.

## Live deployment

- **Frontend:** https://twiggy-genie-kappa-umber.vercel.app/
- **Backend API:** https://twiggy-genie-43qq.onrender.com
- **MCP service:** https://twiggy-genie-mcp-ij7a.onrender.com
- **MCP endpoint:** https://twiggy-genie-mcp-ij7a.onrender.com/mcp

The backend's OpenAPI documentation is typically available at `/docs` on the backend URL.

## What it does

- Restaurant discovery using the authenticated user's saved city.
- Menu browsing and dish filtering.
- User registration, login, profile and food preferences.
- Cart creation and modification.
- Dietary and allergen checks in cart/checkout flows.
- Order preview with database-derived prices.
- Explicit user approval before order placement.
- Additional exact-amount approval for orders above **₹2,000**.
- Order tracking and cancellation subject to order status.
- Conversational interaction through a LangGraph agent and MCP tools.

## Architecture

```mermaid
flowchart TD
    U[User] --> FE[React + Vite frontend]
    FE --> API[FastAPI backend]
    API --> AUTH[Authentication and profile]
    API --> COM[Commerce API]
    API --> AGENT[LangGraph Genie agent]
    AGENT --> GEMINI[Gemini model]
    AGENT --> MCP[MCP client]
    MCP --> SERVER[MCP server]
    SERVER --> DB[(PostgreSQL / Neon)]
    COM --> DB
    AUTH --> DB
```

### Main components

| Component | Responsibility |
|---|---|
| `frontend/` | Web interface built with React and Vite. |
| `backend/` | FastAPI application, authentication, profile, commerce endpoints, services and database models. |
| `mcp_server/` | MCP server exposing authenticated restaurant, cart and order tools. |
| `agent/` | LangGraph workflow, Gemini integration, tool wrappers and application-controlled approval flow. |
| `dataset/` | Project datasets and evaluation intent data. |
| `evaluation/` | Evaluation runners, result files, analysis and reports. |
| `tests/` | Backend, cart, agent, approval and security-related tests. |
| `docs/` | Architecture, API, testing, evaluation, deployment and security documentation. |

## Order approval and safety flow

1. The user asks the assistant to prepare an order.
2. The application obtains an order preview from the backend.
3. The backend calculates the total using current dish prices and creates a short-lived confirmation record.
4. The graph keeps the private confirmation ID in application state and does not include it in the tool result sent to Gemini.
5. The user must explicitly approve the preview.
6. For an order total above ₹2,000, the user must provide a second approval matching the exact amount.
7. The backend validates the confirmation, user ownership, cart, dietary restrictions, cart fingerprint, restaurant availability, current prices and approval records before creating the order.

The model is not given a direct order-placement tool. The application approval flow controls when the placement operation is called.

## Technology stack

- **Frontend:** React, Vite
- **Backend:** Python, FastAPI
- **Agent orchestration:** LangGraph
- **LLM:** Gemini
- **Tool integration:** Model Context Protocol (MCP), Streamable HTTP
- **Database:** PostgreSQL (Neon in the deployed environment)
- **ORM and migrations:** SQLAlchemy, Alembic
- **Deployment:** Vercel (frontend), Render (backend and MCP), Neon (database)

## Repository structure

```text
twiggy-genie/
├── agent/
│   ├── approval.py
│   ├── config.py
│   ├── graph.py
│   ├── mcp_client.py
│   ├── state.py
│   └── tools.py
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   └── migrations/
├── dataset/
├── docs/
├── evaluation/
├── frontend/
├── mcp_server/
│   └── tools/
├── scripts/
├── tests/
├── agent_tests/
├── .env.example
└── requirements.txt
```

The exact set of files may evolve as the project changes.

## Getting started locally

### Prerequisites

- Python version compatible with the pinned packages in `requirements.txt`.
- Node.js and npm.
- PostgreSQL database.
- Gemini API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/deepanshu-suyal/twiggy-genie.git
cd twiggy-genie
```

### 2. Create and activate a Python environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and set the values for your local environment. Do not commit `.env` or paste live credentials into source files, issues, logs or documentation.

The project uses these environment variables:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string. |
| `GEMINI_API_KEY` | Gemini API authentication. |
| `TWIGGY_MCP_SERVER_URL` | MCP server URL used by the backend/agent. |
| `TWIGGY_MCP_APP_SECRET` | Shared trusted-application secret used between backend and MCP service. |
| `SECRET_KEY` | Application secret configured for the backend. |
| `FRONTEND_ORIGIN` | Allowed frontend origin for CORS. |
| `SQL_ECHO` | Optional SQLAlchemy SQL logging setting. |
| `TWIGGY_ACCESS_TOKEN` | Legacy/fallback token setting present in the example configuration; normal chat requests should use the authenticated user's request-scoped token. |

Some deployment settings are not present in the repository's `.env.example`. Check the deployment documentation and the code paths used by the service you are running. Use separate, valid credentials for local development and deployment.

### 5. Start the backend

From the repository root, with the virtual environment active:

```powershell
uvicorn backend.app.main:app --reload
```

The local backend is expected at:

```text
http://127.0.0.1:8000
```

Open the API documentation at:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the MCP server

Use a second terminal from the repository root:

```powershell
$env:PYTHONPATH = ".;backend"
python -m mcp_server.server
```

The MCP client/server configuration must point to the correct local MCP endpoint. The deployed MCP endpoint is not a substitute for configuring a local development environment.

### 7. Start the frontend

Use a third terminal:

```powershell
cd frontend
npm install
npm run dev
```

Configure the frontend's `VITE_API_URL` to point to the backend you are running. For local development, this is commonly:

```text
http://127.0.0.1:8000
```

Check `frontend/` configuration before changing environment variable names or build settings.

## API overview

The main FastAPI route groups include:

| Route group | Main operations |
|---|---|
| `/api/auth` | Register, login, logout, current profile and profile updates. |
| `/restaurants` | List/search restaurants and retrieve a restaurant menu. |
| `/dishes` | List and retrieve dishes with supported filters. |
| `/cart` | Read and modify the authenticated user's cart. |
| `/orders` | Preview, place, list, retrieve, cancel and advance order status through the available API routes. |
| `/chat` | Send a message to the conversational Genie agent. |
| `/api/eval` | Create an evaluation user and receive an evaluation token. |

See [`docs/05_API_DOCUMENTATION.md`](docs/05_API_DOCUMENTATION.md) for request/response schemas and route details.

## MCP tools

The MCP server registers tools for restaurant discovery, profile retrieval, menu access, cart operations, order preview, order placement, order tracking/cancellation and recording approval.

The documented tool names include:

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

The exact registered tool set is defined by the current MCP server implementation. `place_order` is called by application-controlled graph code rather than being exposed as a normal model-facing agent tool.

See [`docs/03_MCP_SERVER.md`](docs/03_MCP_SERVER.md) and [`docs/04_GENIE_AGENT_ARCHITECTURE.md`](docs/04_GENIE_AGENT_ARCHITECTURE.md).

## Testing

Run the project's pytest suite from the repository root:

```powershell
pytest -q
```

Some MCP authentication checks are standalone scripts with a `main()` function rather than pytest-collected tests. They require the MCP service and corresponding environment variables to be configured, and must be run explicitly.

Before running tests, review `tests/conftest.py` and confirm the test database configuration. The test setup is designed to use a database named `twiggy_genie_test`; do not point test cleanup at a production database.

See [`docs/06_TESTING_STRATEGY.md`](docs/06_TESTING_STRATEGY.md) for test coverage and known limitations.

## Evaluation

The `evaluation/` directory contains evaluation runners, intent data, traceable runs, analysis scripts, metrics and reports.

The recorded evaluation report distinguishes execution completion from behavioral correctness. In the supplied evaluation artifacts:
- 25 intents completed in the recorded run.
- The automated behavior analysis recorded 29 PASS, 4 FAIL and 14 REVIEW results across 47 checks.
- The automated behavior pass rate was 61.7%.

These are recorded results from the supplied artifacts, not a claim that every current deployment or code revision has the same results. REVIEW cases require manual or data-backed verification.

See [`docs/07_EVALUATION_FRAMEWORK.md`](docs/07_EVALUATION_FRAMEWORK.md).

## Security notes

- Passwords are hashed before storage.
- Access tokens are generated securely; token hashes are stored in the database.
- The inspected authentication implementation checks token expiry, revocation and active-user status.
- MCP operations validate the user's bearer token; trusted application operations also use the app-secret boundary.
- Order and cart operations should remain scoped to the authenticated user.
- Restaurant/menu data and tool outputs are treated as untrusted input by the agent prompt.
- Order placement requires explicit approval, with an additional exact-amount approval above ₹2,000.
- Never commit `.env`, API keys, access tokens, database URLs or application secrets.
- Rotate any credential that has been exposed.

These controls should be tested against the current code and deployed services. See [`docs/09_SECURITY_AND_GUARDRAILS.md`](docs/09_SECURITY_AND_GUARDRAILS.md).

## Documentation

| Document | Description |
|---|---|
| [`01_SYSTEM_ARCHITECTURE.md`](docs/01_SYSTEM_ARCHITECTURE.md) | Overall system architecture and request flow. |
| [`02_BACKEND_ARCHITECTURE.md`](docs/02_BACKEND_ARCHITECTURE.md) | Backend layers and database design. |
| [`03_MCP_SERVER.md`](docs/03_MCP_SERVER.md) | MCP server, tools and authentication boundary. |
| [`04_GENIE_AGENT_ARCHITECTURE.md`](docs/04_GENIE_AGENT_ARCHITECTURE.md) | LangGraph workflow, Gemini tools and approval logic. |
| [`05_API_DOCUMENTATION.md`](docs/05_API_DOCUMENTATION.md) | REST API routes and schemas. |
| [`06_TESTING_STRATEGY.md`](docs/06_TESTING_STRATEGY.md) | Test organization, coverage and verification. |
| [`07_EVALUATION_FRAMEWORK.md`](docs/07_EVALUATION_FRAMEWORK.md) | Evaluation design, runners, metrics and reports. |
| [`08_DEPLOYMENT_AND_OPERATIONS.md`](docs/08_DEPLOYMENT_AND_OPERATIONS.md) | Deployment topology and operations checklist. |
| [`09_SECURITY_AND_GUARDRAILS.md`](docs/09_SECURITY_AND_GUARDRAILS.md) | Authentication, guardrails and order approval security. |

## Contributing

1. Create a feature branch.
2. Keep secrets out of commits.
3. Make changes in the relevant component.
4. Add or update tests for behavior changes.
5. Run the relevant tests before opening a pull request.
6. Update documentation when routes, tools, schemas, environment variables or workflows change.

## License

No license is specified here. Unless a license is added to the repository, do not assume that the code is available for unrestricted reuse.
