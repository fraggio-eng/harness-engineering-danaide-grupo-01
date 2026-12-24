from collections import Counter
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.models import Respuesta, Ticket
from app.repositories import (
    asignar_ticket_en_bd,
    cerrar_ticket_en_bd,
    contar_abiertos_por_nivel_en_bd,
    contar_cumplimiento_sla_en_bd,
    crear_respuesta_en_bd,
    crear_ticket_en_bd,
    escalar_ticket_en_bd,
    listar_tickets_ordenados_en_bd,
    obtener_ticket_por_id_en_bd,
    revisar_sla_en_bd,
)
from app.schemas import (
    ESTADOS_VALIDOS,
    NIVELES_VALIDOS,
    PRIORIDADES_VALIDAS,
    AbiertosDeNivel,
    AbiertosPorNivelResponse,
    CantidadesDePrioridad,
    CantidadesSla,
    CumplimientoDeSla,
    CumplimientoSlaResponse,
    RespuestaCreate,
    RevisionSlaResponse,
    TicketAsignacion,
    TicketCreate,
)


class EstadoNoPermiteAsignar(Exception):
    """El ticket existe, pero su estado no permite asignarlo."""


class EstadoNoPermiteResponder(Exception):
    """El ticket existe, pero su estado no permite responderlo."""


class EstadoNoPermiteCerrar(Exception):
    """El ticket existe, pero su estado no permite cerrarlo."""


class EstadoNoPermiteEscalar(Exception):
    """El ticket existe, pero su estado no permite escalarlo."""


class NivelNoPermiteEscalar(Exception):
    """El ticket está En proceso, pero ya está en el nivel 3."""


class FiltroInvalido(Exception):
    """Un filtro del listado está fuera de catálogo o vacío después de recortar."""


def registrar_ticket(db: Session, datos: TicketCreate) -> Ticket:
    """Crea y registra un nuevo ticket en estado inicial Abierto, con sus vencimientos de SLA."""
    return crear_ticket_en_bd(db, datos)


def consultar_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Devuelve un ticket por su identificador único o None si no existe."""
    return obtener_ticket_por_id_en_bd(db, ticket_id)


def asignar_ticket(db: Session, ticket_id: str, datos: TicketAsignacion) -> Ticket | None:
    """Asigna una persona al ticket y lo pasa a En proceso con una actualización condicional, solo si sigue Abierto o Derivado.

    Devuelve None si no existe y levanta EstadoNoPermiteAsignar si existe en otro estado.
    """
    if asignar_ticket_en_bd(db, ticket_id, datos.asignacion) == 0:
        if obtener_ticket_por_id_en_bd(db, ticket_id) is None:
            return None
        raise EstadoNoPermiteAsignar
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    db.refresh(ticket)
    return ticket


def responder_ticket(db: Session, ticket_id: str, datos: RespuestaCreate) -> Respuesta | None:
    """Guarda una respuesta en un ticket En proceso. Devuelve None si el ticket no existe."""
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    if ticket is None:
        return None
    if ticket.estado != "En proceso":
        raise EstadoNoPermiteResponder
    return crear_respuesta_en_bd(db, ticket, datos.texto)


def cerrar_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Pasa el ticket a Cerrado, guarda la fecha de cierre y anonimiza el cliente con una actualización condicional, solo si sigue En proceso.

    Devuelve None si no existe y levanta EstadoNoPermiteCerrar si existe en otro estado.
    """
    if cerrar_ticket_en_bd(db, ticket_id) == 0:
        if obtener_ticket_por_id_en_bd(db, ticket_id) is None:
            return None
        raise EstadoNoPermiteCerrar
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    db.refresh(ticket)
    return ticket


