"""MDA-6: SLA vencido (specs/006-sla-vencido/spec.md)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Ticket

AHORA = datetime.now(timezone.utc)
PASADO = AHORA - timedelta(hours=1)
FUTURO = AHORA + timedelta(days=1)

MARCAS = ("sla_primera_respuesta_vencida", "sla_resolucion_vencida")

PAYLOAD = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}


def sembrar(db_session, **campos):
    """Guarda un ticket directo en la base, con los datos del alta, los dos plazos sin vencer y los campos informados."""
    plazos = {"sla_primera_respuesta_vence_en": FUTURO, "sla_resolucion_vence_en": FUTURO}
    ticket = Ticket(**{**PAYLOAD, **plazos, **campos})
    db_session.add(ticket)
    db_session.commit()
    return ticket.id


def leer(db_session, ticket_id):
    """Relee el ticket de la base, sin usar lo que la sesión tenga en memoria."""
    db_session.expire_all()
    return db_session.scalar(select(Ticket).where(Ticket.id == ticket_id))


def marcas_en_bd(db_session, ticket_id):
    ticket = leer(db_session, ticket_id)
    return ticket.sla_primera_respuesta_vencida, ticket.sla_resolucion_vencida


def revisar(client):
    response = client.post("/tickets/revision-sla")
    assert response.status_code == 200
    return response.json()


def test_r1_revision_marca_primera_respuesta_vencida(client, db_session):
    abierto = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO)
    en_proceso = sembrar(
        db_session, sla_primera_respuesta_vence_en=PASADO, estado="En proceso", asignacion="Operador Ejemplo"
    )

    revisar(client)

    for ticket_id in (abierto, en_proceso):
        assert marcas_en_bd(db_session, ticket_id) == (True, False)


def test_r11_consultar_devuelve_las_dos_marcas(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD).json()
    solo_primera = sembrar(db_session, sla_primera_respuesta_vencida=True)
    solo_resolucion = sembrar(db_session, sla_resolucion_vencida=True)

    def marcas(ticket_id):
        detalle = client.get(f"/tickets/{ticket_id}").json()
        return tuple(detalle.get(marca) for marca in MARCAS)

    assert tuple(creado.get(marca) for marca in MARCAS) == (False, False)
    assert marcas(creado["id"]) == (False, False)
    assert marcas(solo_primera) == (True, False)
    assert marcas(solo_resolucion) == (False, True)

    for item in client.get("/tickets").json():
        for marca in MARCAS:
            assert marca not in item
