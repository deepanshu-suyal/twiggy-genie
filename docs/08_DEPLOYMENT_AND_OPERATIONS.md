# Twiggy Genie — Deployment and Operations

## 1. Deployment overview

Twiggy Genie is deployed as three application services backed by a managed PostgreSQL database.

| Component | Hosting | Deployment responsibility |
|---|---|---|
| Frontend | Vercel | React + Vite web application |
| Backend API | Render | FastAPI application |
| MCP server | Render | MCP Streamable HTTP server |
| Database | Neon | PostgreSQL database |

### Deployed application URLs

| Component | URL |
|---|---|
| Frontend | `https://twiggy-genie-kappa-umber.vercel.app/` |
| Backend | `https://twiggy-genie-43qq.onrender.com` |
| MCP server | `https://twiggy-genie-mcp-ij7a.onrender.com` |
| MCP endpoint | `https://twiggy-genie-mcp-ij7a.onrender.com/mcp` |

The Neon deployment details recorded during setup are project `twiggy-genie`, branch `production`, database `neondb`, in the Singapore region.

These are deployment details recorded during project setup. Re-check the provider dashboards before relying on them for a new deployment or operational change.

## 2. Architecture and request flow

```mermaid
flowchart TD
    U[User browser] --> V[Vercel frontend]
    V -->|HTTPS API requests| B[Render FastAPI backend]
    B -->|SQLAlchemy / psycopg| N[(Neon PostgreSQL)]
    B -->|Authenticated MCP requests| M[Render MCP server]
    M -->|SQLAlchemy / psycopg| N
    B -->|LLM requests| G[Gemini API]
    M -->|Tool execution| N
```

The frontend uses the backend API URL supplied through the Vite environment variable `VITE_API_URL`. The backend communicates with the MCP service using its configured MCP server URL and application secret. User-specific MCP requests forward the authenticated user's bearer token through the request context.

## 3. Frontend deployment — Vercel

### Project configuration recorded during deployment

| Setting | Value |
|---|---|
| Root directory | `frontend` |
| Framework | Vite |
| Build command | `npm run build` |
| Output directory | `dist` |
| Environment variable | `VITE_API_URL` |
| `VITE_API_URL` value | `https://twiggy-genie-43qq.onrender.com` |

The frontend API configuration in `frontend/src/App.jsx` is:

```javascript
const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
```

The fallback is intended for local development. The deployed Vercel project should have `VITE_API_URL` set to the deployed backend URL.

### Frontend deployment checklist

1. Connect the intended Git repository to the Vercel project.
2. Set the root directory to `frontend`.
3. Confirm the Vite build command and `dist` output directory.
4. Configure `VITE_API_URL` with the backend's HTTPS URL.
5. Deploy and open the generated frontend URL.
6. Test login, profile loading, restaurant/menu discovery, cart operations, and chat against the deployed backend.

**Account ownership note:** During the recorded setup, the Vercel project appeared under another person's workspace. Confirm that the Vercel project and deployment are owned by the intended account/team before treating account ownership as resolved.

## 4. Backend deployment — Render

The backend is the FastAPI API service. It provides authentication, profile, restaurant, dish, cart, order, and chat endpoints.

### Important configuration

The backend deployment needs the production database connection, Gemini credentials, MCP connection details, and frontend CORS origin. The following variable names have been used in the project deployment:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `GEMINI_API_KEY` | Gemini API authentication |
| `TWIGGY_MCP_SERVER_URL` | Deployed MCP server base URL |
| `TWIGGY_MCP_APP_SECRET` | Shared trusted-application secret used between backend and MCP server |
| `FRONTEND_ORIGIN` | Allowed frontend origin for CORS |
| `SECRET_KEY` | Application secret configuration; verify actual runtime usage before rotation |
| `SQL_ECHO` | Optional SQLAlchemy SQL logging configuration |

The backend's exact Render start command and health-check configuration should be taken from the current Render dashboard. They are not established by the root-level files inspected for this document.

### Backend deployment checklist

1. Confirm the Render service is connected to the correct repository and branch.
2. Confirm its working directory and start command match the backend application layout.
3. Configure the production `DATABASE_URL` from Neon.
4. Configure `GEMINI_API_KEY`.
5. Configure `TWIGGY_MCP_SERVER_URL` and the shared `TWIGGY_MCP_APP_SECRET`.
6. Set `FRONTEND_ORIGIN` to the deployed Vercel origin.
7. Add any other variables required by the current backend code.
8. Deploy and inspect Render logs for startup or database errors.
9. Verify API availability and test authenticated endpoints.

## 5. MCP server deployment — Render

The MCP service exposes Twiggy Genie tools over Streamable HTTP.

### Recorded service configuration

| Setting | Value |
|---|---|
| Service URL | `https://twiggy-genie-mcp-ij7a.onrender.com` |
| MCP endpoint | `https://twiggy-genie-mcp-ij7a.onrender.com/mcp` |
| Start command | `PYTHONPATH=.:backend python -m mcp_server.server` |

### Important environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection |
| `TWIGGY_MCP_APP_SECRET` | Trusted application authentication; must match the backend's configured value |
| `GEMINI_API_KEY` | Present in the recorded MCP service configuration; verify whether current MCP code requires it |
| `SQL_ECHO` | Optional SQL logging |
| `TWIGGY_ACCESS_TOKEN` | Was configured during setup as a fallback value; per-user requests should use the forwarded user bearer token rather than relying on one shared user token |

The MCP server and backend must use the same current `TWIGGY_MCP_APP_SECRET`. Store it only in the hosting providers' secret/environment-variable settings. Never commit it to Git or include its value in documentation.

### MCP deployment checklist

