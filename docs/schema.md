# Database Schema

Source of truth: `db/schema.sql` (MariaDB 11, InnoDB). All `DATETIME(6)` columns hold UTC.

## Tables
- **users**: `id`, `email` (unique, case-insensitive collation), `full_name`, `password_hash` (Argon2id), `role` (`member`/`coach`/`admin`), `credit_balance` (`CHECK >= 0`), `created_at`.
- **sessions**: `token_hash` (SHA-256 hex, primary key), `user_id` → users (cascade), `expires_at`, `created_at`.
- **gym_classes**: `id`, `title`, `coach_id` → users, `starts_at` (indexed), `capacity` (`CHECK > 0`), `created_at`.
- **bookings**: `id`, `class_id` → gym_classes (cascade), `member_id` → users (cascade), `created_at`, `UNIQUE (class_id, member_id)`.

## Access Control
No row-level security in MariaDB. Access is enforced in the application: role checks in the route dependencies, ownership checks in the services.

## Migrations
`uv run python -m scripts.migrate` runs `db/schema.sql`; every statement is `CREATE ... IF NOT EXISTS`. Versioned migrations (Alembic) would replace this once the schema starts changing.

## Edge Cases & Gotchas
- InnoDB takes `FOR UPDATE` locks on every row a locking query reads; keep locking queries on primary keys.
