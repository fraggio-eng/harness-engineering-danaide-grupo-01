import pytest


PAYLOAD_CONSULTA = {
    "cliente": "Cliente Consulta SRL",
    "titulo": "Falla en acceso remoto",
    "categoria": "Seguridad",
    "prioridad": "Crítica",
    "descripcion": "El token temporal expira antes de completar el ingreso.",
}


def test_r7_consultar_existente_devuelve_detalle(client):
    creado = client.post("/tickets", json=PAYLOAD_CONSULTA).json()

    response = client.get(f"/tickets/{creado['id']}")

    assert response.status_code == 200
    detalle = response.json()
    assert detalle == {
        "id": creado["id"],
        "cliente": PAYLOAD_CONSULTA["cliente"],
        "titulo": PAYLOAD_CONSULTA["titulo"],
        "categoria": PAYLOAD_CONSULTA["categoria"],
        "descripcion": PAYLOAD_CONSULTA["descripcion"],
        "fecha_creacion": creado["fecha_creacion"],
        "fecha_cierre": None,
        "sla_primera_respuesta_vence_en": creado["sla_primera_respuesta_vence_en"],
        "sla_resolucion_vence_en": creado["sla_resolucion_vence_en"],
        "primera_respuesta_en": None,
        "sla_primera_respuesta_vencida": False,
        "sla_resolucion_vencida": False,
        "prioridad": PAYLOAD_CONSULTA["prioridad"],
        "asignacion": None,
        "estado": "Abierto",
        "nivel": 1,
        "respuestas": [],
    }


@pytest.mark.parametrize(
    "ticket_id",
    ["00000000-0000-0000-0000-000000000000", "no-existe-123"],
)
def test_r8_consultar_inexistente_devuelve_404(client, ticket_id):
    response = client.get(f"/tickets/{ticket_id}")

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()


PAYLOAD_EN_PROCESO = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}


def test_r9_consultar_devuelve_respuestas_en_orden(client):
    con_respuestas = client.post("/tickets", json=PAYLOAD_EN_PROCESO).json()
    sin_respuestas = client.post("/tickets", json=PAYLOAD_EN_PROCESO).json()
    for ticket in (con_respuestas, sin_respuestas):
        assert ticket["respuestas"] == []
        asignado = client.post(f"/tickets/{ticket['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})
        assert asignado.json()["respuestas"] == []
    client.post(
        f"/tickets/{con_respuestas['id']}/respuestas",
        json={"texto": "Revisamos el acceso.", "autor": "ana.gomez@example.com"},
    )
    client.post(
        f"/tickets/{con_respuestas['id']}/respuestas",
        json={"texto": "Reiniciamos la conexión."},
    )

    detalle = client.get(f"/tickets/{con_respuestas['id']}").json()
    vacio = client.get(f"/tickets/{sin_respuestas['id']}").json()

    assert detalle.get("respuestas") == [
        {"texto": "Revisamos el acceso."},
        {"texto": "Reiniciamos la conexión."},
    ]
    assert vacio.get("respuestas") == []
