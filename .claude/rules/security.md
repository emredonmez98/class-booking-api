# Security Rules
- NEVER commit `.env` or hardcode secrets. Secrets come from the environment or from files in `SECRETS_DIR`.
- ALWAYS pass SQL values as `:name` bind parameters. Never build SQL with f-strings, `%` or `+`. The only exception is a constant table name, marked `# noqa: S608` with the reason.
- NEVER log request bodies, headers, query strings, tokens, passwords, password hashes or emails. Log ids instead.
- NEVER expose internal error details. Unexpected errors become a generic 500 with the request id.
- ALWAYS declare a `response_model` on endpoints that return data, so only allowlisted fields leave the API.
- Keep `hide_input_in_errors=True` in `Settings`, `hide_parameters=True` on the engine, and `repr=False` on secret dataclass fields.
- Report someone else's resource as 404, not 403, when its existence itself is private (e.g. bookings).
