# SmartTrust (Safey) — AI-Powered Link Safety Guard

Monorepo for the **SmartTrust** link-safety ecosystem:

- `backend/` — FastAPI service (auth, heuristics, threat intel, AI verdicts, admin & SIEM APIs)
- `extension/` — Chrome MV3 extension (scanner, markers, tooltips, click interception)
- `dashboard/` — React + Vite + TS + Tailwind SPA (user + admin dashboards)

## Documentation

For a detailed overview of the project, including its business plan, use cases, and target audience, see [documentation.md](./documentation.md).
For technical setup instructions, see [setup.md](./setup.md).

## Quick start (local dev — backend only)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --host 0.0.0.0 --port 8321 --reload
```

Defaults to SQLite (`./smarttrust.db`) and auto-creates tables on first run. An admin user is seeded at
`admin@smarttrust.local` / `admin12345` when `ST_SEED_ADMIN=true` (default in dev).

OpenAPI docs: <http://localhost:8321/docs>

## Full stack (Docker)

```bash
docker compose up --build
```

Services: `postgres`, `redis`, `backend` (port 8000). A `dashboard` and optional `ollama` service are
added in later delivery steps.

## Running Alembic migrations (Postgres)

```bash
cd backend
ST_DATABASE_URL=postgresql+asyncpg://smarttrust:smarttrust@localhost:5432/smarttrust \
  alembic upgrade head
```

## Tests

```bash
cd backend
pip install -e ".[dev]"
pytest -q
```

## Environment variables (prefix `ST_`)

| Var | Default | Notes |
|---|---|---|
| `ST_DATABASE_URL` | `sqlite+aiosqlite:///./smarttrust.db` | Use `postgresql+asyncpg://...` in prod |
| `ST_JWT_SECRET` | dev default | **Change in prod** |
| `ST_REDIS_URL` | `None` (in-memory LRU) | |
| `ST_GSB_API_KEY` / `ST_VIRUSTOTAL_API_KEY` | unset → stubs | |
| `ST_OLLAMA_BASE_URL` | `http://localhost:11434` | |
| `ST_OPENAI_API_KEY` / `ST_OPENAI_BASE_URL` / `ST_OPENAI_MODEL` | | Cloud LLM |
| `ST_SEED_ADMIN` | `true` | Creates `admin@smarttrust.local` on first run |
