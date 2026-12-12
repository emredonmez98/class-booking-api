# Class Booking API

A small API for a gym. Members book a spot in a group class and pay for it with one credit. Coaches see who booked their classes. I built it to show one request handled from start to finish: validation, login and permissions, a database transaction, error handling and logging.

Stack: Python 3.13, FastAPI, MariaDB 11.8 (hand-written SQL through SQLAlchemy Core and PyMySQL, no ORM), Argon2id, pytest.

## The request to follow: book a class

`POST /classes/{class_id}/bookings` with `Authorization: Bearer <token>`

- **Comes in:** `book_class()` in `app/booking/router.py`
- **Goes out:** the same function returns the booking, and FastAPI serializes it through `BookingResponse` (201). If anything fails, the handlers in `app/main.py` turn it into a JSON error.

| Step | What happens | Where |
|---|---|---|
| 1. Route | FastAPI matches the path and resolves the parameters of `book_class()` | `app/booking/router.py` |
| 2. Validate | `class_id` must be an integer between 1 and 2³¹−1, otherwise 422 | `DatabaseId` in `app/booking/router.py` |
| 3. Who is calling? | The bearer token is hashed (SHA-256) and looked up in `sessions`. Missing, unknown or expired gives 401 | `current_user` in `app/auth/dependencies.py` → `AuthService.authenticate` → `SessionRepository.find_user` |
| 4. Allowed? | Only the `member` role may book, otherwise 403 | `require_role("member")`, used as `MemberDep` |
| 5. Logic | One transaction: lock the class row, check it exists, hasn't started, isn't already booked by this member and isn't full, take one credit, insert the booking | `BookingService.book_class` in `app/booking/service.py` |
| 6. Database | Bound parameters, `SELECT ... FOR UPDATE`, a conditional `UPDATE` for the credit, `INSERT ... RETURNING` | `app/booking/repository.py` |
| 7. Response | 201 with the booking, or an `AppError` turned into `{"error": {"code", "message"}}` | `book_class()`; `_add_error_handlers` and `_request_context` in `app/main.py` |

Possible answers: `201`; `401 UNAUTHENTICATED`; `403 FORBIDDEN`; `404 CLASS_NOT_FOUND`; `409 CLASS_STARTED`, `ALREADY_BOOKED` or `CLASS_FULL`; `402 INSUFFICIENT_CREDITS`; `422 VALIDATION_FAILED`; `500 INTERNAL_ERROR` with a `request_id`.

## Endpoints and who may call them

| Endpoint | Allowed |
|---|---|
| `POST /auth/register` | anyone (always creates a member) |
| `POST /auth/login` | anyone |
| `POST /auth/logout`, `GET /me`, `GET /classes` | any logged-in user |
| `POST /classes/{id}/bookings` | members |
| `DELETE /bookings/{id}` | the member who booked it, or an admin |
| `GET /classes/{id}/bookings` | the class's coach, or an admin |
| `GET /health` | anyone (readiness probe) |

Role checks sit in the endpoint signature (`MemberDep`, `CoachOrAdminDep`, ...). Ownership checks ("is this your booking?", "is this your class?") sit in the services, next to the data.

## Run it

You need:

