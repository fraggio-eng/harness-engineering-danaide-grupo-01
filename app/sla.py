"""Reglas de SLA por prioridad (MDA-4, specs/004-sla/spec.md)."""
from datetime import datetime, timedelta

PRIMERA_RESPUESTA = timedelta(minutes=10)
"""La primera respuesta vence 10 minutos después de la creación (R1)."""


def calcular_vencimientos(ahora: datetime, prioridad: str) -> dict[str, datetime]:
    """Vencimientos de SLA de un ticket de esa prioridad creado en `ahora`."""
    return {"sla_primera_respuesta_vence_en": ahora + PRIMERA_RESPUESTA}
