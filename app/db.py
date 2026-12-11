"""Database engine and schema.

Queries are hand-written SQL in the repository classes. SQLAlchemy is used only for the
connection pool, parameter binding and transactions, not as an ORM.
"""

from pathlib import Path

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.exc import IntegrityError

from app.config import Settings

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "db" / "schema.sql"

MARIADB_DUPLICATE_ENTRY = 1062


def create_db_engine(settings: Settings) -> Engine:
    url = URL.create(
        "mysql+pymysql",
        username=settings.db_user,
        password=settings.db_password.get_secret_value(),  # the one place the secret is read
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
        query={"charset": "utf8mb4"},
    )
    return create_engine(
        url,
        # InnoDB defaults to REPEATABLE READ: a transaction's plain SELECTs all read the snapshot
        # taken by its first one. If a booking transaction ever ran a plain SELECT before
        # locking the class row, its booking count would miss bookings committed while it
        # waited for the lock, and the class would be overbooked (tried: it is). With READ
        # COMMITTED every statement sees the latest committed data.
        isolation_level="READ COMMITTED",
        # Keep query parameters (emails, password hashes) out of exception messages,
        # and so out of the logs.
        hide_parameters=True,
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,  # replace connections the server closed, e.g. after wait_timeout
        pool_recycle=1800,
        connect_args={
            "connect_timeout": 5,
            "init_command": "SET time_zone = '+00:00'",  # all DATETIME columns are UTC
        },
    )


def is_duplicate_key(error: IntegrityError) -> bool:
    """True if a UNIQUE constraint rejected the write."""
    args: tuple[object, ...] = getattr(error.orig, "args", ())
    return bool(args) and args[0] == MARIADB_DUPLICATE_ENTRY


def apply_schema(engine: Engine) -> None:
    """Runs db/schema.sql one statement at a time. Every statement is idempotent."""
    statements = [s.strip() for s in SCHEMA_FILE.read_text().split(";") if s.strip()]
    with engine.connect() as conn:
        for statement in statements:
            conn.exec_driver_sql(statement)
        conn.commit()
