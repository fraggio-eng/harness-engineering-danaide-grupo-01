from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_database_url


class Base(DeclarativeBase):
    pass


_engine_cache: dict[str, tuple[Engine, sessionmaker[Session]]] = {}


def create_engine_for_url(database_url: str) -> Engine:
    """Crea un Engine SQLAlchemy compatible con SQLite y PostgreSQL."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Crea una fábrica de sesiones asociada al engine dado."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_session_factory() -> sessionmaker[Session]:
    """Obtiene o inicializa la fábrica de sesiones para la URL configurada."""
    url = get_database_url()
    if url not in _engine_cache:
        engine = create_engine_for_url(url)
        _engine_cache[url] = (engine, create_session_factory(engine))
    return _engine_cache[url][1]


def init_db(engine: Engine | None = None) -> None:
    """Crea las tablas registradas en Base.metadata."""
    import app.models  # noqa: F401 - registra los modelos antes de create_all

    if engine is None:
        url = get_database_url()
        if url not in _engine_cache:
            get_session_factory()
        engine = _engine_cache[url][0]
    Base.metadata.create_all(bind=engine)


def reset_db_cache() -> None:
    """Libera los engines cacheados (útil para aislamiento en tests)."""
    for engine, _ in _engine_cache.values():
        engine.dispose()
    _engine_cache.clear()


def get_db() -> Generator[Session, None, None]:
    """Dependencia FastAPI que entrega y cierra una sesión por request."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
