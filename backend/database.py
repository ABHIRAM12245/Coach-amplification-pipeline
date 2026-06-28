"""
Database engine and session factory.
SQLite + SQLModel: zero-infra, file-based — perfect for a single-coach MVP.
"""
from sqlmodel import SQLModel, create_engine, Session
from .config import DATABASE_URL

# check_same_thread=False is required for SQLite when used with FastAPI
# (multiple threads share the same connection pool)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False,
)


def create_db_and_tables() -> None:
    """Create all tables defined in models. Called once on app startup."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """
    FastAPI dependency that yields a database session.
    Used via: db: Session = Depends(get_session)
    """
    with Session(engine) as session:
        yield session
