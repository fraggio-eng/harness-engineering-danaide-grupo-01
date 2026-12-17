import pytest
from sqlalchemy import select, text

from app.models import Respuesta, Ticket


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r8_responder_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(
        f"/tickets/{ticket_id}/respuestas",
        json={"texto": "Revisamos el acceso."},
    )

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []
    assert db_session.scalar(text("SELECT COUNT(*) FROM respuestas")) == 0


PAYLOAD_EN_PROCESO = {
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
        {"texto": None},
        {"texto": 123},
        {"texto": ""},
        {"texto": "   "},
    ],
    ids=["falta", "nulo", "numero", "vacio", "solo_espacios"],
)
def test_r5_responder_rechaza_texto_vacio(client, db_session, cuerpo):
    creado = client.post("/tickets", json=PAYLOAD_EN_PROCESO).json()
    asignado = client.post(
        f"/tickets/{creado['id']}/asignacion",
        json={"asignacion": "Operador Ejemplo"},
    )
    assert asignado.json()["estado"] == "En proceso"

    response = client.post(f"/tickets/{creado['id']}/respuestas", json=cuerpo)

    assert response.status_code == 422
    assert db_session.scalars(select(Respuesta)).all() == []
    sin_ticket = client.post("/tickets/no-existe-123/respuestas", json=cuerpo)
    assert sin_ticket.status_code == 422


@pytest.mark.parametrize("estado", ["Abierto", "Derivado", "Bloqueado", "Cerrado"])
def test_r6_responder_rechaza_si_no_esta_en_proceso(client, db_session, estado):
    creado = client.post("/tickets", json=PAYLOAD_EN_PROCESO).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    ticket = db_session.scalar(consulta)
    ticket.estado = estado
    db_session.commit()
    antes = (ticket.asignacion, ticket.estado)

    response = client.post(
        f"/tickets/{creado['id']}/respuestas",
        json={"texto": "Revisamos el acceso."},
    )

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "en proceso" in detalle and "responder" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.asignacion, ticket.estado) == antes
    assert db_session.scalars(select(Respuesta)).all() == []


def test_r7_responder_en_proceso_guarda_texto_recortado(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD_EN_PROCESO).json()
    client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})

    response = client.post(
        f"/tickets/{creado['id']}/respuestas",
        json={"texto": "  Revisamos el acceso.  ", "autor": "ana.gomez@example.com"},
    )

    assert response.status_code == 201
    assert response.json() == {"texto": "Revisamos el acceso."}
    db_session.expire_all()
    guardadas = db_session.scalars(select(Respuesta)).all()
    assert [(r.ticket_id, r.texto) for r in guardadas] == [(creado["id"], "Revisamos el acceso.")]
    assert "autor" not in Respuesta.__table__.columns
    ticket = db_session.scalar(select(Ticket).where(Ticket.id == creado["id"]))
    assert (ticket.asignacion, ticket.estado) == ("Operador Ejemplo", "En proceso")
