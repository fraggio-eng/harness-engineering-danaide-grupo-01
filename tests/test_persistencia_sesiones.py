"""Pendiente heredado de MDA-1 (R3, R6, R7): los datos persisten entre sesiones.

Sin prefijo test_r<n>_ a propósito: el gate de trazabilidad junta los test_rN de
todo el repo y un test_r3_ acá haría figurar cubierto el R3 de MDA-2.
Ver specs/002-asignar-responder/plan.md, punto 2.
"""
import os
from datetime import timedelta

from sqlalchemy import select

from app.db import create_engine_for_url, create_session_factory
from app.models import Ticket

PAYLOAD = {
    "cliente": "ana.gomez@example.com",
    "titulo": "No puedo ingresar al portal",
    "categoria": "Accesos",
    "prioridad": "Media",
    "descripcion": "Al ingresar aparece un error de credenciales.",
}


def test_persistencia_entre_sesiones_mda1(client):
    respuestas = [client.post("/tickets", json=PAYLOAD) for _ in range(2)]
    assert [r.status_code for r in respuestas] == [201, 201]
    ids = [r.json()["id"] for r in respuestas]

    # Otra sesión, con su propio engine, sobre la misma base que fija el fixture en DATABASE_URL.
    engine = create_engine_for_url(os.environ["DATABASE_URL"])
    otra_sesion = create_session_factory(engine)()
    try:
        tickets = otra_sesion.scalars(select(Ticket).where(Ticket.id.in_(ids))).all()
    finally:
        otra_sesion.close()
        engine.dispose()

    assert len(set(ids)) == 2
    assert {t.id for t in tickets} == set(ids)
    for ticket in tickets:
        assert ticket.cliente == "ana.gomez@example.com"
        assert ticket.estado == "Abierto"
        assert ticket.asignacion is None
        assert ticket.sla_primera_respuesta_vence_en == ticket.fecha_creacion + timedelta(minutes=10)
        assert ticket.sla_resolucion_vence_en == ticket.fecha_creacion + timedelta(hours=72)
