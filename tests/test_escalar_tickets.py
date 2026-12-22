"""MDA-5: escalar de nivel (specs/005-escalar/spec.md)."""
import pytest
from sqlalchemy import select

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