1. Confirm the service uses the correct repository and branch.
2. Confirm the start command is `PYTHONPATH=.:backend python -m mcp_server.server`.
3. Configure `DATABASE_URL`.
4. Configure the same `TWIGGY_MCP_APP_SECRET` used by the backend.
5. Configure any additional variables required by the current MCP code.
6. Deploy and inspect service logs.
7. Verify the `/mcp` endpoint using an authenticated MCP client.
8. Verify both user bearer authentication and trusted application authentication.

## 6. Database — Neon PostgreSQL

The deployed database is hosted on Neon. The application connects using `DATABASE_URL` and SQLAlchemy with the Psycopg driver.

The local `.env.example` contains a development-style PostgreSQL URL:

```dotenv
DATABASE_URL=postgresql://username:password@localhost:5432/twiggy_genie
```

Use the actual Neon connection string in the Render environment settings for deployed services. Do not commit a real database URL or password.

### Database operations

- Keep production and evaluation/test databases separate.
- Apply schema changes through the project's Alembic migration workflow.
- Back up or otherwise protect important production data before destructive migrations.
- Verify the target database before running migrations or evaluation scripts.
- Do not run test cleanup scripts against the production database.

The evaluation runners intentionally rewrite the database name to `twiggy_genie_test` after checking the configured database name. This behavior is for the evaluation process and should not be confused with the production database configuration.

## 7. Environment variable reference

The committed `.env.example` currently documents these five variables:

| Variable | Example placeholder | Meaning |
|---|---|---|
| `DATABASE_URL` | Local PostgreSQL URL | Database connection |
| `GEMINI_API_KEY` | `your_gemini_api_key` | Gemini API key |
| `TWIGGY_ACCESS_TOKEN` | `your_access_token` | Access-token setting used by the project |
| `TWIGGY_MCP_APP_SECRET` | `your_mcp_app_secret` | Trusted app-to-MCP secret |
| `SECRET_KEY` | `your_secret_key` | Application secret setting |

The deployment configuration also uses variables such as `TWIGGY_MCP_SERVER_URL`, `FRONTEND_ORIGIN`, and `SQL_ECHO`, which are not present in the supplied `.env.example`.

**Configuration improvement:** Keep `.env.example` synchronized with every variable required by local development and deployment. Include placeholder names and descriptions only—never real credentials.

## 8. CORS and HTTPS

The backend's `FRONTEND_ORIGIN` must match the deployed frontend origin, including the correct scheme and hostname. An incorrect origin can cause browser requests to fail even when the backend itself is running.

Use HTTPS URLs for deployed frontend, backend, and MCP communication. The MCP client implementation enforces HTTPS for its remote server URL.

After changing the frontend domain or backend CORS configuration, redeploy/restart the affected service and test browser preflight and authenticated API requests.

## 9. Deployment verification checklist

After a deployment, verify the complete application rather than checking only whether the service starts.

### Frontend
- [ ] Vercel deployment succeeds.
- [ ] Frontend loads without browser console errors.
- [ ] `VITE_API_URL` points to the correct backend.
- [ ] Login and profile views work.
- [ ] Restaurant/menu and cart flows work.
- [ ] Chat responses are returned.

### Backend
- [ ] Render service starts successfully.
- [ ] Database connection succeeds.
- [ ] CORS allows the deployed frontend origin.
- [ ] Registration and login work.
- [ ] Protected routes reject missing or invalid credentials.
- [ ] Profile, restaurant, dish, cart, and order endpoints work.
- [ ] Chat can reach the MCP server and Gemini.

### MCP server
- [ ] Render service starts successfully.
- [ ] `/mcp` is reachable by an MCP client.
- [ ] Trusted application secret is validated.
- [ ] User bearer token is validated.
- [ ] Tools enforce authenticated-user data isolation.
- [ ] Order approval requirements remain enforced.

### Database
- [ ] Render services connect to the intended Neon database.
- [ ] Alembic migrations are applied.
- [ ] Production and test database targets are not confused.

## 10. Security and operational precautions

- Never commit `.env`, production credentials, database URLs, access tokens, or shared secrets.
- Keep `.env.example` limited to safe placeholders.
- Rotate any credential that has been exposed.
- Keep the backend and MCP `TWIGGY_MCP_APP_SECRET` values synchronized without exposing them.
- Do not use a single shared user access token as a substitute for per-user authentication.
- Verify token expiry, revocation, protected routes, and user isolation after deployment.
- Restrict database access and avoid logging credentials or authorization headers.
- Review provider logs for errors, but redact secrets and personal data before sharing logs.
- Verify the ownership and access permissions of the Vercel, Render, and Neon accounts.

## 11. Known operational limitations and items to confirm

The available project context establishes the deployed URLs, Vercel build settings, MCP start command, and several environment-variable names. The following items should be confirmed directly in the current provider dashboards or source before being treated as fully documented:

- The exact Render backend start command and health-check path.
- The exact Render service root directories, branch settings, and instance configuration.
- Current Vercel workspace/project ownership.
- Whether the deployed Neon connection string uses the intended branch and database.
- Whether `SECRET_KEY`, `TWIGGY_ACCESS_TOKEN`, and `GEMINI_API_KEY` are required by each specific service in the current code.
- Current backup, monitoring, alerting, and log-retention configuration.
- Whether production authentication, MCP authorization, and order-approval flows have been re-tested after the latest deployment.

## 12. Summary

Twiggy Genie uses Vercel for its React/Vite frontend, Render for the FastAPI backend and MCP Streamable HTTP server, and Neon for PostgreSQL. The frontend calls the backend over HTTPS; the backend coordinates database access, Gemini requests, and authenticated MCP tool execution.

A successful provider deployment is only the first operational check. The complete system should be verified across frontend access, backend authentication, database connectivity, MCP authorization, per-user isolation, and order approval.
