"""Fechas y horas. Colombia está en UTC-5 todo el año (sin horario de verano), así que usamos un
desfase fijo: no depende de la base de zonas horarias del sistema (que en Windows no viene instalada)."""
from datetime import date, datetime, time, timedelta, timezone

COLOMBIA = timezone(timedelta(hours=-5), "America/Bogota")


def hoy_colombia() -> date:
    return datetime.now(COLOMBIA).date()


def momento_utc_para(fecha: date) -> datetime:
    """Marca de tiempo (UTC, sin zona) que se guarda en el libro de movimientos para un documento.

    - Documento de hoy: el instante actual.
    - Documento de otro día: mediodía de Colombia de esa fecha, para que el historial por periodo
      lo ubique en el día de negocio y no en el día en que se digitó.
    """
    if fecha == hoy_colombia():
        return datetime.now(timezone.utc).replace(tzinfo=None)
    local = datetime.combine(fecha, time(12, 0), tzinfo=COLOMBIA)
    return local.astimezone(timezone.utc).replace(tzinfo=None)