- Docker, with Docker Desktop (or the Docker daemon) running
- [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.13 by itself if you don't have it.
- Node.js 20.19 or newer, only for the optional page in step 5

Run every command from the repository root unless a step says otherwise.

### 1. Start the database

```sh
cp .env.example .env
docker compose up -d --wait
```

This starts MariaDB 11.8 on `127.0.0.1:3306` with two databases: `class_booking` for the app and `class_booking_test` for the tests. The command returns once the database is ready.

If port 3306 is already in use (for example by a local MySQL), set `DB_PORT=3307` in `.env` and run `docker compose up -d --wait` again.

### 2. Install the dependencies, create the tables, load the demo data

```sh
uv sync
uv run python -m scripts.migrate
uv run python -m scripts.seed
```

The seed script replaces every row with six demo accounts and three classes starting in the next few days. Run it again whenever you want a fresh start.

### 3. Start the API

```sh
uv run uvicorn app.main:create_app --factory --reload
```

Leave it running. From another terminal, `curl http://localhost:8000/health` should print `{"status":"ok"}`.

### 4. Book a class

Every demo account uses the password `demo-password-123`.

| Account | Role | Useful for |
|---|---|---|
| `mia@example.com` | member, 5 credits | booking |
| `noah@example.com` | member, 1 credit | running out of credits |
| `lea@example.com` | member, 0 credits | `402 INSUFFICIENT_CREDITS` |
| `coach.anna@example.com` | coach of Morning Yoga and Spinning | her attendee lists; `403` on HIIT |
| `coach.ben@example.com` | coach of HIIT (2 spots) | `409 CLASS_FULL` once Mia and Noah have booked it |
| `admin@example.com` | admin | every attendee list; cancelling any booking |

**In the browser.** Open http://localhost:8000/docs.

1. Open `POST /auth/login`, press "Try it out", send `{"email": "mia@example.com", "password": "demo-password-123"}` and copy the `token` from the response.
2. Press "Authorize" at the top of the page, paste the token and confirm.
3. Run `GET /classes` to see the class ids, then `POST /classes/{class_id}/bookings` with one of them. Run it a second time to see `409 ALREADY_BOOKED`.

**With curl.**

```sh
curl -s http://localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email": "mia@example.com", "password": "demo-password-123"}'
TOKEN=paste-the-token-from-the-response
curl -s http://localhost:8000/classes -H "Authorization: Bearer $TOKEN"
curl -s -X POST http://localhost:8000/classes/CLASS_ID/bookings -H "Authorization: Bearer $TOKEN"
```

Each response carries an `X-Request-ID` header. The API's log line for that request, in the terminal from step 3, has the same id.

### 5. Optional: use the page

`frontend/` is a single Vue 3 + TypeScript page: log in, see your credits and the upcoming classes, book one, or (as a coach or admin) see who booked. An admin can also cancel a booking from that list, which refunds the member's credit. It uses only the endpoints above.

With the API from step 3 still running, in a second terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 and log in with one of the demo accounts.

The Book button calls `book()` in `frontend/src/App.vue`, which sends the same `POST /classes/{class_id}/bookings` through `request()` in `frontend/src/api.ts`. Vite forwards `/api/*` to the API on port 8000, so the browser sees one origin and the API needs no CORS settings. Error messages on screen are the API's own `error.message`. The token is kept in memory only, so reloading the page logs you out.

### Run the checks

```sh
uv run pytest                                          # needs the database from step 1
uv run ruff check . && uv run ruff format --check .
uv run mypy app scripts tests
(cd frontend && npm run build)                         # type check and build of the page
```

The tests run against `class_booking_test` and delete its rows. They refuse to start against a database whose name does not end in `_test`, so the demo data is safe.

### Stop

- `Ctrl+C` stops the API and the page.
- `docker compose down` stops the database and keeps its data. `docker compose down -v` deletes the data too.
- MariaDB takes the user and password from `.env` only when it first creates its data. If you change `DB_PASSWORD` later, run `docker compose down -v` and start again from step 1.

## Where to find each topic

| Topic | Where |
|---|---|
| Error handling | `app/errors.py` (expected failures); handlers and the catch-all in `app/main.py`; rollback through `engine.begin()` in `app/booking/service.py`; the duplicate-email `try/except` in `UserRepository.create_member` |
| Error logging | `app/logging_setup.py` (JSON lines, request id, redaction); `logger.exception` in `_request_context`; `hide_parameters=True` in `app/db.py` |
| Clean code | Small modules per layer; comments explain *why*. See weak spots below |
| Database credentials | `app/config.py`: `SecretStr`, read from env in development and from a file in `SECRETS_DIR` (Vault Agent, Kubernetes secret) in production. Used once, in `create_db_engine` |
| Passwords | `app/auth/passwords.py`: Argon2id `hash` and `verify`, called from `AuthService.register` and `AuthService.login` |
| Who the user is, what they may do | `app/auth/dependencies.py`; tokens stored only as hashes (`hash_token` in `app/auth/service.py`) |
| Classes and layers | router (HTTP) → service (rules, transactions) → repository (SQL), wired once in `create_app` |
| Queries | Every value is a `:name` bind parameter (`app/*/repository.py`); values are never formatted into SQL |
| Transactions | `BookingService.book_class` and `cancel_booking`; isolation level in `app/db.py` |
| Tests | `tests/`, against a real MariaDB, including two race tests |
| CI, updates, deploy | `.github/workflows/ci.yml`, `.github/dependabot.yml`, `Dockerfile` |
| Frontend | `frontend/src/App.vue` (the screen), `frontend/src/api.ts` (typed calls, API errors) |

## Weak spots and what I would do next

- **Credits are a balance column.** Billing would use an append-only ledger (one row per debit or refund, the balance is the sum), so every change can be audited.
- **No idempotency key.** A client that retries a booking after a timeout gets `409 ALREADY_BOOKED` instead of its original booking. A payments API should accept an `Idempotency-Key` header and replay the first response.
- **No events.** On a Kafka-based platform I would write a `class_booked` event to an outbox table in the same transaction and publish it from there, so the booking and the event cannot disagree.
- **No login rate limit.** I would add one at the gateway or with a Redis-backed limiter, per IP and per account.
- **Registration reveals whether an email exists** (`409 EMAIL_TAKEN`). Fixing that needs an email-verification flow.
- **Sessions:** expired rows are never deleted (needs a scheduled job), and there is no "log out everywhere".
- **Migrations:** one idempotent `schema.sql`, not versioned migrations (e.g. Alembic).
- **Sync endpoints:** FastAPI runs them in a thread pool with a pool of 10 database connections. Fine at this size; under real load I would measure before moving to an async driver.
- **Members cannot cancel on screen.** The API allows it, but no endpoint lists a member's own bookings, so the page has no booking id to send. A `GET /me/bookings` would close that.
- **The frontend has no tests.** CI only type-checks and builds it. Next would be a Playwright test for the login and booking flow. For production I would serve the built files behind the same gateway as the API rather than through the Vite dev server.
- **Temporary database errors are not retried.** A deadlock, a lock wait timeout or a dropped connection inside `BookingService.book_class` rolls back cleanly, but the client gets a plain `500 INTERNAL_ERROR`. I would retry the whole transaction once or twice on MariaDB errors 1213 and 1205, or answer `503` with `Retry-After`. A client retry is only fully safe once there is an idempotency key.
- **Log redaction checks keys, not text.** `JsonFormatter` redacts sensitive keys passed in `extra=`, but not the message itself or an exception's own text. A driver error can quote a value, which is why the duplicate-email case uses `from None`. I would log an allowlist of fields and add a test that a failing request's log output holds no email or password.
- **Password hashes are never upgraded.** If the Argon2 parameters change, existing hashes keep the old ones. `AuthService.login` should call `check_needs_rehash` after a successful check and store a fresh hash.
- **Small inconsistencies:** a body over 16 KB gets a plain-text 413 instead of the JSON error format, and the password-length message uses pydantic's generic wording ("items").

## Review and deploy

Every push runs CI: ruff, mypy in strict mode, `uv audit` for known vulnerabilities, and the tests against a MariaDB service container. A second job audits, type-checks and builds the frontend. Dependabot opens weekly pull requests for Python packages, npm packages, the base image and the CI actions, and CI must pass before they merge. Exact version pins plus `uv.lock` make builds reproducible. In review I look first at transaction boundaries, permission checks and what reaches the logs.

To deploy: build the image from the `Dockerfile` (non-root, no secrets inside), run the migration as a one-off job, then roll out (for example with Helm), using `/health` as the readiness probe and mounting the database password from Vault into `SECRETS_DIR`.

## How I work with AI

I built this with Claude Code as a coding assistant. The setup is in the repo on purpose:

- `CLAUDE.md` and `.claude/rules/` are the project rules the assistant follows: the layering, bound SQL parameters only, what must never be logged, and which checks must pass before a task counts as done.
- `.claude/commands/` holds the workflow (plan → implement → review → write down what was learned). `plans/` keeps the plans, and `docs/changelog.md` records each rule added after a mistake or a finding.
- `.claude/settings.json` lets the assistant run the tests and linters but not `git push`. What reaches the repository is my call.

For a project this small, that is more process than it strictly needs. It is the setup I start every new repository with: the commands are the same everywhere, and the rules are adapted to each project and grow as it does.

Generated code is checked, not trusted. Two examples from this project:

- The overbooking test was run with `FOR UPDATE` removed. It failed every time, which shows the test really depends on the lock.
- The first comment on the isolation level claimed REPEATABLE READ would break the booking count. A test showed it did not, because the locking read runs first. A second experiment, with a plain read before the lock, found the real failure. The comment in `app/db.py` was rewritten to match, and the finding became a rule in `.claude/rules/conventions.md`.
