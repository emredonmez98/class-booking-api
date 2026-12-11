# Architecture

## Overview
A request passes through four layers:

1. **Middleware** (`app/main.py`, `_request_context`): request id, catch-all for unexpected errors, access log.
2. **Router** (`app/*/router.py`): path and body validation (pydantic), auth dependencies, response model.
3. **Service** (`app/*/service.py`): business rules and transaction boundaries.
4. **Repository** (`app/*/repository.py`): hand-written SQL with bound parameters.

`create_app()` builds every object once (composition root) and stores the services on `app.state`.
Routers get them through `Depends(...)`.

## Key Architectural Decisions
| Decision | Rationale | Rejected alternative |
|---|---|---|
| MariaDB | Matches Virtuagym's stack | PostgreSQL |
| READ COMMITTED isolation | After the class row lock, the booking count must see bookings committed while waiting. Verified: REPEATABLE READ plus a plain read before the lock overbooks | InnoDB default REPEATABLE READ |
| `SELECT ... FOR UPDATE` on the class row | Serializes bookings per class; the capacity check cannot race. Verified: removing it makes the race test fail | Optimistic counter column |
| Conditional `UPDATE ... WHERE credit_balance > 0` | Check and debit in one statement; no extra lock needed | Read balance, then update |
| SQLAlchemy Core + hand-written SQL | Pooling, bound parameters and transactions without hiding the SQL | ORM models; raw PyMySQL without a pool |
| Opaque session tokens, stored as SHA-256 | Revocable (logout works immediately), role changes apply on the next request, nothing to misconfigure | JWT |
| Argon2id via argon2-cffi | OWASP's first recommendation for password storage | bcrypt, scrypt |
| Sync endpoints | Simple, PyMySQL is sync; FastAPI runs them in a thread pool | async driver (aiomysql) |
| Vite dev proxy for `/api` | Browser and API share one origin, so the API needs no CORS settings | CORS middleware on the API |
| Session token in memory only (frontend) | No script can read it from `localStorage`; a reload logs out | `localStorage` |
| Database clock only | One source of "now" for start times and session expiry | Comparing with Python's clock |

## Dependencies
- `fastapi`, `uvicorn`: HTTP framework and server.
- `pydantic-settings`: typed settings from env, `.env` and a secrets directory.
- `email-validator`: needed by pydantic's `EmailStr`.
- `sqlalchemy`, `pymysql`: connection pool and pure-Python MariaDB driver (no C build step).
- `argon2-cffi`: Argon2id hashing.
- Dev: `pytest`, `httpx2` (Starlette's test client), `ruff`, `mypy`.
- Frontend (`frontend/package.json`): `vue`; dev: `vite`, `@vitejs/plugin-vue`, `typescript` (6.x, see dependencies rule), `vue-tsc` (type-checks `.vue` files). No router, store or HTTP library: one page and `fetch` are enough.

## Environment Configuration
| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development`, `test` or `production` (production hides `/docs`) |
| `LOG_LEVEL` | `DEBUG` … `ERROR` |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` | Connection |
| `DB_PASSWORD` | Development and CI only |
| `SECRETS_DIR` | Production: directory holding a `db_password` file (Vault Agent, Kubernetes secret) |
| `SESSION_TTL_HOURS` | Session lifetime, default 12 |
