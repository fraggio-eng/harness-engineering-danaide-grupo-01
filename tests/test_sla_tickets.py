"""MDA-4: SLA por prioridad (specs/004-sla/spec.md)."""
from datetime import timedelta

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
