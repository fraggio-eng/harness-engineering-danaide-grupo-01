import pytest


PAYLOAD_CONSULTA = {
    "cliente": "Cliente Consulta SRL",
    "titulo": "Falla en acceso remoto",
    "categoria": "Seguridad",
    "prioridad": "Crítica",
    "descripcion": "El token temporal expira antes de completar el ingreso.",
}


def test_consultar_ticket_existente_devuelve_detalle_completo(client):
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
        "prioridad": PAYLOAD_CONSULTA["prioridad"],
        "asignacion": None,
        "estado": "Abierto",
    }


@pytest.mark.parametrize(
    "ticket_id",
    ["00000000-0000-0000-0000-000000000000", "no-existe-123"],
)
def test_consultar_ticket_inexistente_o_formato_desconocido_devuelve_404(client, ticket_id):
    response = client.get(f"/tickets/{ticket_id}")

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
