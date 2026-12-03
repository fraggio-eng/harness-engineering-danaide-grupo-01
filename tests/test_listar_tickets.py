from datetime import datetime, timedelta, timezone

from app.models import Ticket


def test_listar_tickets_sin_datos_devuelve_lista_vacia(client):
    response = client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == []


def test_listar_tickets_ordena_por_prioridad_y_antiguedad(client, db_session):
    base = datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc)
    tickets = [
        Ticket(
            cliente="Cliente 1",
            titulo="Baja antigua",
            categoria="General",
            prioridad="Baja",
            descripcion="Desc baja",
            fecha_creacion=base,
        ),
        Ticket(
            cliente="Cliente 2",
            titulo="Media reciente",
            categoria="General",
            prioridad="Media",
            descripcion="Desc media reciente",
            fecha_creacion=base + timedelta(minutes=20),
        ),
        Ticket(
            cliente="Cliente 3",
            titulo="Crítica segunda",
            categoria="Redes",
            prioridad="Crítica",
            descripcion="Desc critica 2",
            fecha_creacion=base + timedelta(minutes=10),
        ),
        Ticket(
            cliente="Cliente 4",
            titulo="Alta única",
            categoria="Sistemas",
            prioridad="Alta",
            descripcion="Desc alta",
            fecha_creacion=base + timedelta(minutes=5),
        ),
        Ticket(
            cliente="Cliente 5",
            titulo="Crítica primera",
            categoria="Redes",
            prioridad="Crítica",
            descripcion="Desc critica 1",
            fecha_creacion=base + timedelta(minutes=1),
        ),
        Ticket(
            cliente="Cliente 6",
            titulo="Media antigua",
            categoria="General",
            prioridad="Media",
            descripcion="Desc media antigua",
            fecha_creacion=base + timedelta(minutes=2),
        ),
    ]
    db_session.add_all(tickets)
    db_session.commit()

    response = client.get("/tickets")

    assert response.status_code == 200
    items = response.json()
    assert [item["titulo"] for item in items] == [
        "Crítica primera",
        "Crítica segunda",
        "Alta única",
        "Media antigua",
        "Media reciente",
        "Baja antigua",
    ]


def test_listar_tickets_desempata_misma_prioridad_y_fecha_por_orden_de_alta(client, db_session):
    misma_fecha = datetime(2026, 11, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = Ticket(
        cliente="Cliente A",
        titulo="Alta primero en cargarse",
        categoria="General",
        prioridad="Alta",
        descripcion="Primero",
        fecha_creacion=misma_fecha,
    )
    t2 = Ticket(
        cliente="Cliente B",
        titulo="Alta segundo en cargarse",
        categoria="General",
        prioridad="Alta",
        descripcion="Segundo",
        fecha_creacion=misma_fecha,
    )
    db_session.add(t1)
    db_session.flush()
    db_session.add(t2)
    db_session.commit()

    response = client.get("/tickets")

    assert response.status_code == 200
    assert [item["titulo"] for item in response.json()] == [
        "Alta primero en cargarse",
        "Alta segundo en cargarse",
    ]


def test_listar_tickets_incluye_campos_requeridos_e_identificador(client):
    creado = client.post(
        "/tickets",
        json={
            "cliente": "Cliente Listado SA",
            "titulo": "Cortes intermitentes",
            "categoria": "Conectividad",
            "prioridad": "Media",
            "descripcion": "Se pierde conexión cada 15 minutos.",
        },
    ).json()

    response = client.get("/tickets")

    assert response.status_code == 200
    items = response.json()
    assert len(items) == 1
    assert items[0] == {
        "id": creado["id"],
        "titulo": "Cortes intermitentes",
        "descripcion": "Se pierde conexión cada 15 minutos.",
        "fecha_creacion": creado["fecha_creacion"],
        "prioridad": "Media",
        "asignacion": None,
        "estado": "Abierto",
    }
