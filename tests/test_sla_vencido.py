"""MDA-6: SLA vencido (specs/006-sla-vencido/spec.md)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import Respuesta, Ticket
from app.repositories import revisar_sla_en_bd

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


def test_r2_revision_marca_resolucion_vencida_por_separado(client, db_session):
    solo_primera = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO)
    solo_resolucion = sembrar(
        db_session,
        estado="En proceso",
        asignacion="Operador Ejemplo",
        sla_primera_respuesta_vence_en=PASADO,
        primera_respuesta_en=PASADO - timedelta(minutes=5),
        sla_resolucion_vence_en=PASADO,
    )
    las_dos = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO, sla_resolucion_vence_en=PASADO)

    revisar(client)

    assert marcas_en_bd(db_session, solo_primera) == (True, False)
    assert marcas_en_bd(db_session, solo_resolucion) == (False, True)
    assert marcas_en_bd(db_session, las_dos) == (True, True)


def foto(db_session, ticket_id):
    """Todas las columnas del ticket, para comparar antes y después."""
    ticket = leer(db_session, ticket_id)
    return {columna.key: getattr(ticket, columna.key) for columna in Ticket.__table__.columns}


def test_r3_revision_no_toca_tickets_sin_sla_vencido(client, db_session):
    casos = {
        "en plazo": sembrar(db_session),
        "respondido a tiempo": sembrar(
            db_session,
            estado="En proceso",
            asignacion="Operador Ejemplo",
            sla_primera_respuesta_vence_en=PASADO,
            primera_respuesta_en=PASADO - timedelta(minutes=5),
        ),
        "respondido tarde sin marca (S3)": sembrar(
            db_session,
            estado="En proceso",
            asignacion="Operador Ejemplo",
            sla_primera_respuesta_vence_en=PASADO,
            primera_respuesta_en=PASADO + timedelta(minutes=5),
        ),
        "sin vencimientos (S8)": sembrar(
            db_session, sla_primera_respuesta_vence_en=None, sla_resolucion_vence_en=None
        ),
    }
    antes = {caso: foto(db_session, ticket_id) for caso, ticket_id in casos.items()}

    revisar(client)

    for caso, ticket_id in casos.items():
        assert foto(db_session, ticket_id) == antes[caso], caso

    # S1: en el instante exacto del vencimiento todavía no está vencido.
    justo = sembrar(db_session, sla_primera_respuesta_vence_en=AHORA, sla_resolucion_vence_en=AHORA)
    antes_justo = foto(db_session, justo)
    revisar_sla_en_bd(db_session, AHORA)
    assert foto(db_session, justo) == antes_justo


def test_r4_revision_no_toca_tickets_cerrados(client, db_session):
    cerrado = sembrar(
        db_session,
        estado="Cerrado",
        asignacion="Operador Ejemplo",
        fecha_cierre=AHORA,
        sla_primera_respuesta_vence_en=PASADO,
        sla_resolucion_vence_en=PASADO,
    )
    antes = foto(db_session, cerrado)

    revisar(client)

    assert foto(db_session, cerrado) == antes


@pytest.mark.parametrize("nivel", [1, 2])
@pytest.mark.parametrize("estado", ["Abierto", "En proceso", "Derivado"])
def test_r5_primera_marca_sube_un_solo_nivel(client, db_session, estado, nivel):
    un_sla = sembrar(db_session, estado=estado, nivel=nivel, sla_primera_respuesta_vence_en=PASADO)
    los_dos = sembrar(
        db_session,
        estado=estado,
        nivel=nivel,
        sla_primera_respuesta_vence_en=PASADO,
        sla_resolucion_vence_en=PASADO,
    )

    revisar(client)

    assert leer(db_session, un_sla).nivel == nivel + 1
    assert leer(db_session, los_dos).nivel == nivel + 1


def test_r6_primera_marca_pasa_a_derivado_sin_asignacion_ni_otros_cambios(client, db_session):
    textos = ["Revisamos el acceso.", "Reiniciamos la conexión."]
    ids = {}
    for estado, asignacion in (("Abierto", None), ("En proceso", "Operador Ejemplo"), ("Derivado", None)):
        ids[estado] = sembrar(
            db_session,
            estado=estado,
            asignacion=asignacion,
            sla_primera_respuesta_vence_en=PASADO,
            primera_respuesta_en=PASADO - timedelta(minutes=5),
            sla_resolucion_vence_en=PASADO,
        )
        for texto in textos:
            db_session.add(Respuesta(ticket_id=ids[estado], texto=texto))
        db_session.commit()
    antes = {estado: foto(db_session, ticket_id) for estado, ticket_id in ids.items()}

    revisar(client)

    for estado, ticket_id in ids.items():
        esperado = {
            **antes[estado],
            "estado": "Derivado",
            "asignacion": None,
            "nivel": 2,
            "sla_resolucion_vencida": True,
        }
        assert foto(db_session, ticket_id) == esperado, estado
        assert [r.texto for r in leer(db_session, ticket_id).respuestas] == textos, estado


def assert_solo_se_marca(client, db_session, ids):
    """La revisión marca la primera respuesta de esos tickets y no cambia ninguna otra columna."""
    antes = {ticket_id: foto(db_session, ticket_id) for ticket_id in ids}

    revisar(client)

    for ticket_id in ids:
        assert foto(db_session, ticket_id) == {**antes[ticket_id], "sla_primera_respuesta_vencida": True}


def test_r7_nivel_3_solo_se_marca(client, db_session):
    ids = [
        sembrar(db_session, nivel=3, estado=estado, asignacion=asignacion, sla_primera_respuesta_vence_en=PASADO)
        for estado, asignacion in (("Abierto", None), ("En proceso", "Operador Ejemplo"), ("Derivado", None))
    ]
    assert_solo_se_marca(client, db_session, ids)


def test_r8_bloqueado_solo_se_marca(client, db_session):
    ids = [
        sembrar(
            db_session,
            nivel=nivel,
            estado="Bloqueado",
            asignacion="Operador Ejemplo",
            sla_primera_respuesta_vence_en=PASADO,
        )
        for nivel in (1, 2)
    ]
    assert_solo_se_marca(client, db_session, ids)


def cambiar(db_session, ticket_id, **campos):
    """Cambia columnas de un ticket directo en la base."""
    ticket = leer(db_session, ticket_id)
    for campo, valor in campos.items():
        setattr(ticket, campo, valor)
    db_session.commit()


def asignar(client, ticket_id):
    response = client.post(f"/tickets/{ticket_id}/asignacion", json={"asignacion": "Operador Ejemplo"})
    assert response.status_code == 200


def test_r9_ticket_ya_marcado_no_vuelve_a_escalar(client, db_session):
    ticket_id = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO)
    bloqueado = sembrar(db_session, estado="Bloqueado", sla_primera_respuesta_vence_en=PASADO)
    revisar(client)
    despues_de_la_primera = foto(db_session, ticket_id)
    assert (despues_de_la_primera["estado"], despues_de_la_primera["nivel"]) == ("Derivado", 2)

    # Repetir la revisión no cambia nada.
    revisar(client)
    assert foto(db_session, ticket_id) == despues_de_la_primera

    # Vence el otro SLA, con el ticket ya tomado por el nivel nuevo: se marca y no se escala.
    asignar(client, ticket_id)
    cambiar(db_session, ticket_id, sla_resolucion_vence_en=PASADO)
    # S6: la primera marca llegó en Bloqueado; tampoco se escala al volver a En proceso.
    cambiar(
        db_session,
        bloqueado,
        estado="En proceso",
        asignacion="Operador Ejemplo",
        sla_resolucion_vence_en=PASADO,
    )
    antes = {i: foto(db_session, i) for i in (ticket_id, bloqueado)}

    revisar(client)

    for i in (ticket_id, bloqueado):
        assert foto(db_session, i) == {**antes[i], "sla_resolucion_vencida": True}


def test_r10_responder_o_cerrar_conserva_las_marcas(client, db_session):
    ticket_id = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO)
    revisar(client)
    asignar(client, ticket_id)

    # Responder tarde conserva la marca, también cuando después vence la resolución.
    respuesta = client.post(f"/tickets/{ticket_id}/respuestas", json={"texto": "Revisamos el acceso."})
    assert respuesta.status_code == 201
    assert marcas_en_bd(db_session, ticket_id) == (True, False)
    cambiar(db_session, ticket_id, sla_resolucion_vence_en=PASADO)
    revisar(client)
    assert marcas_en_bd(db_session, ticket_id) == (True, True)

    # Cerrar conserva las dos.
    cierre = client.post(f"/tickets/{ticket_id}/cierre")
    assert cierre.status_code == 200
    assert marcas_en_bd(db_session, ticket_id) == (True, True)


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


def test_r12_revision_devuelve_marcados_y_escalados(client, db_session):
    assert revisar(client) == {"marcados": 0, "escalados": 0}

    sembrar(db_session, sla_primera_respuesta_vence_en=PASADO, sla_resolucion_vence_en=PASADO)
    sembrar(db_session, estado="En proceso", asignacion="Operador Ejemplo", sla_resolucion_vence_en=PASADO)
    sembrar(db_session, nivel=3, sla_primera_respuesta_vence_en=PASADO)
    sembrar(db_session, estado="Bloqueado", sla_primera_respuesta_vence_en=PASADO)
    sembrar(db_session, estado="Cerrado", sla_primera_respuesta_vence_en=PASADO)
    sembrar(db_session)

    # Un cuerpo en el pedido se ignora.
    response = client.post("/tickets/revision-sla", json={"nivel": 3})
    assert response.status_code == 200
    assert response.json() == {"marcados": 4, "escalados": 2}
    assert revisar(client) == {"marcados": 0, "escalados": 0}


def test_r12_revision_cuenta_la_segunda_marca_sin_escalar(client, db_session):
    ticket_id = sembrar(db_session, sla_primera_respuesta_vence_en=PASADO)
    assert revisar(client) == {"marcados": 1, "escalados": 1}

    cambiar(db_session, ticket_id, sla_resolucion_vence_en=PASADO)

    assert revisar(client) == {"marcados": 1, "escalados": 0}


def test_escalar_a_mano_un_ticket_ya_marcado(client, db_session):
    """S6: la primera marca llegó en Bloqueado; el escalamiento manual sigue disponible y conserva la marca."""
    ticket_id = sembrar(db_session, estado="Bloqueado", sla_primera_respuesta_vence_en=PASADO)
    revisar(client)
    cambiar(db_session, ticket_id, estado="En proceso", asignacion="Operador Ejemplo")

    response = client.post(f"/tickets/{ticket_id}/escalamiento")

    assert response.status_code == 200
    ticket = leer(db_session, ticket_id)
    assert (ticket.estado, ticket.nivel, ticket.asignacion) == ("Derivado", 2, None)
    assert marcas_en_bd(db_session, ticket_id) == (True, False)
