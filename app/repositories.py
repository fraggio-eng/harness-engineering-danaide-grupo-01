from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.models import Respuesta, Ticket
from app.schemas import PRIORIDADES_VALIDAS, TicketCreate


def crear_ticket_en_bd(db: Session, datos: TicketCreate) -> Ticket:
    """Persiste un nuevo ticket con valores iniciales de MDA-1 y sin vencimiento de SLA."""
    ticket = Ticket(
        cliente=datos.cliente,
        titulo=datos.titulo,
        categoria=datos.categoria,
        prioridad=datos.prioridad,
        descripcion=datos.descripcion,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def obtener_ticket_por_id_en_bd(db: Session, ticket_id: str) -> Ticket | None:
    """Busca un ticket por su identificador único."""
    return db.scalar(select(Ticket).where(Ticket.id == ticket_id))


def asignar_ticket_en_bd(db: Session, ticket: Ticket, asignacion: str) -> Ticket:
    """Guarda la persona asignada y pasa el ticket a En proceso."""
    ticket.asignacion = asignacion
    ticket.estado = "En proceso"
    db.commit()
    db.refresh(ticket)
    return ticket


def crear_respuesta_en_bd(db: Session, ticket: Ticket, texto: str) -> Respuesta:
    """Guarda una respuesta de texto asociada al ticket."""
    respuesta = Respuesta(ticket_id=ticket.id, texto=texto)
    db.add(respuesta)
    db.commit()
    db.refresh(respuesta)
    return respuesta


def listar_tickets_ordenados_en_bd(db: Session) -> list[Ticket]:
    """Lista los tickets por prioridad (Crítica→Baja) y luego del más antiguo al más reciente."""
    orden_prioridad = case(
        {prioridad: idx for idx, prioridad in enumerate(PRIORIDADES_VALIDAS)},
        value=Ticket.prioridad,
        else_=len(PRIORIDADES_VALIDAS),
    )
    stmt = select(Ticket).order_by(orden_prioridad, Ticket.fecha_creacion.asc(), Ticket.seq.asc())
    return list(db.scalars(stmt).all())


