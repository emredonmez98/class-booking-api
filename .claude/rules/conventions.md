# Code Conventions
- Type every function. `uv run mypy app scripts tests` runs in strict mode and must pass. Never use `Any` to silence it.
- Keep the layers: routers handle HTTP only, services hold the rules and open transactions, repositories run SQL only.
- Open transactions only in services, with `engine.begin()`. Repositories take a `Connection` and never commit.
- Raise an `AppError` subclass from `app/errors.py` for every expected failure. Never return error dicts or HTTP status codes from a service.
- Give every `AppError` a stable upper-case code, e.g. `CLASS_FULL`. Clients switch on the code, not the message.
- Compare times in SQL with `UTC_TIMESTAMP(6)`. Never compare a database time with Python's clock.
- Keep the engine on READ COMMITTED. Under InnoDB's default REPEATABLE READ, a plain SELECT before the class row lock made the race test overbook.
- Use snake_case for modules and functions, PascalCase for classes.
- Prefer early returns over nested conditionals.
