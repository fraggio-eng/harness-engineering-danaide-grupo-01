from fastapi.testclient import TestClient

from app.main import app


def test_humo_la_api_arranca_y_publica_su_contrato():
    cliente = TestClient(app)

    respuesta = cliente.get("/openapi.json")

    assert respuesta.status_code == 200
