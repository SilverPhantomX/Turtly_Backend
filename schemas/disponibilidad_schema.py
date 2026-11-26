from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class RecursoDisponibleRespuesta(BaseModel):

    id_recurso: int
    nombre: str
    tipo: str
    capacidad: int


class HorarioDisponibleRespuesta(BaseModel):

    fecha_inicio: datetime
    fecha_termino: datetime

    cantidad_recursos_disponibles: int

    recursos: list[RecursoDisponibleRespuesta]


class DisponibilidadRespuesta(BaseModel):

    id_establecimiento: int
    id_servicio: int

    nombre_servicio: str
    fecha: date

    duracion_minutos: int
    intervalo_minutos: int

    cantidad_personas: int

    precio: Decimal
    moneda: str

    zona_horaria: str

    modo_asignacion: Literal["manual", "automatica"]

    horarios: list[HorarioDisponibleRespuesta]