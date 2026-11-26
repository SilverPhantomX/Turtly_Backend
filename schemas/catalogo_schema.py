from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class ServicioPublicoRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_servicio: int
    nombre: str
    descripcion: str | None
    duracion_minutos: int
    precio: Decimal
    moneda: str


class RecursoPublicoRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_recurso: int
    nombre: str
    tipo: str
    descripcion: str | None
    capacidad: int
    imagen_url: str | None


class ReglasPublicasRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    confirmacion_automatica: bool
    permite_cancelacion: bool
    horas_limite_cancelacion: int
    anticipacion_minima_minutos: int
    anticipacion_maxima_dias: int
    intervalo_reserva_minutos: int
    requiere_codigo_acceso: bool
    requiere_motivo: bool
    permite_acompanantes: bool
    max_reservas_activas: int | None
    instrucciones_reserva: str | None
    modo_asignacion: str