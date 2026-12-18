"""Fechas en UTC (MDA-4)."""
from datetime import datetime, timezone


def como_utc(fecha: datetime) -> datetime:
    """Devuelve la fecha en UTC. SQLite no guarda la zona horaria: una fecha sin zona se lee como UTC."""
    if fecha.tzinfo is None:
        return fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc)
