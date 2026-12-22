from datetime import datetime, timedelta, timezone

import pytest

from app.models import Ticket


def test_r9_listar_sin_datos_devuelve_vacio(client):
    response = client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == []


def test_r9_listar_ordena_por_prioridad_y_antiguedad(client, db_session):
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


def test_r9_listar_desempata_por_orden_de_alta(client, db_session):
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


def test_r9_listar_incluye_campos_requeridos(client):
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
        "nivel": 1,
    }


def test_r10_listar_sin_filtros_conserva_orden_mda1(client):
    def alta(titulo, prioridad):
        return client.post(
            "/tickets",
            json={
                "cliente": "ana.gomez@example.com",
                "titulo": titulo,
                "categoria": "Redes",
                "prioridad": prioridad,
                "descripcion": f"Descripción de {titulo}.",
            },
        ).json()

    baja = alta("Baja", "Baja")
    critica_1 = alta("Crítica primera", "Crítica")
    media = alta("Media", "Media")
    alta_en_proceso = alta("Alta en proceso", "Alta")
    critica_2 = alta("Crítica segunda", "Crítica")
    client.post(
        f"/tickets/{alta_en_proceso['id']}/asignacion",
        json={"asignacion": "Operador Ejemplo"},
    )

    response = client.get("/tickets")

    assert response.status_code == 200
    campos = ("id", "titulo", "descripcion", "fecha_creacion", "prioridad")
    esperado = [
        {**{c: t[c] for c in campos}, "asignacion": None, "estado": "Abierto", "nivel": 1}
        for t in (critica_1, critica_2, alta_en_proceso, media, baja)
    ]
    esperado[2].update(asignacion="Operador Ejemplo", estado="En proceso")
    assert response.json() == esperado


@pytest.mark.parametrize(
    ("filtros", "titulos_esperados"),
    [
        ({"estado": "En proceso"}, ["Alta otro en proceso", "Media ana en proceso"]),
        ({"prioridad": "Alta"}, ["Alta ana abierto", "Alta otro en proceso"]),
        ({"cliente": "ana.gomez@example.com"}, ["Crítica ana abierto", "Alta ana abierto", "Media ana en proceso"]),
        (
            {"estado": "Abierto", "prioridad": "Alta", "cliente": "ana.gomez@example.com"},
            ["Alta ana abierto"],
        ),
        ({"cliente": "  ana.gomez@example.com  "}, ["Crítica ana abierto", "Alta ana abierto", "Media ana en proceso"]),
        ({"estado": "  En proceso  "}, ["Alta otro en proceso", "Media ana en proceso"]),
        ({"prioridad": "  Alta  "}, ["Alta ana abierto", "Alta otro en proceso"]),
        ({"cliente": "Ana.Gomez@example.com"}, []),
        ({"estado": "Cerrado"}, []),
        ({"cliente": "sin.tickets@example.com"}, []),
    ],
    ids=[
        "estado",
        "prioridad",
        "cliente",
        "los_tres",
        "cliente_con_espacios",
        "estado_con_espacios",
        "prioridad_con_espacios",
        "cliente_otra_mayuscula",
        "estado_sin_tickets",
        "cliente_sin_tickets",
    ],
)
def test_r11_listar_filtra_por_estado_prioridad_y_cliente(client, filtros, titulos_esperados):
    def alta(titulo, cliente, prioridad, en_proceso=False):
        creado = client.post(
            "/tickets",
            json={
                "cliente": cliente,
                "titulo": titulo,
                "categoria": "Redes",
                "prioridad": prioridad,
                "descripcion": f"Descripción de {titulo}.",
            },
        ).json()
        if en_proceso:
            client.post(f"/tickets/{creado['id']}/asignacion", json={"asignacion": "Operador Ejemplo"})

    alta("Alta ana abierto", "ana.gomez@example.com", "Alta")
    alta("Media ana en proceso", "ana.gomez@example.com", "Media", en_proceso=True)
    alta("Alta otro en proceso", "luis.perez@example.com", "Alta", en_proceso=True)
    alta("Crítica ana abierto", "ana.gomez@example.com", "Crítica")
    alta("Baja otro abierto", "luis.perez@example.com", "Baja")

    response = client.get("/tickets", params=filtros)

    assert response.status_code == 200
    assert [item["titulo"] for item in response.json()] == titulos_esperados


@pytest.mark.parametrize(
    "filtros",
    [
        {"prioridad": "alta"},
        {"prioridad": "URGENTE"},
        {"estado": "en proceso"},
        {"estado": "Resuelto"},
        {"estado": "   "},
        {"prioridad": "   "},
        {"cliente": "   "},
    ],
    ids=[
        "prioridad_minuscula",
        "prioridad_inexistente",
        "estado_minuscula",
        "estado_inexistente",
        "estado_vacio",
        "prioridad_vacia",
        "cliente_vacio",
    ],
)
def test_r12_listar_rechaza_filtro_fuera_de_catalogo(client, filtros):
    client.post(
        "/tickets",
        json={
            "cliente": "ana.gomez@example.com",
            "titulo": "Sin acceso a la VPN",
            "categoria": "Redes",
            "prioridad": "Alta",
            "descripcion": "La conexión se corta al iniciar sesión.",
        },
    )

    response = client.get("/tickets", params=filtros)

    assert response.status_code == 422
