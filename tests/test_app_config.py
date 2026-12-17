from fastapi import FastAPI


def test_app_fastapi_existe():
    from app.main import app

    assert isinstance(app, FastAPI)


def test_configuracion_lee_database_url_desde_entorno(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test_custom.db")

    from app.config import get_database_url

    assert get_database_url() == "sqlite:///./test_custom.db"


def test_configuracion_usa_sqlite_por_defecto_si_no_hay_env(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    from app.config import get_database_url

    url = get_database_url()
    assert url.startswith("sqlite:///")
