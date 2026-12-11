# Testing Rules
- Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy app scripts tests` before marking any task complete.
- Start the database first: `docker compose up -d --wait`.
- Do NOT mock the database. Locks, constraints and transactions only behave correctly against real MariaDB.
- Never point the tests at a database whose name does not end in `_test`. They delete all rows.
- Write a race test for every check that guards a limited resource (spots, credits).
- Prove a race test can fail: remove the lock or condition it relies on and confirm the test goes red.
