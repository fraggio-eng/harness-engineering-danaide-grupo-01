"""MDA-5: escalar de nivel (specs/005-escalar/spec.md)."""
import pytest
from sqlalchemy import select

from app.models import Ticket
from app.repositories import asignar_ticket_en_bd, escalar_ticket_en_bd

PRIORIDADES = ["Crítica", "Alta", "Media", "Baja"]


def payload_ticket(prioridad):
    return {
        "cliente": "ana.gomez@example.com",
        "titulo": "Sin acceso a la VPN",
        "categoria": "Redes",
        "prioridad": prioridad,
        "descripcion": "La conexión se corta al iniciar sesión.",
    }


def test_r1_crear_asigna_nivel_1(client, db_session):
    for prioridad in PRIORIDADES:
        response = client.post("/tickets", json=payload_ticket(prioridad))
        assert response.status_code == 201

        ticket = db_session.scalar(select(Ticket).where(Ticket.id == response.json()["id"]))
        assert ticket.nivel == 1, prioridad


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r2_escalar_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(f"/tickets/{ticket_id}/escalamiento")

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []


@pytest.mark.parametrize(
    ("estado", "nivel", "asignacion"),
    [
        ("Abierto", 1, None),
        ("Derivado", 2, None),
        ("Bloqueado", 1, "Operador Ejemplo"),
        # En nivel 3 y sin estar En proceso, gana el rechazo por estado.
        ("Cerrado", 3, "Operador Ejemplo"),
    ],
)
def test_r3_escalar_rechaza_si_no_esta_en_proceso(client, db_session, estado, nivel, asignacion):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    if estado != "Abierto":
        ticket = db_session.scalar(consulta)
        ticket.estado = estado
        ticket.nivel = nivel
        ticket.asignacion = asignacion
        db_session.commit()

    response = client.post(f"/tickets/{creado['id']}/escalamiento")

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "en proceso" in detalle and "escalar" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.estado, ticket.nivel, ticket.asignacion) == (estado, nivel, asignacion)


def test_r4_escalar_rechaza_en_nivel_3(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    db_session.scalar(consulta).nivel = 3
    db_session.commit()

    response = client.post(f"/tickets/{creado['id']}/escalamiento")

    assert response.status_code == 409
    assert "nivel 3" in response.json()["detail"].lower()
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.estado, ticket.nivel, ticket.asignacion) == ("En proceso", 3, "Operador Ejemplo")


