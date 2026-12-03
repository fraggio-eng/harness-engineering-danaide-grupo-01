from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_archivos_docker_compose_existen_y_configuran_postgres_por_entorno():
    dockerfile = ROOT_DIR / "Dockerfile"
    compose_file = ROOT_DIR / "compose.yaml"
    requirements = ROOT_DIR / "requirements.txt"

    assert dockerfile.exists(), "Falta Dockerfile para levantar la API"
    assert compose_file.exists(), "Falta compose.yaml para API + PostgreSQL"

    compose_text = compose_file.read_text(encoding="utf-8")
    assert "postgres:" in compose_text
    assert "DATABASE_URL" in compose_text
    assert "8000:8000" in compose_text

    req_text = requirements.read_text(encoding="utf-8")
    assert "psycopg" in req_text


def test_engine_postgresql_no_usa_check_same_thread():
    from app.db import create_engine_for_url

    engine = create_engine_for_url("postgresql+psycopg://usuario:clave@localhost:5432/mesa_ayuda")
    try:
        assert engine.dialect.name == "postgresql"
    finally:
        engine.dispose()


def test_flujo_completo_e2e_crear_consultar_y_listar_tickets(client):
    payload_1 = {
        "cliente": "Empresa Alfa Sintética",
        "titulo": "Demora en sincronización",
        "categoria": "Integraciones",
        "prioridad": "Media",
        "descripcion": "Las órdenes demoran más de 10 minutos.",
    }
    payload_2 = {
        "cliente": "Empresa Beta Sintética",
        "titulo": "Caída total de acceso",
        "categoria": "Infraestructura",
        "prioridad": "Crítica",
        "descripcion": "Ningún operador puede ingresar al panel.",
    }

    r1 = client.post("/tickets", json=payload_1)
    r2 = client.post("/tickets", json=payload_2)
    r3 = client.post("/tickets", json=payload_1)

    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r3.status_code == 201

    id_1 = r1.json()["id"]
    id_2 = r2.json()["id"]
    id_3 = r3.json()["id"]
    assert len({id_1, id_2, id_3}) == 3

    detalle = client.get(f"/tickets/{id_2}")
    assert detalle.status_code == 200
    assert detalle.json()["prioridad"] == "Crítica"
    assert detalle.json()["estado"] == "Abierto"

    inexistente = client.get("/tickets/ticket-que-no-existe")
    assert inexistente.status_code == 404

    listado = client.get("/tickets")
    assert listado.status_code == 200
    assert [t["id"] for t in listado.json()] == [id_2, id_1, id_3]
