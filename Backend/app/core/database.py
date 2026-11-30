from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import Settings

settings = Settings()

# The Supabase pooler drops idle connections. Without pre_ping the pool hands
# out a dead one and the request fails with "server closed the connection
# unexpectedly"; pre_ping tests it first and reconnects, and recycle retires
# connections before the pooler would.
engine = create_engine(settings.database_url, echo=True, pool_pre_ping=True, pool_recycle=300)


def create_db_and_tables() -> None:
    """Create all tables defined in SQLModel metadata."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session."""
    with Session(engine) as session:
        yield session