from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

PRIORIDADES_VALIDAS = ("Crítica", "Alta", "Media", "Baja")
PrioridadTicket = Literal["Crítica", "Alta", "Media", "Baja"]
ESTADOS_VALIDOS = ("Abierto", "En proceso", "Derivado", "Bloqueado", "Cerrado")
NIVELES_VALIDOS = ("1", "2", "3")
"""Valores del filtro por nivel, como texto: así llegan en el listado (MDA-5 R11)."""


class TicketCreate(BaseModel):
    """Esquema de entrada para crear un ticket (R1, R2)."""

    model_config = ConfigDict(extra="ignore")

    cliente: StrictStr
    titulo: StrictStr
    categoria: StrictStr
    prioridad: PrioridadTicket
    descripcion: StrictStr

    @field_validator("cliente", "titulo", "categoria", "descripcion")
    @classmethod
    def validar_y_recortar_espacios(cls, valor: str) -> str:
        recortado = valor.strip()
        if not recortado:
            raise ValueError("El campo no puede estar vacío ni contener solo espacios.")
        return recortado


class TicketAsignacion(BaseModel):
    """Esquema de entrada para asignar un ticket (R1)."""

    model_config = ConfigDict(extra="ignore")

    asignacion: StrictStr

    @field_validator("asignacion")
    @classmethod
    def validar_persona_no_vacia(cls, valor: str) -> str:
        recortado = valor.strip()
        if not recortado:
            raise ValueError("La persona asignada no puede estar vacía ni contener solo espacios.")
        return recortado


class RespuestaCreate(BaseModel):
    """Esquema de entrada para responder un ticket (R5, R7)."""

    model_config = ConfigDict(extra="ignore")

    texto: StrictStr

    @field_validator("texto")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str) -> str:
        recortado = valor.strip()
        if not recortado:
            raise ValueError("El texto de la respuesta no puede estar vacío ni contener solo espacios.")
        return recortado


class RespuestaResponse(BaseModel):
    """Esquema de salida de una respuesta: solo su texto (R7)."""

    model_config = ConfigDict(from_attributes=True)

    texto: str


class TicketDetalleResponse(BaseModel):
    """Esquema de salida al crear o consultar un ticket por ID (R3, R4, R7; MDA-2 R9; MDA-3 R6; MDA-4 R3; MDA-5 R8; MDA-6 R11)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    cliente: str
    titulo: str
    categoria: str
    prioridad: PrioridadTicket
    descripcion: str
    estado: str
    asignacion: str | None
    nivel: int
    fecha_creacion: datetime
    fecha_cierre: datetime | None
    sla_primera_respuesta_vence_en: datetime | None
    sla_resolucion_vence_en: datetime | None
    primera_respuesta_en: datetime | None
    sla_primera_respuesta_vencida: bool
    sla_resolucion_vencida: bool
    respuestas: list[RespuestaResponse]


class RevisionSlaResponse(BaseModel):
    """Esquema de salida de la revisión de SLA (MDA-6 R12)."""

    marcados: int
    escalados: int


class TicketResumenResponse(BaseModel):
    """Esquema de salida para cada ítem del listado de tickets (R9 + id; MDA-5 R9)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    titulo: str
    descripcion: str
    fecha_creacion: datetime
    prioridad: PrioridadTicket
    asignacion: str | None
    estado: str
    nivel: int

