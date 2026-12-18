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
    sin_ticket = client.post("/tickets/no-existe-123/asignacion", json=cuerpo)
    assert sin_ticket.status_code == 422


def test_r3_asignar_abierto_guarda_persona_y_pasa_a_en_proceso(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD_ABIERTO).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    campos_del_alta = ("cliente", "titulo", "categoria", "prioridad", "descripcion", "fecha_creacion")
    antes = db_session.scalar(consulta)
    alta = {campo: getattr(antes, campo) for campo in campos_del_alta}
    primera_del_alta = antes.sla_primera_respuesta_vence_en
    resolucion_del_alta = antes.sla_resolucion_vence_en

    response = client.post(
        f"/tickets/{creado['id']}/asignacion",
        json={"asignacion": "  Operador Ejemplo  "},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["asignacion"] == "Operador Ejemplo"
    assert data["estado"] == "En proceso"

    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert ticket.asignacion == "Operador Ejemplo"
    assert ticket.estado == "En proceso"
    assert {campo: getattr(ticket, campo) for campo in campos_del_alta} == alta
    assert primera_del_alta is not None
    assert ticket.sla_primera_respuesta_vence_en == primera_del_alta
    assert resolucion_del_alta is not None
    assert ticket.sla_resolucion_vence_en == resolucion_del_alta


@pytest.mark.parametrize("estado", ["En proceso", "Derivado", "Bloqueado", "Cerrado"])
def test_r2_asignar_rechaza_si_no_esta_abierto(client, db_session, estado):
    creado = client.post("/tickets", json=PAYLOAD_ABIERTO).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    ticket = db_session.scalar(consulta)
    ticket.estado = estado
    if estado == "En proceso":
        ticket.asignacion = "Operador Ejemplo"
    db_session.commit()
    antes = (ticket.asignacion, ticket.estado)

    response = client.post(
        f"/tickets/{creado['id']}/asignacion",
        json={"asignacion": "Otra Persona Ejemplo"},
    )

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "abierto" in detalle and "asignar" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.asignacion, ticket.estado) == antes
