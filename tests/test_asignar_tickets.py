import pytest
from sqlalchemy import select

from app.models import Ticket


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r4_asignar_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(
        f"/tickets/{ticket_id}/asignacion",
        json={"asignacion": "Operador Ejemplo"},
    )

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []


PAYLOAD_ABIERTO = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}


@pytest.mark.parametrize(
    "cuerpo",
    [
        {},
        {"asignacion": None},
        {"asignacion": 123},
        {"asignacion": ""},
        {"asignacion": "   "},
    ],
    ids=["falta", "nula", "numero", "vacia", "solo_espacios"],
)
def test_r1_asignar_rechaza_persona_vacia(client, db_session, cuerpo):
    creado = client.post("/tickets", json=PAYLOAD_ABIERTO).json()

    response = client.post(f"/tickets/{creado['id']}/asignacion", json=cuerpo)

    assert response.status_code == 422
    ticket = db_session.scalar(select(Ticket).where(Ticket.id == creado["id"]))
    assert ticket.asignacion is None
    assert ticket.estado == "Abierto"
