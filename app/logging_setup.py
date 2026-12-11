"""JSON logs with the request id on every line, and a guard that keeps secrets out of them."""

import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

# Set by the request middleware (app/main.py). Every line logged while handling that request
# carries the id, so one request can be followed across log lines and services.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Values under these keys are never written, even if someone passes them in `extra=` by mistake.
SENSITIVE_KEYS = frozenset(
    {"password", "password_hash", "token", "authorization", "cookie", "db_password"}
)

# Attributes every LogRecord has, plus uvicorn's colored copy of the message. Anything else
# on a record was passed in through `extra=`.
_STANDARD_ATTRIBUTES = frozenset(vars(logging.makeLogRecord({}))) | {
    "message",
    "asctime",
    "color_message",
}


class JsonFormatter(logging.Formatter):
    """Writes one JSON object per line, ready for a log collector (ELK, CloudWatch, ...)."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        for key, value in vars(record).items():
            if key not in _STANDARD_ATTRIBUTES:
                entry[key] = "[REDACTED]" if key.lower() in SENSITIVE_KEYS else value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)

    # Send uvicorn's own messages through the same JSON handler. Its access log is switched off
    # because the request middleware writes one richer line per request.
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers.clear()
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True
