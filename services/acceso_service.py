"""Reglas de acceso; sin escritura ni endpoint en esta etapa."""
from datetime import datetime, timedelta, timezone

ANTICIPACION_INGRESO_MINUTOS = 15


def dentro_ventana_ingreso(ahora: datetime, inicio: datetime, termino: datetime) -> bool:
    if any(d.tzinfo is None or d.utcoffset() is None for d in (ahora, inicio, termino)):
        raise ValueError('Las fechas deben incluir zona horaria')
    ahora, inicio, termino = (d.astimezone(timezone.utc) for d in (ahora, inicio, termino))
    if termino <= inicio:
        raise ValueError('Intervalo de reserva invalido')
    return inicio - timedelta(minutes=ANTICIPACION_INGRESO_MINUTOS) <= ahora < termino
