# Finance Dashboard API

Backend for a finance dashboard: **JWT authentication**, **role-based access control (RBAC)**, **financial records** (CRUD, filters, soft delete), and **aggregated dashboard** endpoints. Built with **FastAPI**, **SQLAlchemy 2 (async)**, **Alembic**, and **PostgreSQL**.

## Project layout

```
zorvyn-assignment/
├── alembic/                 # Migrations
│   ├── versions/
│   └── env.py
├── app/
│   ├── api/                 # HTTP layer (routers, dependencies)
│   │   ├── deps.py          # Auth + RequireRoles
│   │   └── v1/endpoints/
│   ├── core/                # Security, exceptions, permission helpers
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic request/response models
│   ├── services/            # Business logic (DB orchestration)
│   ├── config.py
│   ├── database.py
│   └── main.py
├── scripts/seed_admin.py    # Optional first admin user
├── tests/
├── .env.example
├── alembic.ini
├── requirements.txt
└── README.md
```

## Assumptions

- **DATABASE_URL** may be pasted as **`postgresql://...`** (e.g. Neon); the app rewrites it to **`postgresql+asyncpg://...`** and strips **SSL-related query parameters** (`sslmode`, `channel_binding`, `ssl`, …). TLS is enabled via **`connect_args={"ssl": True}`** when the URL implied SSL or the host is **\*.neon.tech** (not via `?ssl=true` in the URL, which asyncpg rejects).
- **Roles** (assignment-aligned):
  - **viewer** — `GET /api/v1/dashboard/summary` only (aggregated KPIs, recent activity widget, trends). Cannot list raw `/records`.
  - **analyst** — dashboard + **read** financial records (list/detail, filters).
  - **admin** — full **CRUD** on users and records (records use **soft delete**).
- **Authentication** is **JWT Bearer** (access token from login). Suitable for local/dev; rotate `SECRET_KEY` in production.
- **Financial records** are global (not per-tenant); `created_by_id` tracks who created a row.

## Setup

1. **Python 3.11+** recommended.

2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set **`DATABASE_URL`** (and optionally `SECRET_KEY`, `CORS_ORIGINS`):

   ```env
   DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@localhost:5432/finance_db
   SECRET_KEY=your-long-random-secret-at-least-16-chars
   ```

4. **Run migrations**:

   ```bash
   alembic upgrade head
   ```

5. **Seed an initial admin** (only if the `users` table is empty):

   ```bash
   python -m scripts.seed_admin
   ```

   Override defaults with `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` if needed.

6. **Start the API**:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

- Interactive docs: `http://127.0.0.1:8000/docs`  
- Health check: `GET http://127.0.0.1:8000/health`

## Authentication

1. `POST /api/v1/auth/login` with JSON body:

   ```json
   { "email": "admin@example.com", "password": "ChangeMe123!" }
   ```

2. Use the returned `access_token` as: `Authorization: Bearer <token>`.

## Role matrix (high level)

| Capability | viewer | analyst | admin |
|------------|--------|---------|-------|
| Dashboard summary | yes | yes | yes |
| List / get records | no | yes | yes |
| Create / update / delete records | no | no | yes |
| Manage users | no | no | yes |

Non-admins may call `GET/PATCH /api/v1/users/me` (and `GET/PATCH /users/{id}` for their own id); only admins can change **role** or **status**.

## Main endpoints

| Method | Path | Notes |
|--------|------|--------|
| POST | `/api/v1/auth/login` | Issue JWT |
| GET | `/api/v1/users/me` | Current user |
| GET/POST | `/api/v1/users` | List / create users (admin) |
| GET/PATCH/DELETE | `/api/v1/users/{id}` | Admin or self (restrictions apply) |
| GET | `/api/v1/records` | Paginated list + filters (`type`, `category`, `date_from`, `date_to`, `search`) |
| POST/PATCH/DELETE | `/api/v1/records` / `/{id}` | Admin only; delete is soft |
| GET | `/api/v1/dashboard/summary` | Totals, category breakdown, recent activity, monthly trends |

## Validation and errors

- Request bodies are validated with Pydantic; failures return **422** with structured `detail`.
- Domain errors use consistent HTTP status codes (401 unauthorized, 403 forbidden, 404 not found, 409 conflict).

## Tests

```bash
pytest
```

The included test hits `GET /health` without a database connection.

## Tradeoffs

- **JWT only** (no refresh-token rotation) — kept small for the assignment.
- **Dashboard trends** aggregate in Python over a bounded window (configurable `trend_months`) — acceptable for moderate data volume; can be moved to pure SQL later.
- **Rate limiting** not enabled by default (easy to add with middleware if required).
