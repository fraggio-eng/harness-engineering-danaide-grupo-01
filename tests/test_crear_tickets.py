from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import Ticket

PAYLOAD_VALIDO = {
    "cliente": "Cliente Sintético SA",
    "titulo": "Error al emitir factura interna",
    "categoria": "Aplicaciones",
    "prioridad": "Alta",
    "descripcion": "El módulo de reportes devuelve timeout al exportar.",
}


@pytest.mark.parametrize(
    "campo",
    ["cliente", "titulo", "categoria", "prioridad", "descripcion"],
)
def test_r1_crear_rechaza_campo_faltante(client, db_session, campo):
    payload = {k: v for k, v in PAYLOAD_VALIDO.items() if k != campo}

    response = client.post("/tickets", json=payload)

    assert response.status_code == 422
    assert db_session.scalars(select(Ticket)).all() == []


@pytest.mark.parametrize(
    "campo",
    ["cliente", "titulo", "categoria", "prioridad", "descripcion"],
)
@pytest.mark.parametrize("valor_invalido", ["", "   ", "\t\n ", None, 123])
def test_r1_crear_rechaza_campos_vacios_nulos_o_tipo_invalido(
    client, db_session, campo, valor_invalido
):
    payload = {**PAYLOAD_VALIDO, campo: valor_invalido}

    response = client.post("/tickets", json=payload)

    assert response.status_code == 422
    assert db_session.scalars(select(Ticket)).all() == []


@pytest.mark.parametrize(
    "prioridad_invalida",
    ["Urgente", "critica", "Critica", "ALTA", "media", "baja", "1"],
)
def test_r2_crear_rechaza_prioridad_fuera_de_catalogo(
    client, db_session, prioridad_invalida
):
    payload = {**PAYLOAD_VALIDO, "prioridad": prioridad_invalida}

    response = client.post("/tickets", json=payload)

    assert response.status_code == 422
    assert db_session.scalars(select(Ticket)).all() == []


def test_r4_crear_valido_asigna_valores_iniciales(client, db_session):
    response = client.post("/tickets", json=PAYLOAD_VALIDO)

    assert response.status_code == 201
    data = response.json()

    assert data["id"]
    assert data["cliente"] == PAYLOAD_VALIDO["cliente"]
    assert data["titulo"] == PAYLOAD_VALIDO["titulo"]
    assert data["categoria"] == PAYLOAD_VALIDO["categoria"]
    assert data["prioridad"] == PAYLOAD_VALIDO["prioridad"]
    assert data["descripcion"] == PAYLOAD_VALIDO["descripcion"]
    assert data["estado"] == "Abierto"
    assert data["asignacion"] is None
    assert datetime.fromisoformat(data["fecha_creacion"])

    tickets = db_session.scalars(select(Ticket)).all()
    assert len(tickets) == 1
    assert tickets[0].id == data["id"]
    assert tickets[0].sla_primera_respuesta_vence_en == tickets[0].fecha_creacion + timedelta(minutes=10)
    assert tickets[0].sla_resolucion_vence_en == tickets[0].fecha_creacion + timedelta(hours=48)


def test_r3_crear_recorta_espacios_al_guardar_y_devolver(client, db_session):
    payload = {
        "cliente": "  Cliente Demo  ",
        "titulo": "  Caída VPN  ",
        "categoria": "  Redes  ",
        "prioridad": "Crítica",
        "descripcion": "  No conecta desde sucursal norte  ",
    }

    response = client.post("/tickets", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["cliente"] == "Cliente Demo"
    assert data["titulo"] == "Caída VPN"
    assert data["categoria"] == "Redes"
    assert data["descripcion"] == "No conecta desde sucursal norte"

    guardado = db_session.scalar(select(Ticket).where(Ticket.id == data["id"]))
    assert guardado is not None
    assert guardado.cliente == "Cliente Demo"
    assert guardado.titulo == "Caída VPN"


def test_r3_crear_acepta_categoria_libre(client):
    payload = {**PAYLOAD_VALIDO, "categoria": "Soporte Especializado Nivel 0"}

    response = client.post("/tickets", json=payload)

    assert response.status_code == 201
    assert response.json()["categoria"] == "Soporte Especializado Nivel 0"


def test_r6_crear_mismos_datos_genera_tickets_distintos(client, db_session):
    resp_1 = client.post("/tickets", json=PAYLOAD_VALIDO)
    resp_2 = client.post("/tickets", json=PAYLOAD_VALIDO)

    assert resp_1.status_code == 201
    assert resp_2.status_code == 201
    assert resp_1.json()["id"] != resp_2.json()["id"]

    tickets = db_session.scalars(select(Ticket)).all()
    assert len(tickets) == 2


def test_r4_crear_ignora_campos_de_sistema(client, db_session):
    payload = {
        **PAYLOAD_VALIDO,
        "id": "id-forzado-invalido",
        "estado": "Cerrado",
        "asignacion": "Operador Sintético",
        "sla_primera_respuesta_vence_en": "2026-12-01T00:00:00Z",
        "sla_resolucion_vence_en": "2026-12-02T00:00:00Z",
    }

    response = client.post("/tickets", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["id"] != "id-forzado-invalido"
    assert data["estado"] == "Abierto"
    assert data["asignacion"] is None

    guardado = db_session.scalar(select(Ticket).where(Ticket.id == data["id"]))
    assert guardado is not None
    for campo in ("sla_primera_respuesta_vence_en", "sla_resolucion_vence_en"):
        enviado = datetime.fromisoformat(payload[campo]).replace(tzinfo=None)
        assert getattr(guardado, campo).replace(tzinfo=None) != enviado  # los dos en UTC
    assert guardado.sla_primera_respuesta_vence_en == guardado.fecha_creacion + timedelta(minutes=10)
    assert guardado.sla_resolucion_vence_en == guardado.fecha_creacion + timedelta(hours=48)
