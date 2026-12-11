# Class Booking API
FastAPI service where gym members book group classes and pay with credits.

## Tech Stack
- Python 3.13, FastAPI (sync endpoints), pydantic v2, pydantic-settings
- MariaDB 11.8 through SQLAlchemy Core + PyMySQL: hand-written SQL, no ORM
- Argon2id (argon2-cffi) for passwords, opaque session tokens stored as SHA-256
- pytest against a real MariaDB, ruff, mypy strict, uv
- Frontend: Vue 3 + Vite + TypeScript (strict), one page; Vite proxies `/api` to the API
- Scope: one request handled end to end. Keep the codebase small enough to read in under an hour; add no features beyond that.

## Commands
- Database: `docker compose up -d --wait`
- Schema / demo data: `uv run python -m scripts.migrate` / `uv run python -m scripts.seed`
- Dev server: `uv run uvicorn app.main:create_app --factory --reload`
- Test: `uv run pytest`
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Types: `uv run mypy app scripts tests`
- Audit: `uv audit --preview-features audit-command`
- Frontend (in `frontend/`): `npm ci`, `npm run dev`, `npm run build` (vue-tsc + vite build), `npm audit`

## Folder Map
- `app/main.py` — app factory, composition root, error handlers, request middleware
- `app/auth/` — register, login, sessions, auth dependencies
- `app/booking/` — classes, bookings, credits
- `app/config.py`, `app/db.py`, `app/logging_setup.py`, `app/errors.py` — cross-cutting pieces
- `db/schema.sql` — the whole schema (idempotent); `db/init/` — creates the test database
- `scripts/` — migrate and seed; `tests/` — integration tests
- `frontend/src/App.vue` — the one screen; `frontend/src/api.ts` — typed API calls and `ApiError`
- `docs/` — architecture and schema detail (read with @docs/)
- `plans/active/`, `plans/archive/` — feature plans

## Architecture
See @docs/architecture.md for full detail.
- Router (HTTP) → service (rules, transactions) → repository (SQL). Wired once in `create_app`.
- Booking runs in one transaction: `SELECT ... FOR UPDATE` on the class row, then checks, then a conditional credit `UPDATE`, then the insert.
- The database clock is the only clock: time checks use `UTC_TIMESTAMP(6)`.

## Schema
See @docs/schema.md.

## What NOT To Do
- Never build SQL from strings; always bind `:name` parameters.
- Never log bodies, tokens, passwords or emails.
- Never open a transaction outside a service.
- Never run the tests against a database whose name does not end in `_test`.
- Write conventional commit messages (`type(scope): summary`) with no trailers.

## Active Gotchas
- Keep isolation at READ COMMITTED: under REPEATABLE READ, a plain SELECT before the row lock let the race test overbook.
- `.sh` files mounted into `/docker-entrypoint-initdb.d` fail with "Permission denied" on Docker Desktop; use `.sql`.

## Last Compounded
2026-12-11
