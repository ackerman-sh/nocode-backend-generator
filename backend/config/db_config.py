# config/db_config.py

from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from config.settings import active_config

engine = None
SessionLocal = None


def configure_database(database_url=None):
    """Rebuild the SQLAlchemy engine/session factory for the active database URL."""
    global engine, SessionLocal

    target_url = database_url or active_config.DATABASE_URL

    if SessionLocal is not None:
        SessionLocal.remove()

    if engine is not None:
        engine.dispose()

    engine = create_engine(target_url, pool_pre_ping=True, pool_recycle=3600)
    SessionLocal = scoped_session(
        sessionmaker(
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            bind=engine,
        )
    )


configure_database(active_config.DATABASE_URL)

def get_db_session():
    """ Dependency/Helper to get a database session. """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def db_session_scope():
    """
    Context-managed DB session with automatic rollback/cleanup.
    Routes can still choose when to commit explicitly.
    """
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        SessionLocal.remove()

def init_db(app):
    """ Creates the database tables if they do not exist. """
    from models.base import Base
    import models  # Imports all models from the __init__.py registry
    
    Base.metadata.create_all(bind=engine)
    backend_name = engine.url.get_backend_name()
    app.logger.info("Database initialized. All SQLAlchemy models mapped to %s.", backend_name)