def test_r5_escalar_sube_un_nivel(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    consulta = select(Ticket).where(Ticket.id == creado["id"])

    for nivel_esperado in (2, 3):
        # Se siembra En proceso: asignar un ticket Derivado entra en R7.
        ticket = db_session.scalar(consulta)
        ticket.estado = "En proceso"
        ticket.asignacion = "Operador Ejemplo"
        db_session.commit()

        # El cuerpo se ignora: no permite saltear niveles.
        response = client.post(f"/tickets/{creado['id']}/escalamiento", json={"nivel": 3})

        assert response.status_code == 200
        db_session.expire_all()
        assert db_session.scalar(consulta).nivel == nivel_esperado


def test_r6_escalar_pasa_a_derivado_sin_asignacion_ni_otros_cambios(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Alta")).json()
    url = f"/tickets/{creado['id']}"
    client.post(f"{url}/asignacion", json={"asignacion": "Operador Ejemplo"})
    client.post(f"{url}/respuestas", json={"texto": "Revisamos el acceso."})
    client.post(f"{url}/respuestas", json={"texto": "Reiniciamos la VPN."})
    consulta = select(Ticket).where(Ticket.id == creado["id"])
    cambian = {"estado", "asignacion", "nivel"}
    columnas = [c.key for c in Ticket.__table__.columns if c.key not in cambian]
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    base_antes = {columna: getattr(ticket, columna) for columna in columnas}
    assert base_antes["primera_respuesta_en"] is not None
    assert base_antes["sla_primera_respuesta_vence_en"] is not None
    assert base_antes["sla_resolucion_vence_en"] is not None
    detalle_antes = client.get(url).json()

    response = client.post(f"{url}/escalamiento")

    assert response.status_code == 200
    escalado = response.json()
    assert escalado["estado"] == "Derivado"
    assert escalado["asignacion"] is None
    assert escalado["respuestas"] == [
        {"texto": "Revisamos el acceso."},
        {"texto": "Reiniciamos la VPN."},
    ]
    for campo in detalle_antes.keys() - cambian:
        assert escalado[campo] == detalle_antes[campo], campo
    db_session.expire_all()
    ticket = db_session.scalar(consulta)
    assert (ticket.estado, ticket.asignacion) == ("Derivado", None)
    assert {columna: getattr(ticket, columna) for columna in columnas} == base_antes
    assert [r.texto for r in ticket.respuestas] == ["Revisamos el acceso.", "Reiniciamos la VPN."]


def test_r7_asignar_derivado_pasa_a_en_proceso_sin_cambiar_nivel(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    url = f"/tickets/{creado['id']}"
    client.post(f"{url}/asignacion", json={"asignacion": "Otra Persona Ejemplo"})
    assert client.post(f"{url}/escalamiento").json()["estado"] == "Derivado"

    response = client.post(f"{url}/asignacion", json={"asignacion": "  Operador Ejemplo  "})

    assert response.status_code == 200
    assert response.json()["asignacion"] == "Operador Ejemplo"
    assert response.json()["estado"] == "En proceso"
    db_session.expire_all()
    ticket = db_session.scalar(select(Ticket).where(Ticket.id == creado["id"]))
    assert (ticket.estado, ticket.nivel, ticket.asignacion) == ("En proceso", 2, "Operador Ejemplo")


def test_r8_consultar_devuelve_nivel(client):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    url = f"/tickets/{creado['id']}"
    assert client.get(url).json().get("nivel") == 1
    assert creado.get("nivel") == 1

    asignado = client.post(f"{url}/asignacion", json={"asignacion": "Operador Ejemplo"}).json()
    assert asignado.get("nivel") == 1

    escalado = client.post(f"{url}/escalamiento").json()
    assert escalado.get("nivel") == 2
    assert client.get(url).json().get("nivel") == 2


def test_r9_listar_devuelve_nivel(client):
    def alta(prioridad, escalar=False):
        creado = client.post("/tickets", json=payload_ticket(prioridad)).json()
        if escalar:
            client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
            client.post(f"/tickets/{creado['id']}/escalamiento")
        return creado["id"]

    baja = alta("Baja", escalar=True)
    media_1 = alta("Media", escalar=True)
    media_2 = alta("Media")
    critica = alta("Crítica")

    response = client.get("/tickets")

    assert response.status_code == 200
    assert [(item["id"], item.get("nivel")) for item in response.json()] == [
        (critica, 1),
        (media_1, 2),
        (media_2, 1),
        (baja, 2),
    ]


@pytest.mark.parametrize(
    ("filtros", "titulos_esperados"),
    [
        ({"nivel": "2"}, ["Crítica luis n2", "Alta ana n2", "Alta luis n2", "Baja ana n2"]),
        ({"nivel": "2", "estado": "En proceso"}, ["Alta ana n2", "Alta luis n2"]),
        ({"nivel": "2", "prioridad": "Alta"}, ["Alta ana n2", "Alta luis n2"]),
        ({"nivel": "2", "cliente": "ana.gomez@example.com"}, ["Alta ana n2", "Baja ana n2"]),
        (
            {"nivel": "2", "estado": "En proceso", "prioridad": "Alta", "cliente": "ana.gomez@example.com"},
            ["Alta ana n2"],
        ),
        ({"nivel": "  2  "}, ["Crítica luis n2", "Alta ana n2", "Alta luis n2", "Baja ana n2"]),
        ({"nivel": "3"}, []),
    ],
    ids=["nivel", "con_estado", "con_prioridad", "con_cliente", "los_cuatro", "con_espacios", "sin_tickets"],
)
def test_r10_listar_filtra_por_nivel(client, filtros, titulos_esperados):
    def alta(titulo, cliente, prioridad, escalar=False, en_proceso=False):
        datos = {**payload_ticket(prioridad), "titulo": titulo, "cliente": cliente}
        url = f"/tickets/{client.post('/tickets', json=datos).json()['id']}"
        if escalar:
            client.post(f"{url}/asignacion", json={"asignacion": "Operador Ejemplo"})
            client.post(f"{url}/escalamiento")
        if en_proceso:
            client.post(f"{url}/asignacion", json={"asignacion": "Operador Ejemplo"})

    alta("Baja ana n2", "ana.gomez@example.com", "Baja", escalar=True)
    alta("Alta ana n1", "ana.gomez@example.com", "Alta", en_proceso=True)
    alta("Alta ana n2", "ana.gomez@example.com", "Alta", escalar=True, en_proceso=True)
    alta("Alta luis n2", "luis.perez@example.com", "Alta", escalar=True, en_proceso=True)
    alta("Crítica luis n2", "luis.perez@example.com", "Crítica", escalar=True)
    alta("Crítica ana n1", "ana.gomez@example.com", "Crítica")

    response = client.get("/tickets", params=filtros)

    assert response.status_code == 200
    assert [item["titulo"] for item in response.json()] == titulos_esperados


@pytest.mark.parametrize("nivel", ["0", "4", "abc", "1.5", "   "])
def test_r11_listar_rechaza_nivel_fuera_de_rango(client, nivel):
    client.post("/tickets", json=payload_ticket("Media"))

    response = client.get("/tickets", params={"nivel": nivel})

    assert response.status_code == 422
    assert "nivel" in response.json()["detail"].lower()


def test_asignar_rechazado_informa_abierto_o_derivado(client, db_session):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()
    db_session.scalar(select(Ticket).where(Ticket.id == creado["id"])).estado = "Bloqueado"
    db_session.commit()

    response = client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "abierto" in detalle and "derivado" in detalle


def test_escalar_no_informa_nivel_3_si_lo_asignan_antes_de_releer(client, db_session, monkeypatch):
    creado = client.post("/tickets", json=payload_ticket("Media")).json()

    def escalar_y_que_otra_persona_lo_asigne(db, ticket_id):
        filas = escalar_ticket_en_bd(db, ticket_id)
        assert asignar_ticket_en_bd(db, ticket_id, "Operador Ejemplo") == 1
        return filas

    monkeypatch.setattr("app.services.escalar_ticket_en_bd", escalar_y_que_otra_persona_lo_asigne)

    response = client.post(f"/tickets/{creado['id']}/escalamiento")

    assert response.status_code == 409
    detalle = response.json()["detail"].lower()
    assert "nivel 3" not in detalle
    assert "en proceso" in detalle and "escalar" in detalle
    db_session.expire_all()
    ticket = db_session.scalar(select(Ticket).where(Ticket.id == creado["id"]))
    assert (ticket.estado, ticket.nivel, ticket.asignacion) == ("En proceso", 1, "Operador Ejemplo")
