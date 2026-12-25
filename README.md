# Twiggy Genie 🍔

### Order food from any AI assistant, over MCP

Twiggy Genie is an AI-powered food ordering application that allows users to discover restaurants, explore menus, manage carts, preview orders, and place orders through natural language conversations.

It uses the **Model Context Protocol (MCP)** to connect an AI agent with food commerce APIs.

## Architecture

```text
User
  |
  v
Gemini + LangChain
  |
  v
LangGraph Agent
  |
  v
MCP Client
  |
  v
MCP Server (Streamable HTTP)
  |
  v
FastAPI Backend
  |
  v
PostgreSQL Database
```

## Features

### M1 — Authentication and User Profiles
- User authentication and profile management.
- Saved delivery address and city.
- Dietary preferences and allergen restrictions.
- Default budget preferences.

### M2 — Commerce API
- Restaurant discovery and filtering.
- Menu retrieval.
- Cart management.
- Order preview and placement.
- Order tracking and cancellation.

### M3 — MCP Server
Exposes typed tools for AI assistants:

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`

Uses Streamable HTTP transport.

### M4 — Genie AI Agent
- Natural-language food ordering.
- Multi-turn conversations.
- Context-aware recommendations.
- Cart editing through explicit requests.
- Order preview and confirmation workflow.

### M5 — Guardrails
- Vegetarian and Jain dietary restrictions.
- Allergen validation.
- Additional approval for orders above ₹2,000.
- Prompt-injection resistance for untrusted restaurant and dish data.
- Application-controlled order approval.

### M6 — Evaluation
- Intent-based evaluation.
- Functional and security test suite.
- Tool-call and latency metrics.
- Prompt-injection validation.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| AI Model | Gemini 3.5 Flash Lite |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| Tool Integration | MCP |
| Transport | Streamable HTTP |
| Testing | Pytest |

## Project Structure

```text
twiggy-genie/
├── agent/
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
│   ├── reports/
│   ├── test_cases.json
│   └── FINAL_EVALUATION_REPORT.md
├── mcp_server/
├── scripts/
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
└── requirements.txt
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example`:

```powershell
Copy-Item .env.example .env
```

Configure your database URL, Gemini API key, access token, MCP application secret, and secret key.

Never commit your actual `.env` file.

### 5. Configure PostgreSQL

Create a PostgreSQL database named `twiggy_genie` and configure its connection URL in `.env`.

### 6. Run database migrations

```powershell
python -m alembic -c .\alembic.ini upgrade head
```

### 7. Seed the database

Use the project's database seeding script:

```powershell
$env:PYTHONPATH = "$($PWD.Path)\backend"
python .\scripts\seed_test_database.py
```

Verify the actual script name and usage in the `scripts/` directory before running this command.

## Running the Application

### Start FastAPI backend

From the project root:

```powershell
$env:PYTHONPATH = "$($PWD.Path)\backend"
uvicorn app.main:app --reload --app-dir backend
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Start MCP server

Use the MCP server entry point configured in `mcp_server/server.py`:

```powershell
python -m mcp_server.server
```

### Run the Genie agent

```powershell
python -m agent.test_agent
```

## Testing

Run the automated test suite:

```powershell
python -m pytest
```

Evaluation scripts and test cases are available under `evaluation/`.

See `evaluation/FINAL_EVALUATION_REPORT.md` for the recorded evaluation results and methodology.

## Evaluation Results

| Metric | Result |
|---|---:|
| Intent evaluation cases | 25 |
| Completed cases | 25 |
| Runtime failures | 0 |
| Execution rate | 100% |
| Average latency | 5.45 seconds |
| Average tool calls | 2.72 |
| Functional/security checks | 25/25 |

*Execution rate measures successful completion, not semantic accuracy. See the evaluation report for test methodology and limitations.*

## Security

- Keep API keys and credentials in `.env`.
- Do not commit secrets or access tokens.
- Use a dedicated evaluation database for testing.
- Validate user ownership for cart and order operations.
- Enforce dietary and order approval rules at the application level.

## Project Status

Core commerce backend, MCP integration, AI agent, guardrails, and evaluation infrastructure have been implemented and tested against the defined project scenarios.

## Author

**Deepanshu Suyal**

GitHub: [deepanshu-suyal](https://github.com/deepanshu-suyal)