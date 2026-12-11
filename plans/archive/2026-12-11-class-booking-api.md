# Class booking API: first version

Goal: one request handled end to end (input, validation, auth, logic, database, response) that shows error handling, logging, credentials, password hashing, permissions, layering, safe queries, transactions and tests. Readable in 40–60 minutes.

## Acceptance criteria
- `POST /classes/{id}/bookings` books a spot and takes one credit in a single transaction.
- Overbooking and double-spending a credit are impossible under concurrency (tested).
- No secrets or personal data in logs; no internals in error responses.

## Tasks
- [x] Schema, docker compose (MariaDB 11.8), migrate and seed scripts
- [x] Config with SecretStr and SECRETS_DIR; JSON logging with request id and redaction
- [x] Auth: register, login (Argon2id), opaque sessions, logout, role dependencies
- [x] Booking: list, book, cancel with refund, attendees (ownership checks)
- [x] Error handling: AppError hierarchy, validation handler without input echo, catch-all 500
- [x] Tests against real MariaDB incl. two race tests; mutation-checked the lock and the isolation level
- [x] Dockerfile (non-root, secrets mounted), CI, Dependabot
- [x] README for reviewers
