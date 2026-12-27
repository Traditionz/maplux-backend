from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from config import settings


def engine_connect_args(database_url: str) -> dict:
    if database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


def enable_sqlite_foreign_keys(dbapi_connection, _connection_record=None) -> None:
    """SQLite disables foreign keys unless PRAGMA foreign_keys=ON is set per connection."""
    if getattr(type(dbapi_connection), "__module__", "") != "sqlite3":
        return
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


event.listen(Engine, "connect", enable_sqlite_foreign_keys)

engine = create_engine(
    settings.database_url,
    connect_args=engine_connect_args(settings.database_url),
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_all_tables() -> None:
    """Create tables only if they don't exist."""
    import domain  # noqa: F401  # registers models on Base.metadata

    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_all_tables()
