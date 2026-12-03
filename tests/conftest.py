import pytest
from fastapi.testclient import TestClient

from app.db import Base, create_engine_for_url, create_session_factory, get_db, reset_db_cache
from app.main import app


@pytest.fixture()
def db_session(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'test_api.db'}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    reset_db_cache()

    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
        reset_db_cache()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
