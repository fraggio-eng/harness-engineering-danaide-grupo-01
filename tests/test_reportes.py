"""MDA-7: reportes para operaciones (specs/007-reportes/spec.md)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.fechas import como_utc
from app.models import Ticket
from app.schemas import TicketDetalleResponse, TicketResumenResponse
from app.services import reportar_cumplimiento_sla

PAYLOAD = {
    "cliente": "ana.gomez@example.com",
    "titulo": "Sin acceso a la VPN",
    "categoria": "Redes",
    "prioridad": "Media",
    "descripcion": "La conexión se corta al iniciar sesión.",
}

FECHAS = (
    "fecha_creacion",
    "fecha_cierre",
    "sla_primera_respuesta_vence_en",
    "sla_resolucion_vence_en",
    "primera_respuesta_en",
)


def sembrar(db_session, **campos):
    """Guarda un ticket directo en la base, con los datos del alta y los campos informados."""
    ticket = Ticket(**{**PAYLOAD, **campos})
    db_session.add(ticket)
    db_session.commit()
    return ticket.id


def leer(db_session, ticket_id):
    """Relee el ticket de la base, sin usar lo que la sesión tenga en memoria."""
    db_session.expire_all()
    return db_session.scalar(select(Ticket).where(Ticket.id == ticket_id))


def test_r12_fechas_en_utc_con_z(client, db_session):
    creado = client.post("/tickets", json=PAYLOAD).json()
    url = f"/tickets/{creado['id']}"

    def verificar(devuelto, con_valor):
        """Cada fecha con valor sale con Z y es la guardada; las demás salen vacías."""
        guardado = leer(db_session, creado["id"])
        for campo in FECHAS:
            if campo in con_valor:
                assert devuelto[campo].endswith("Z"), campo
                assert datetime.fromisoformat(devuelto[campo]) == como_utc(getattr(guardado, campo)), campo
            else:
                assert devuelto.get(campo) is None, campo

    del_alta = {"fecha_creacion", "sla_primera_respuesta_vence_en", "sla_resolucion_vence_en"}
    persona = {"asignacion": "Operador Ejemplo"}
    verificar(creado, del_alta)
    verificar(client.get(url).json(), del_alta)
    verificar(client.get("/tickets").json()[0], {"fecha_creacion"})
    verificar(client.post(f"{url}/asignacion", json=persona).json(), del_alta)
    verificar(client.post(f"{url}/escalamiento").json(), del_alta)
    client.post(f"{url}/asignacion", json=persona)
    assert client.post(f"{url}/respuestas", json={"texto": "Revisamos el acceso."}).status_code == 201
    verificar(client.post(f"{url}/cierre").json(), set(FECHAS))

    # Las fracciones de segundo no se recortan.
    con_fraccion = sembrar(db_session, fecha_creacion=datetime(2026, 1, 5, 9, 30, 0, 123456, tzinfo=timezone.utc))
    assert client.get(f"/tickets/{con_fraccion}").json()["fecha_creacion"] == "2026-01-05T09:30:00.123456Z"

    # Una base que guarda la zona puede devolver otra: SQLite no, por eso se prueba sobre los esquemas.
    otra_zona = datetime(2026, 1, 5, 9, 30, tzinfo=timezone(timedelta(hours=-3)))
    ticket = {
        **creado,
        **{campo: otra_zona for campo in FECHAS},
    }
    for esquema in (TicketDetalleResponse, TicketResumenResponse):
        salida = esquema.model_validate(ticket).model_dump(mode="json")
        for campo in set(FECHAS) & set(salida):
            assert salida[campo] == "2026-01-05T12:30:00Z", campo


def abiertos_por_nivel(client):
    response = client.get("/reportes/abiertos-por-nivel")
    assert response.status_code == 200
    return response.json()


def test_r1_abiertos_por_nivel_cuenta_no_cerrados(client, db_session):
    def niveles():
        return [(fila["nivel"], fila["cantidad"]) for fila in abiertos_por_nivel(client)["niveles"]]

    assert niveles() == [(1, 0), (2, 0), (3, 0)]

    # Los cuatro estados no Cerrados cuentan, también sin vencimientos guardados (S6).
    for estado in ("Abierto", "En proceso", "Derivado", "Bloqueado"):
        sembrar(db_session, estado=estado, nivel=1)
    sembrar(db_session, estado="Derivado", nivel=3)
    for nivel in (1, 2, 3):
        sembrar(db_session, estado="Cerrado", nivel=nivel)

    assert niveles() == [(1, 4), (2, 0), (3, 1)]


def test_r2_abiertos_por_nivel_devuelve_el_total(client, db_session):
    assert abiertos_por_nivel(client).get("total") == 0

    for estado, nivel in (("Abierto", 1), ("Bloqueado", 1), ("En proceso", 2), ("Derivado", 3)):
        sembrar(db_session, estado=estado, nivel=nivel)
        sembrar(db_session, estado="Cerrado", nivel=nivel)

    assert abiertos_por_nivel(client)["total"] == 4


# Fechas fijas y lejanas de hoy: el resultado no depende de cuándo se corren los tests.
VENCE_PRIMERA = datetime(2020, 1, 10, 12, 0, tzinfo=timezone.utc)
VENCE_RESOLUCION = VENCE_PRIMERA + timedelta(days=1)
FUTURO = datetime(2999, 1, 1, tzinfo=timezone.utc)
INSTANTE = timedelta(microseconds=1)
PASADOS = {"sla_primera_respuesta_vence_en": VENCE_PRIMERA, "sla_resolucion_vence_en": VENCE_RESOLUCION}
FUTUROS = {"sla_primera_respuesta_vence_en": FUTURO, "sla_resolucion_vence_en": FUTURO}


def cumplimiento(client):
    response = client.get("/reportes/cumplimiento-sla")
    assert response.status_code == 200
    return response.json()


def totales(reporte, campo):
    """Ese campo en el total de primera respuesta y en el de resolución."""
    return tuple(reporte[sla]["total"].get(campo) for sla in ("primera_respuesta", "resolucion"))


def test_r3_cumplido_si_la_fecha_no_supera_el_vencimiento(client, db_session):
    def cerrado(primera_respuesta_en, fecha_cierre):
        sembrar(
            db_session,
            **PASADOS,
            estado="Cerrado",
            primera_respuesta_en=primera_respuesta_en,
            fecha_cierre=fecha_cierre,
        )

    # Los dos antes; los dos en el instante exacto.
    cerrado(VENCE_PRIMERA - INSTANTE, VENCE_RESOLUCION - INSTANTE)
    cerrado(VENCE_PRIMERA, VENCE_RESOLUCION)
    # Cada SLA por separado: uno cumple solo la primera respuesta y dos cumplen solo la resolución.
    cerrado(VENCE_PRIMERA, VENCE_RESOLUCION + INSTANTE)
    cerrado(VENCE_PRIMERA + INSTANTE, VENCE_RESOLUCION)
    cerrado(VENCE_PRIMERA + INSTANTE, VENCE_RESOLUCION)

    assert totales(cumplimiento(client), "cumplidos") == (3, 4)


A_TIEMPO = {"primera_respuesta_en": VENCE_PRIMERA, "fecha_cierre": VENCE_RESOLUCION}
TARDE = {"primera_respuesta_en": VENCE_PRIMERA + INSTANTE, "fecha_cierre": VENCE_RESOLUCION + INSTANTE}
MARCAS = {"sla_primera_respuesta_vencida": True, "sla_resolucion_vencida": True}


def test_r4_no_cumplido_si_llego_tarde_o_ya_vencio(client, db_session):
    # No cumplen ninguno de los dos: tarde sin marca, tarde con marca, y sin fecha con el plazo vencido.
    sembrar(db_session, **PASADOS, **TARDE, estado="Cerrado")
    sembrar(db_session, **PASADOS, **TARDE, **MARCAS, estado="Cerrado")
    sembrar(db_session, **PASADOS)
    sembrar(db_session, **PASADOS, estado="Bloqueado")
    # Respondido a tiempo y sin cerrar: no cumple solo la resolución.
    sembrar(db_session, **PASADOS, estado="En proceso", primera_respuesta_en=VENCE_PRIMERA)
    # La marca no decide: con las fechas a tiempo, cumple los dos.
    sembrar(db_session, **PASADOS, **A_TIEMPO, **MARCAS, estado="Cerrado")

    reporte = cumplimiento(client)
    assert totales(reporte, "no_cumplidos") == (4, 5)
    assert totales(reporte, "cumplidos") == (2, 1)


def test_r5_en_plazo_si_no_hay_fecha_y_no_vencio(client, db_session):
    sembrar(db_session, **FUTUROS)
    # Respondido y sin cerrar: en plazo solo la resolución.
    sembrar(db_session, **FUTUROS, estado="En proceso", primera_respuesta_en=VENCE_PRIMERA)
    assert totales(cumplimiento(client), "en_plazo") == (1, 2)

    # S2: en el instante exacto del vencimiento sigue en plazo; un instante después, ya no cumple.
    sembrar(db_session, sla_primera_respuesta_vence_en=VENCE_PRIMERA, sla_resolucion_vence_en=VENCE_PRIMERA)

    justo = reportar_cumplimiento_sla(db_session, VENCE_PRIMERA).model_dump()
    assert totales(justo, "en_plazo") == (2, 3)
    assert totales(justo, "no_cumplidos") == (0, 0)

    despues = reportar_cumplimiento_sla(db_session, VENCE_PRIMERA + INSTANTE).model_dump()
    assert totales(despues, "en_plazo") == (1, 2)
    assert totales(despues, "no_cumplidos") == (1, 1)


def test_r6_cerrado_sin_respuesta_no_cumple_primera_respuesta(client, db_session):
    # Cerrado antes de los dos vencimientos y sin respuesta: la resolución sí se cumple.
    sembrar(db_session, **FUTUROS, estado="Cerrado", fecha_cierre=VENCE_RESOLUCION)
    # Cerrado con respuesta a tiempo: cumple los dos.
    sembrar(db_session, **FUTUROS, **A_TIEMPO, estado="Cerrado")
    # Sin respuesta y sin cerrar: sigue en plazo.
    sembrar(db_session, **FUTUROS, estado="Bloqueado")

    reporte = cumplimiento(client)
    assert totales(reporte, "no_cumplidos") == (1, 0)
    assert totales(reporte, "cumplidos") == (1, 2)
    assert totales(reporte, "en_plazo") == (1, 1)


def test_r9_sin_vencimiento_no_entra_en_ese_sla(client, db_session):
    # Sin ningún vencimiento no entra en ninguno, tenga o no fechas de cumplimiento.
    sembrar(db_session)
    sembrar(db_session, estado="Cerrado", fecha_cierre=VENCE_RESOLUCION)
    sembrar(db_session, **A_TIEMPO, estado="Cerrado")
    # Si falta uno solo, el otro sí cuenta.
    sembrar(db_session, sla_primera_respuesta_vence_en=FUTURO)
    sembrar(db_session, sla_resolucion_vence_en=FUTURO)
    sembrar(db_session, sla_resolucion_vence_en=FUTURO)

    reporte = cumplimiento(client)
    assert totales(reporte, "en_plazo") == (1, 2)
    assert totales(reporte, "no_cumplidos") == (0, 0)
    assert totales(reporte, "cumplidos") == (0, 0)


@pytest.mark.parametrize(
    ("cumplen_primera", "cumplen_resolucion", "porcentajes"),
    [
        (2, 1, (66.7, 33.3)),
        (1, 15, (6.3, 93.8)),  # S10: 6,25 es un empate y va hacia arriba; round() daría 6,2.
        (3, 0, (100, 0)),
    ],
    ids=["dos_de_tres", "empate_uno_de_dieciseis", "todos_y_ninguno"],
)
def test_r7_porcentaje_con_un_decimal(client, db_session, cumplen_primera, cumplen_resolucion, porcentajes):
    # Cada ticket cumple un solo SLA: los dos porcentajes salen de los mismos tickets y son distintos.
    solo_primera = {**A_TIEMPO, "fecha_cierre": TARDE["fecha_cierre"]}
    solo_resolucion = {**TARDE, "fecha_cierre": A_TIEMPO["fecha_cierre"]}
    for fechas, cantidad in ((solo_primera, cumplen_primera), (solo_resolucion, cumplen_resolucion)):
        for _ in range(cantidad):
            sembrar(db_session, **PASADOS, **fechas, estado="Cerrado")
    # Los que están en plazo no entran en la cuenta.
    sembrar(db_session, **FUTUROS)

    assert totales(cumplimiento(client), "porcentaje_cumplimiento") == porcentajes


def test_r8_porcentaje_vacio_si_no_hay_nada_para_medir(client, db_session):
    sin_tickets = cumplimiento(client)
    sembrar(db_session, **FUTUROS)
    solo_en_plazo = cumplimiento(client)

    for reporte in (sin_tickets, solo_en_plazo):
        assert "porcentaje_cumplimiento" in reporte["primera_respuesta"]["total"]
        assert totales(reporte, "porcentaje_cumplimiento") == (None, None)


def test_r10_detalle_por_prioridad_siempre_con_las_cuatro(client, db_session):
    def detalle(reporte, sla):
        """Una fila por prioridad, en el orden devuelto: cumplidos, no cumplidos, en plazo y porcentaje."""
        campos = ("prioridad", "cumplidos", "no_cumplidos", "en_plazo", "porcentaje_cumplimiento")
        return [tuple(fila[campo] for campo in campos) for fila in reporte[sla].get("por_prioridad", [])]

    vacio = cumplimiento(client)
    for sla in ("primera_respuesta", "resolucion"):
        assert detalle(vacio, sla) == [(p, 0, 0, 0, None) for p in ("Crítica", "Alta", "Media", "Baja")]

    # Sin tickets de prioridad Media.
    sembrar(db_session, **PASADOS, **A_TIEMPO, prioridad="Crítica", estado="Cerrado")
    sembrar(db_session, **PASADOS, **TARDE, prioridad="Crítica", estado="Cerrado")
    sembrar(db_session, **PASADOS, **A_TIEMPO, prioridad="Alta", estado="Cerrado")
    sembrar(db_session, **FUTUROS, prioridad="Baja")
    sembrar(db_session, **PASADOS, prioridad="Baja", estado="En proceso", primera_respuesta_en=VENCE_PRIMERA)

    reporte = cumplimiento(client)
    assert detalle(reporte, "primera_respuesta") == [
        ("Crítica", 1, 1, 0, 50),
        ("Alta", 1, 0, 0, 100),
        ("Media", 0, 0, 0, None),
        ("Baja", 1, 0, 1, 100),
    ]
    assert detalle(reporte, "resolucion") == [
        ("Crítica", 1, 1, 0, 50),
        ("Alta", 1, 0, 0, 100),
        ("Media", 0, 0, 0, None),
        ("Baja", 0, 1, 1, 0),
    ]
    # El total sigue siendo la suma de las cuatro.
    assert totales(reporte, "cumplidos") == (3, 2)
    assert totales(reporte, "no_cumplidos") == (1, 2)
    assert totales(reporte, "en_plazo") == (1, 1)
    assert totales(reporte, "porcentaje_cumplimiento") == (75, 50)


def test_r11_los_reportes_no_cambian_los_tickets(client, db_session):
    # Con los dos plazos vencidos y sin marcas: lo que la revisión de SLA marcaría y escalaría.
    ids = [
        sembrar(db_session, **PASADOS, estado=estado)
        for estado in ("Abierto", "En proceso", "Derivado", "Bloqueado", "Cerrado")
    ]

    def foto():
        """Todas las columnas de todos los tickets, releídas de la base."""
        tickets = [leer(db_session, ticket_id) for ticket_id in ids]
        return [{c.key: getattr(ticket, c.key) for c in Ticket.__table__.columns} for ticket in tickets]

    antes = foto()
    abiertos_por_nivel(client)
    assert foto() == antes
    cumplimiento(client)
    assert foto() == antes
