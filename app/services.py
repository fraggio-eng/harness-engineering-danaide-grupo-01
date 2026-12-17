from sqlalchemy.orm import Session

from app.models import Ticket
from app.repositories import (
    crear_ticket_en_bd,
    listar_tickets_ordenados_en_bd,
    obtener_ticket_por_id_en_bd,
)
from app.schemas import TicketCreate


def registrar_ticket(db: Session, datos: TicketCreate) -> Ticket:
    """Crea y registra un nuevo ticket en estado inicial Abierto y sin SLA."""
    return crear_ticket_en_bd(db, datos)


def consultar_ticket(db: Session, ticket_id: str) -> Ticket | None:
    """Devuelve un ticket por su identificador único o None si no existe."""
    return obtener_ticket_por_id_en_bd(db, ticket_id)


def listar_tickets(db: Session) -> list[Ticket]:
    """Devuelve todos los tickets ordenados por prioridad y antigüedad."""
    return listar_tickets_ordenados_en_bd(db)


