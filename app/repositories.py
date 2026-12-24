from datetime import datetime, timezone

from sqlalchemy import and_, case, func, not_, null, or_, select, update
from sqlalchemy.orm import Session

from app.models import Respuesta, Ticket
from app.schemas import PRIORIDADES_VALIDAS, TicketCreate
from app.sla import calcular_vencimientos

CLIENTE_ANONIMO = "Cliente anónimo"
"""Valor fijo que reemplaza al cliente cuando el ticket se cierra (MDA-3 R7)."""

VALORES_ESCALAMIENTO = {"nivel": Ticket.nivel + 1, "estado": "Derivado", "asignacion": None}
"""Lo que escribe un escalamiento, manual (MDA-5 R5 y R6) o por SLA vencido (MDA-6 R5 y R6)."""


def crear_ticket_en_bd(db: Session, datos: TicketCreate) -> Ticket:
    """Persiste un nuevo ticket con valores iniciales de MDA-1 y sus vencimientos de SLA (MDA-4).

    La fecha de creación y los vencimientos salen del mismo instante.
    """
    ahora = datetime.now(timezone.utc)
    ticket = Ticket(
        cliente=datos.cliente,
        titulo=datos.titulo,
        categoria=datos.categoria,
        prioridad=datos.prioridad,
        descripcion=datos.descripcion,
        fecha_creacion=ahora,
        **calcular_vencimientos(ahora, datos.prioridad),
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def obtener_ticket_por_id_en_bd(db: Session, ticket_id: str) -> Ticket | None:
    """Busca un ticket por su identificador único."""
    return db.scalar(select(Ticket).where(Ticket.id == ticket_id))


def asignar_ticket_en_bd(db: Session, ticket_id: str, asignacion: str) -> int:
    """Guarda la persona asignada y pasa el ticket a En proceso, solo si sigue Abierto o Derivado, en un solo UPDATE.

    Devuelve las filas cambiadas.
    """
    resultado = db.execute(
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.estado.in_(("Abierto", "Derivado")))
        .values(asignacion=asignacion, estado="En proceso")
    )
    db.commit()
    return resultado.rowcount


def crear_respuesta_en_bd(db: Session, ticket: Ticket, texto: str) -> Respuesta:
    """Guarda una respuesta de texto asociada al ticket y, en la misma transacción, la fecha de la primera respuesta (MDA-4)."""
    respuesta = Respuesta(ticket_id=ticket.id, texto=texto)
    db.add(respuesta)
    registrar_primera_respuesta_en_bd(db, ticket.id, datetime.now(timezone.utc))
    db.commit()
    db.refresh(respuesta)
    return respuesta


def registrar_primera_respuesta_en_bd(db: Session, ticket_id: str, ahora: datetime) -> int:
    """Guarda la fecha de la primera respuesta del ticket, solo si todavía no tiene, en un solo UPDATE, sin commit.

    Devuelve las filas cambiadas.
    """
    resultado = db.execute(
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.primera_respuesta_en.is_(None))
        .values(primera_respuesta_en=ahora)
    )
    return resultado.rowcount


def cerrar_ticket_en_bd(db: Session, ticket_id: str) -> int:
    """Pasa el ticket a Cerrado, guarda la fecha de cierre y anonimiza el cliente, solo si sigue En proceso, en un solo UPDATE.

    Devuelve las filas cambiadas.
    """
    resultado = db.execute(
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.estado == "En proceso")
        .values(
            estado="Cerrado",
            cliente=CLIENTE_ANONIMO,
            fecha_cierre=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return resultado.rowcount


def escalar_ticket_en_bd(db: Session, ticket_id: str) -> int:
    """Sube un nivel el ticket, lo pasa a Derivado y vacía la asignación, solo si sigue En proceso y por debajo del nivel 3, en un solo UPDATE.

    Devuelve las filas cambiadas.
    """
    resultado = db.execute(
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.estado == "En proceso", Ticket.nivel < 3)
        .values(**VALORES_ESCALAMIENTO)
    )
    db.commit()
    return resultado.rowcount


