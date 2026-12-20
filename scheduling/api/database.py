from flask import current_app
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.event import listens_for
from sqlalchemy.orm import Session, sessionmaker


def init_database(app) -> Engine:
    database_url = app.config.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be configured")

    engine_options = {
        "pool_pre_ping": True,
        "isolation_level": "READ COMMITTED",
    }
    if database_url.startswith("mysql"):
        engine_options.update(
            pool_recycle=1800,
            pool_size=5,
            max_overflow=10,
        )

    engine = create_engine(database_url, **engine_options)

    if engine.dialect.name == "mysql":
        @listens_for(engine, "connect")
        def set_mysql_session_timezone(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("SET time_zone = '+00:00'")
            finally:
                cursor.close()

    app.extensions["database"] = engine
    app.extensions["session_factory"] = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
        class_=Session,
    )
    return engine


def get_engine() -> Engine:
    return current_app.extensions["database"]


def get_session() -> Session:
    return current_app.extensions["session_factory"]()
