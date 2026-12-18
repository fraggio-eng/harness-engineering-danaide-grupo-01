from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.models import Respuesta, Ticket


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r1_cerrar_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(f"/tickets/{ticket_id}/cierre")

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []


PAYLOAD_TICKET = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}


def textos_de_respuestas(db_session, ticket_id):
    consulta = select(Respuesta.texto).where(Respuesta.ticket_id == ticket_id).order_by(Respuesta.seq)
    return db_session.scalars(consulta).all()


def en_utc(fecha):
    """SQLite no guarda la zona horaria: un valor sin tzinfo se lee como UTC."""
    if fecha.tzinfo is None:
        return fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc)


def test_r2_cerrar_rechaza_si_ya_esta_cerrado(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD_TICKET).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    ticket = db_session.scalar(consulta)
    ticket.estado = "Cerrado"
    ticket.asignacion = "Operador Ejemplo"
    ticket.cliente = "Cliente anónimo"
    ticket.fecha_cierre = datetime(2026, 1, 15, 10, 30, tzinfo=timezone.utc)
    db_session.add(Respuesta(ticket_id=creado["id"], texto="Revisamos el acceso."))
    db_session.commit()
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    antes = (ticket.estado, ticket.cliente, ticket.fecha_cierre, ticket.asignacion)
    respuestas_antes = textos_de_respuestas(db_session, creado["id"])

    response = client.post(f"/tickets/{creado['id']}/cierre")

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "en proceso" in detalle and "cerrar" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.estado, ticket.cliente, ticket.fecha_cierre, ticket.asignacion) == antes
    assert textos_de_respuestas(db_session, creado["id"]) == respuestas_antes == ["Revisamos el acceso."]


@pytest.mark.parametrize("estado", ["Abierto", "Derivado", "Bloqueado"])
def test_r3_cerrar_rechaza_si_no_esta_en_proceso(client, db_session, estado):
    creado = client.post("/tickets", json=PAYLOAD_TICKET).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    if estado != "Abierto":
        ticket = db_session.scalar(consulta)
        ticket.estado = estado
        db_session.commit()

    response = client.post(f"/tickets/{creado['id']}/cierre")

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "en proceso" in detalle and "cerrar" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert ticket.estado == estado
    assert ticket.cliente == "ana.gomez@example.com"
    assert ticket.fecha_cierre is None


def test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD_TICKET).json()
    client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
    client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Revisamos el acceso."})
    client.post(f"/tickets/{creado['id']}/respuestas", json={"texto": "Reiniciamos la VPN."})
    campos_del_alta = ("titulo", "categoria", "prioridad", "descripcion", "fecha_creacion")
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    alta_en_base = {campo: getattr(db_session.scalar(consulta), campo) for campo in campos_del_alta}
    primera_antes_del_cierre = db_session.scalar(consulta).sla_primera_respuesta_vence_en
    resolucion_antes_del_cierre = db_session.scalar(consulta).sla_resolucion_vence_en

    response = client.post(f"/tickets/{creado['id']}/cierre", json={"estado": "Abierto"})

    assert response.status_code == 200
    cerrado = response.json()
    assert cerrado["estado"] == "Cerrado"
    assert cerrado["asignacion"] == "Operador Ejemplo"
    assert cerrado["respuestas"] == [
        {"texto": "Revisamos el acceso."},
        {"texto": "Reiniciamos la VPN."},
    ]
    for campo in ("id", "titulo", "categoria", "prioridad", "descripcion", "fecha_creacion"):
        assert cerrado[campo] == creado[campo]
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert ticket.estado == "Cerrado"
    assert ticket.asignacion == "Operador Ejemplo"
    assert {campo: getattr(ticket, campo) for campo in campos_del_alta} == alta_en_base
    assert alta_en_base["titulo"] == PAYLOAD_TICKET["titulo"]
    assert primera_antes_del_cierre is not None
    assert ticket.sla_primera_respuesta_vence_en == primera_antes_del_cierre
    assert resolucion_antes_del_cierre is not None
    assert ticket.sla_resolucion_vence_en == resolucion_antes_del_cierre


def test_r7_cerrar_reemplaza_cliente_por_valor_anonimo(client, db_session):
    ids = []
    for cliente in ("ana.gomez@example.com", "luis.perez@example.com"):
        creado = client.post("/tickets", json={**PAYLOAD_TICKET, "cliente": cliente}).json()
        client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
        ids.append(creado["id"])

    for ticket_id in ids:
        response = client.post(f"/tickets/{ticket_id}/cierre")
        assert response.status_code == 200
        assert response.json()["cliente"] == "Cliente anónimo"

    db_session.expire_all()
    clientes = db_session.scalars(select(Ticket.cliente).where(Ticket.id.in_(ids))).all()
    assert clientes == ["Cliente anónimo", "Cliente anónimo"]
    listado = client.get("/tickets", params={"cliente": "ana.gomez@example.com"})
    assert listado.status_code == 200
    assert listado.json() == []


def test_r5_cerrar_guarda_fecha_y_hora(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD_TICKET).json()
    client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})

    antes = datetime.now(timezone.utc)
    response = client.post(f"/tickets/{creado['id']}/cierre")
    despues = datetime.now(timezone.utc)

    assert response.status_code == 200
    db_session.expire_all()
    ticket = db_session.scalar(select(Ticket).where(Ticket.id == creado["id"]))
    assert ticket.fecha_cierre is not None
    assert antes <= en_utc(ticket.fecha_cierre) <= despues


def test_r6_consultar_devuelve_fecha_cierre_o_nula(client, db_session):
    alta = client.post("/tickets", json=PAYLOAD_TICKET)
    abierto = alta.json()
    assert "fecha_cierre" in abierto
    assert abierto["fecha_cierre"] is None

    en_proceso = client.post("/tickets", json=PAYLOAD_TICKET).json()
    asignado = client.post(
        f"/tickets/{en_proceso['id']}/asignacion", json={"asignacion": "Operador Ejemplo"}
    ).json()
    assert asignado["fecha_cierre"] is None

    cerrado = client.post("/tickets", json=PAYLOAD_TICKET).json()
    client.post(f"/tickets/{cerrado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
    client.post(f"/tickets/{cerrado['id']}/cierre")

    assert client.get(f"/tickets/{abierto['id']}").json()["fecha_cierre"] is None
    assert client.get(f"/tickets/{en_proceso['id']}").json()["fecha_cierre"] is None
    fecha_cierre = client.get(f"/tickets/{cerrado['id']}").json()["fecha_cierre"]
    assert fecha_cierre is not None
    # Sin exigir zona horaria: SQLite no la guarda (ver Registro de ejecución, T6).
    db_session.expire_all()
    guardada = db_session.scalar(select(Ticket.fecha_cierre).where(Ticket.id == cerrado["id"]))
    assert en_utc(datetime.fromisoformat(fecha_cierre)) == en_utc(guardada)

    for item in client.get("/tickets").json():
        assert "fecha_cierre" not in item
