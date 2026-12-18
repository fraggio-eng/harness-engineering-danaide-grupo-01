"""MDA-4: SLA por prioridad (specs/004-sla/spec.md)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.fechas import como_utc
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


def test_r1_crear_calcula_vencimiento_primera_respuesta(client, db_session):
    for prioridad in PRIORIDADES:
        response = client.post("/tickets", json=payload_ticket(prioridad))
        assert response.status_code == 201

        ticket = db_session.scalar(select(Ticket).where(Ticket.id == response.json()["id"]))
        assert ticket.sla_primera_respuesta_vence_en is not None, prioridad
        vence = como_utc(ticket.sla_primera_respuesta_vence_en)
        assert vence - como_utc(ticket.fecha_creacion) == timedelta(minutes=10), prioridad


@pytest.mark.parametrize(
    ("prioridad", "horas"),
    [("Crítica", 24), ("Alta", 48), ("Media", 72), ("Baja", 168)],
)
def test_r2_crear_calcula_vencimiento_resolucion_por_prioridad(client, db_session, prioridad, horas):
    response = client.post("/tickets", json=payload_ticket(prioridad))
    assert response.status_code == 201

    ticket = db_session.scalar(select(Ticket).where(Ticket.id == response.json()["id"]))
    assert ticket.sla_resolucion_vence_en is not None
    vence = como_utc(ticket.sla_resolucion_vence_en)
    assert vence - como_utc(ticket.fecha_creacion) == timedelta(hours=horas)


def test_r4_primera_respuesta_guarda_fecha_y_hora(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])

    def primera_respuesta_en():
        db_session.expire_all()
        return db_session.scalar(consulta).primera_respuesta_en

    # Respuesta rechazada con el ticket Abierto: no deja fecha.
    abierto = client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Revisamos el acceso."})
    assert abierto.status_code == 409
    assert primera_respuesta_en() is None

    # Asignar no cuenta como respuesta.
    asignado = client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
    assert asignado.status_code == 200
    assert primera_respuesta_en() is None

    # Respuestas rechazadas por texto vacío o id inexistente: no dejan fecha.
    vacia = client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "   "})
    assert vacia.status_code == 422
    inexistente = client.post("/tickets/no-existe-123/respuestas", json={"texto": "Revisamos el acceso."})
    assert inexistente.status_code == 404
    assert primera_respuesta_en() is None

    antes = datetime.now(timezone.utc)
    response = client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Revisamos el acceso."})
    despues = datetime.now(timezone.utc)

    assert response.status_code == 201
    guardada = primera_respuesta_en()
    assert guardada is not None
    assert antes <= como_utc(guardada) <= despues


def test_r5_respuesta_posterior_conserva_primera_respuesta(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    primera = datetime(2026, 1, 5, 9, 30, tzinfo=timezone.utc)
    ticket = db_session.scalar(consulta)
    ticket.primera_respuesta_en = primera
    db_session.commit()

    response = client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Reiniciamos la VPN."})

    assert response.status_code == 201
    db_session.expire_all()
    assert como_utc(db_session.scalar(consulta).primera_respuesta_en) == primera


CLAVES_SLA = ("sla_primera_respuesta_vence_en", "sla_resolucion_vence_en", "primera_respuesta_en")


def fecha_de_la_api(valor):
    return como_utc(datetime.fromisoformat(valor))


def test_r3_consultar_devuelve_vencimientos_y_primera_respuesta(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Alta")).json()
    for clave in CLAVES_SLA:
        assert clave in creado
    assert creado["primera_respuesta_en"] is None

    asignado = client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"}).json()
    for clave in CLAVES_SLA:
        assert clave in asignado
    assert asignado["primera_respuesta_en"] is None

    consulta = select(Ticket).where(Ticket.id == creado["id"])
    ticket = db_session.scalar(consulta)
    detalle = client.get(f"/tickets/{creado['id']}").json()
    assert fecha_de_la_api(detalle["sla_primera_respuesta_vence_en"]) == como_utc(ticket.sla_primera_respuesta_vence_en)
    assert fecha_de_la_api(detalle["sla_resolucion_vence_en"]) == como_utc(ticket.sla_resolucion_vence_en)
    assert detalle["primera_respuesta_en"] is None

    respuesta = client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Revisamos el acceso."})
    assert respuesta.status_code == 201
    db_session.expire_all()
    guardada = db_session.scalar(consulta).primera_respuesta_en
    detalle = client.get(f"/tickets/{creado['id']}").json()
    assert detalle["primera_respuesta_en"] is not None
    assert fecha_de_la_api(detalle["primera_respuesta_en"]) == como_utc(guardada)

    for item in client.get("/tickets").json():
        for clave in CLAVES_SLA:
            assert clave not in item
