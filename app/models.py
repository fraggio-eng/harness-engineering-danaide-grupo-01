import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Ticket(Base):
    """Modelo de persistencia para tickets de soporte (MDA-1)."""

    __tablename__ = "tickets"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        nullable=False,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )
    cliente: Mapped[str] = mapped_column(Text, nullable=False)
    titulo: Mapped[str] = mapped_column(Text, nullable=False)
    categoria: Mapped[str] = mapped_column(Text, nullable=False)
    prioridad: Mapped[str] = mapped_column(String(20), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="Abierto")
    asignacion: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    sla_primera_respuesta_vence_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    sla_resolucion_vence_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    fecha_cierre: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    primera_respuesta_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    nivel: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sla_primera_respuesta_vencida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sla_resolucion_vencida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    respuestas: Mapped[list["Respuesta"]] = relationship(order_by="Respuesta.seq")


class Respuesta(Base):
    """Respuesta de texto asociada a un ticket (MDA-2)."""

    __tablename__ = "respuestas"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tickets.id"), nullable=False, index=True
    )
    texto: Mapped[str] = mapped_column(Text, nullable=False)
