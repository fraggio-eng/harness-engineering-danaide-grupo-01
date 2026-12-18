"""Reglas de SLA por prioridad (MDA-4, specs/004-sla/spec.md)."""
from datetime import datetime, timedelta

PRIMERA_RESPUESTA = timedelta(minutes=10)
"""La primera respuesta vence 10 minutos después de la creación (R1)."""

HORAS_RESOLUCION = {"Crítica": 24, "Alta": 48, "Media": 72, "Baja": 168}
"""Horas hasta el vencimiento de resolución, según la prioridad (R2)."""


def calcular_vencimientos(ahora: datetime, prioridad: str) -> dict[str, datetime]:
    """Vencimientos de SLA de un ticket de esa prioridad creado en `ahora`."""
    return {
        "sla_primera_respuesta_vence_en": ahora + PRIMERA_RESPUESTA,
        "sla_resolucion_vence_en": ahora + timedelta(hours=HORAS_RESOLUCION[prioridad]),
    }
