import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from scheduling.api.models import (
    AppUser,
    Appointment,
    AuditLog,
    Patient,
    Provider,
    Reminder,
    ScheduleTemplate,
    Slot,
    WaitlistEntry,
)
from scheduling.api.models.base import Base


def init_database(database_url: str, create_database: bool = True) -> None:
    url = make_url(database_url)
    database_name = url.database
    if url.get_backend_name() != "mysql":
        raise ValueError("Programmatic initialization currently supports MySQL only")
    if not database_name:
        raise ValueError("DATABASE_URL must include a database name")

    if create_database:
        server_url = url.set(database=None)
        server_engine = create_engine(server_url, pool_pre_ping=True)
        with server_engine.begin() as connection:
            connection.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS "
                    f"`{database_name.replace('`', '``')}` "
                    "CHARACTER SET utf8mb4 "
                    "COLLATE utf8mb4_unicode_ci"
                )
            )
        server_engine.dispose()

    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the Sprint 2 MySQL database and ORM tables"
    )
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL"),
        help="MySQL URL, for example mysql+pymysql://user:password@localhost/db",
    )
    args = parser.parse_args()

    if not args.database_url:
        raise SystemExit("DATABASE_URL is required")

    init_database(args.database_url)
    print("Database and SQLAlchemy tables initialized")


if __name__ == "__main__":
    main()
