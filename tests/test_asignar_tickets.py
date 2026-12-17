import pytest
from sqlalchemy import select

from app.models import Ticket


@pytest.mark.parametrize("ticket_id", ["00000000-0000-0000-0000-000000000000", "no-existe-123"])
def test_r4_asignar_inexistente_devuelve_404(client, db_session, ticket_id):
    response = client.post(
        f"/tickets/{ticket_id}/asignacion",
        json={"asignacion": "Operador Ejemplo"},
    )

    assert response.status_code == 404
    assert "no existe" in response.json()["detail"].lower()
    assert db_session.scalars(select(Ticket)).all() == []