def revisar_sla_en_bd(db: Session, ahora: datetime) -> tuple[int, int]:
    """Marca los SLA vencidos a la fecha `ahora` y escala los tickets que reciben su primera marca (MDA-6).

    Un UPDATE marca y escala en la misma sentencia; el otro, con la condición opuesta, solo marca. Los dos
    van en una sola transacción: un ticket nunca queda marcado y sin escalar.

    Devuelve cuántos tickets recibieron una marca nueva y cuántos se escalaron.
    """
    primera_vencida = and_(
        Ticket.sla_primera_respuesta_vence_en < ahora, Ticket.primera_respuesta_en.is_(None)
    )
    resolucion_vencida = Ticket.sla_resolucion_vence_en < ahora
    sin_marca_primera = Ticket.sla_primera_respuesta_vencida.is_(False)
    sin_marca_resolucion = Ticket.sla_resolucion_vencida.is_(False)
    marca_nueva = or_(
        and_(primera_vencida, sin_marca_primera), and_(resolucion_vencida, sin_marca_resolucion)
    )
    escalable = and_(
        sin_marca_primera,
        sin_marca_resolucion,
        Ticket.estado.in_(("Abierto", "En proceso", "Derivado")),
        Ticket.nivel < 3,
    )
    marcar = (
        update(Ticket)
        .where(Ticket.estado != "Cerrado", marca_nueva)
        .values(
            sla_primera_respuesta_vencida=case(
                (primera_vencida, True), else_=Ticket.sla_primera_respuesta_vencida
            ),
            sla_resolucion_vencida=case((resolucion_vencida, True), else_=Ticket.sla_resolucion_vencida),
        )
        .execution_options(synchronize_session=False)
    )
    escalados = db.execute(marcar.where(escalable).values(**VALORES_ESCALAMIENTO)).rowcount
    solo_marcados = db.execute(marcar.where(not_(escalable))).rowcount
    db.commit()
    db.expire_all()
    return escalados + solo_marcados, escalados


def contar_abiertos_por_nivel_en_bd(db: Session) -> dict[int, int]:
    """Cuenta los tickets no Cerrados de cada nivel. Un nivel sin tickets no aparece (MDA-7 R1)."""
    filas = db.execute(
        select(Ticket.nivel, func.count()).where(Ticket.estado != "Cerrado").group_by(Ticket.nivel)
    )
    return {nivel: cantidad for nivel, cantidad in filas}


def contar_cumplimiento_sla_en_bd(db: Session, ahora: datetime) -> list[tuple[str, str | None, str | None, int]]:
    """Clasifica cada ticket en los dos SLA a la fecha `ahora`, según sus fechas guardadas, y cuenta cada combinación (MDA-7).

    Devuelve filas (prioridad, clase de primera respuesta, clase de resolución, cantidad). Sin vencimiento guardado, la clase es None.
    Agrupa sobre una subconsulta: PostgreSQL puede rechazar agrupar por un CASE con parámetros repetidos.
    """

    def clase(vence_en, cumplida_en, ya_no_llega):
        return case(
            (vence_en.is_(None), null()),
            (cumplida_en <= vence_en, "cumplidos"),
            (or_(cumplida_en > vence_en, and_(cumplida_en.is_(None), ya_no_llega)), "no_cumplidos"),
            else_="en_plazo",
        )

    primera_vence_en, resolucion_vence_en = Ticket.sla_primera_respuesta_vence_en, Ticket.sla_resolucion_vence_en
    # Un Cerrado sin respuesta ya no la va a tener, aunque el plazo no haya pasado (R6).
    sin_primera_respuesta = or_(primera_vence_en < ahora, Ticket.estado == "Cerrado")
    clases = select(
        Ticket.prioridad,
        clase(primera_vence_en, Ticket.primera_respuesta_en, sin_primera_respuesta).label("primera_respuesta"),
        clase(resolucion_vence_en, Ticket.fecha_cierre, resolucion_vence_en < ahora).label("resolucion"),
    ).subquery()
    grupo = (clases.c.prioridad, clases.c.primera_respuesta, clases.c.resolucion)
    return [tuple(fila) for fila in db.execute(select(*grupo, func.count()).group_by(*grupo))]


def listar_tickets_ordenados_en_bd(
    db: Session,
    estado: str | None = None,
    prioridad: str | None = None,
    cliente: str | None = None,
    nivel: int | None = None,
) -> list[Ticket]:
    """Lista los tickets por prioridad (Crítica→Baja) y luego del más antiguo al más reciente.

    Cada filtro informado se compara por igualdad exacta con el valor guardado.
    """
    orden_prioridad = case(
        {valor_prioridad: idx for idx, valor_prioridad in enumerate(PRIORIDADES_VALIDAS)},
        value=Ticket.prioridad,
        else_=len(PRIORIDADES_VALIDAS),
    )
    stmt = select(Ticket)
    if estado is not None:
        stmt = stmt.where(Ticket.estado == estado)
    if prioridad is not None:
        stmt = stmt.where(Ticket.prioridad == prioridad)
    if cliente is not None:
        stmt = stmt.where(Ticket.cliente == cliente)
    if nivel is not None:
        stmt = stmt.where(Ticket.nivel == nivel)
    stmt = stmt.order_by(orden_prioridad, Ticket.fecha_creacion.asc(), Ticket.seq.asc())
    return list(db.scalars(stmt).all())


