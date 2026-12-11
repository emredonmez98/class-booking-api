"""Creates the tables from db/schema.sql. Safe to run more than once.

Usage: uv run python -m scripts.migrate
"""

import logging

from app.config import get_settings
from app.db import apply_schema, create_db_engine
from app.logging_setup import configure_logging


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = create_db_engine(settings)
    try:
        apply_schema(engine)
    finally:
        engine.dispose()
    logging.getLogger(__name__).info("Schema applied", extra={"database": settings.db_name})


if __name__ == "__main__":
    main()
