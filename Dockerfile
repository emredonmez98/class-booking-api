# Production image: docker build -t class-booking-api .
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
WORKDIR /srv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never ENVIRONMENT=production

# Dependencies first, so this layer stays cached until uv.lock changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY app ./app
COPY db ./db

# No secrets are baked in. The database password is mounted at runtime as a file,
# e.g. SECRETS_DIR=/vault/secrets with Vault Agent. The process runs as a non-root user.
RUN useradd --system --no-create-home app
USER app
EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