def escalar_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Escala un ticket al nivel siguiente con una actualización condicional, solo si sigue En proceso y por debajo del nivel 3.

    Devuelve None si no existe. Levanta EstadoNoPermiteEscalar si existe en otro estado y
    NivelNoPermiteEscalar si ya está en el nivel 3.
    """
    filas = escalar_ticket_en_bd(db, ticket_id)
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    if ticket is None:
        return None
    db.refresh(ticket)
    if filas == 0:
        if ticket.estado == "En proceso" and ticket.nivel == 3:
            raise NivelNoPermiteEscalar
        # También si lo asignaron después del UPDATE: al escalar no estaba En proceso.
        raise EstadoNoPermiteEscalar
    return ticket


def revisar_sla(db: Session) -> RevisionSlaResponse:
    """Revisa los vencimientos de SLA de todos los tickets con un único instante de referencia (MDA-6)."""
    marcados, escalados = revisar_sla_en_bd(db, datetime.now(timezone.utc))
    return RevisionSlaResponse(marcados=marcados, escalados=escalados)


def reportar_abiertos_por_nivel(db: Session) -> AbiertosPorNivelResponse:
    """Cuenta los tickets no Cerrados de los tres niveles, con 0 en los que no tienen ninguno, y el total (MDA-7)."""
    cantidades = contar_abiertos_por_nivel_en_bd(db)
    niveles = [
        AbiertosDeNivel(nivel=nivel, cantidad=cantidades.get(nivel, 0)) for nivel in map(int, NIVELES_VALIDOS)
    ]
    return AbiertosPorNivelResponse(niveles=niveles, total=sum(fila.cantidad for fila in niveles))


def calcular_porcentaje(cumplidos: int, no_cumplidos: int) -> float | None:
    """Porcentaje de cumplidos sobre los medidos, con un decimal; el empate va hacia arriba (MDA-7 R7 y S10).

    Devuelve None si no hay nada para medir (R8).
    """
    medidos = cumplidos + no_cumplidos
    if medidos == 0:
        return None
    # round() lleva 6,25 a 6,2: redondea los empates al dígito par.
    return float((Decimal(100 * cumplidos) / medidos).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def reportar_cumplimiento_sla(db: Session, ahora: datetime) -> CumplimientoSlaResponse:
    """Cuenta el cumplimiento de los dos SLA a la fecha `ahora`, con las fechas guardadas (MDA-7)."""
    primera_respuesta, resolucion = Counter(), Counter()
    for prioridad, clase_primera, clase_resolucion, cantidad in contar_cumplimiento_sla_en_bd(db, ahora):
        primera_respuesta[prioridad, clase_primera] += cantidad
        resolucion[prioridad, clase_resolucion] += cantidad

    def armar(conteo: Counter) -> CumplimientoDeSla:
        def cantidades(*prioridades: str) -> dict[str, int | float | None]:
            cumplidos, no_cumplidos, en_plazo = (
                sum(conteo[prioridad, clase] for prioridad in prioridades)
                for clase in ("cumplidos", "no_cumplidos", "en_plazo")
            )
            return {
                "cumplidos": cumplidos,
                "no_cumplidos": no_cumplidos,
                "en_plazo": en_plazo,
                "porcentaje_cumplimiento": calcular_porcentaje(cumplidos, no_cumplidos),
            }

        return CumplimientoDeSla(
            total=CantidadesSla(**cantidades(*PRIORIDADES_VALIDAS)),
            por_prioridad=[
                CantidadesDePrioridad(prioridad=prioridad, **cantidades(prioridad))
                for prioridad in PRIORIDADES_VALIDAS
            ],
        )

    return CumplimientoSlaResponse(primera_respuesta=armar(primera_respuesta), resolucion=armar(resolucion))


def listar_tickets(
    db: Session,
    estado: str | None = None,
    prioridad: str | None = None,
    cliente: str | None = None,
    nivel: str | None = None,
) -> list[Ticket]:
    """Devuelve los tickets ordenados por prioridad y antigüedad, filtrados por los valores informados (recortados)."""

    def recortar(valor: str | None) -> str | None:
        return valor.strip() if valor is not None else None

    estado, prioridad, cliente, nivel = recortar(estado), recortar(prioridad), recortar(cliente), recortar(nivel)
    if estado is not None and estado not in ESTADOS_VALIDOS:
        raise FiltroInvalido("El estado informado no es válido.")
    if prioridad is not None and prioridad not in PRIORIDADES_VALIDAS:
        raise FiltroInvalido("La prioridad informada no es válida.")
    if cliente == "":
        raise FiltroInvalido("El cliente informado no puede estar vacío.")
    if nivel is not None and nivel not in NIVELES_VALIDOS:
        raise FiltroInvalido("El nivel informado no es válido.")
    return listar_tickets_ordenados_en_bd(
        db,
        estado=estado,
        prioridad=prioridad,
        cliente=cliente,
        nivel=int(nivel) if nivel is not None else None,
    )


