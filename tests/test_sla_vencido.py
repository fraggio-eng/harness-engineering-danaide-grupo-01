"""MDA-6: SLA vencido (specs/006-sla-vencido/spec.md)."""
from app.models import Ticket

MARCAS = ("sla_primera_respuesta_vencida", "sla_resolucion_vencida")

PAYLOAD = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}


def sembrar(db_session, **campos):
    """Guarda un ticket directo en la base, con los datos del alta y los campos informados."""
    ticket = Ticket(**{**PAYLOAD, **campos})
    db_session.add(ticket)
    db_session.commit()
    return ticket.id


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
