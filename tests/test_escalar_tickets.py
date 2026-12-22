"""MDA-5: escalar de nivel (specs/005-escalar/spec.md)."""
import pytest
from sqlalchemy import select

from app.models import Ticket

PRIORIDADES = ["Crítica", "Alta", "Media", "Baja"]


def payload_ticket(prioridad):
    return {
        "cliente": "ana.gomez@example.com",
        "titulo": "Sin acceso a la VPN",
        "categoria": "Redes",
        "prioridad": prioridad,
        "descripcion": "La conexión se corta al iniciar sesión.",
    }


def test_r1_crear_asigna_nivel_1(client, db_session):
    for prioridad in PRIORIDADES:
        response = client.post("/tickets", json=payload_ticket(prioridad))
        assert response.status_code == 201

        ticket = db_session.scalar(select(Ticket).where(Ticket.id == response.json()["id"]))
        assert ticket.nivel == 1, prioridad


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r2_escalar_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(f"/tickets/{ticket_id}/escalamiento")

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []
