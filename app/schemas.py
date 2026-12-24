from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, StrictStr, field_validator

from app.fechas import como_utc

PRIORIDADES_VALIDAS = ("Crítica", "Alta", "Media", "Baja")
PrioridadTicket = Literal["Crítica", "Alta", "Media", "Baja"]
ESTADOS_VALIDOS = ("Abierto", "En proceso", "Derivado", "Bloqueado", "Cerrado")
NIVELES_VALIDOS = ("1", "2", "3")
"""Valores del filtro por nivel, como texto: así llegan en el listado (MDA-5 R11)."""
FechaUtc = Annotated[datetime, AfterValidator(como_utc)]
"""Fecha de salida: siempre en UTC, con Z al final y sin recortar fracciones de segundo (MDA-7 R12)."""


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
    fecha_creacion: FechaUtc
    fecha_cierre: FechaUtc | None
    sla_primera_respuesta_vence_en: FechaUtc | None
    sla_resolucion_vence_en: FechaUtc | None
    primera_respuesta_en: FechaUtc | None
    sla_primera_respuesta_vencida: bool
    sla_resolucion_vencida: bool
    respuestas: list[RespuestaResponse]


class RevisionSlaResponse(BaseModel):
    """Esquema de salida de la revisión de SLA (MDA-6 R12)."""

    marcados: int
    escalados: int


class AbiertosDeNivel(BaseModel):
    """Cantidad de tickets no Cerrados de un nivel (MDA-7 R1)."""

    nivel: int
    cantidad: int


class AbiertosPorNivelResponse(BaseModel):
    """Esquema de salida del reporte de abiertos por nivel (MDA-7 R1, R2)."""

    niveles: list[AbiertosDeNivel]
    total: int


class CantidadesSla(BaseModel):
    """Cuántos tickets hay de cada clase en un SLA y qué porcentaje cumplió (MDA-7 R3 a R8)."""

    cumplidos: int
    no_cumplidos: int
    en_plazo: int
    porcentaje_cumplimiento: float | None


class CantidadesDePrioridad(CantidadesSla):
    """Las cantidades de un SLA para una prioridad (MDA-7 R10)."""

    prioridad: PrioridadTicket


class CumplimientoDeSla(BaseModel):
    """Cumplimiento de un SLA, en total y por prioridad (MDA-7 R10)."""

    total: CantidadesSla
    por_prioridad: list[CantidadesDePrioridad]


class CumplimientoSlaResponse(BaseModel):
    """Esquema de salida del reporte de cumplimiento, con cada SLA por separado (MDA-7)."""

    primera_respuesta: CumplimientoDeSla
    resolucion: CumplimientoDeSla


class TicketResumenResponse(BaseModel):
    """Esquema de salida para cada ítem del listado de tickets (R9 + id; MDA-5 R9)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    titulo: str
    descripcion: str
    fecha_creacion: FechaUtc
    prioridad: PrioridadTicket
    asignacion: str | None
    estado: str
    nivel: int

