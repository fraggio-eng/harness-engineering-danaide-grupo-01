from sqlalchemy.orm import Session

from app.models import Ticket
from app.repositories import (
    asignar_ticket_en_bd,
    crear_ticket_en_bd,
    listar_tickets_ordenados_en_bd,
    obtener_ticket_por_id_en_bd,
)
from app.schemas import TicketAsignacion, TicketCreate


class EstadoNoPermiteAsignar(Exception):
    """El ticket existe, pero su estado no permite asignarlo."""


class EstadoNoPermiteResponder(Exception):
    """El ticket existe, pero su estado no permite responderlo."""


def registrar_ticket(db: Session, datos: TicketCreate) -> Ticket:
    """Crea y registra un nuevo ticket en estado inicial Abierto y sin SLA."""
    return crear_ticket_en_bd(db, datos)


def consultar_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Devuelve un ticket por su identificador único o None si no existe."""
    return obtener_ticket_por_id_en_bd(db, ticket_id)


def asignar_ticket(db: Session, ticket_id: str, datos: TicketAsignacion) -> Ticket | None:
    """Asigna una persona al ticket y lo pasa a En proceso. Devuelve None si no existe."""
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    if ticket is None:
        return None
    if ticket.estado != "Abierto":
        raise EstadoNoPermiteAsignar
    return asignar_ticket_en_bd(db, ticket, datos.asignacion)


def responder_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Busca el ticket a responder. Devuelve None si no existe; guardar la respuesta llega en T9 (R7)."""
    ticket = obtener_ticket_por_id_en_bd(db, ticket_id)
    if ticket is None:
        return None
    if ticket.estado != "En proceso":
        raise EstadoNoPermiteResponder
    return ticket


def listar_tickets(db: Session) -> list[Ticket]:
    """Devuelve todos los tickets ordenados por prioridad y antigüedad."""
    return listar_tickets_ordenados_en_bd(db)


