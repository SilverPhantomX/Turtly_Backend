from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime
)


class ReservaCrear(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    id_servicio: int = Field(gt=0)

    id_recurso: int | None = Field(
        default=None, gt=0
    )

    fecha_inicio: AwareDatetime

    cantidad_personas: int = Field(
        default=1, gt=0, le=2147483647
    )

    motivo: str | None = Field(
        default=None, max_length=1000, pattern=r"^[^\x00]*$"
    )

    observaciones: str | None = Field(
        default=None, max_length=2000, pattern=r"^[^\x00]*$"
    )


class ReservaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_reserva: int
    id_usuario: int
    id_establecimiento: int
    id_recurso: int
    id_servicio: int

    fecha_inicio: datetime
    fecha_termino: datetime

    cantidad_personas: int

    motivo: str | None
    observaciones: str | None

    estado: Literal[
        "Pendiente",
        "Confirmada",
        "Cancelada",
        "Finalizada",
        "Rechazada",
        "No asistió", "Expirada"
    ]

    precio: Decimal
    moneda: str

    codigo_acceso: str | None

    fecha_registro: datetime
    fecha_confirmacion: datetime | None
    fecha_cancelacion: datetime | None
    motivo_cancelacion: str | None

    fecha_expiracion: datetime | None = None
    fecha_expirada: datetime | None = None
    
class EstablecimientoReservaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_establecimiento: int
    nombre: str
    direccion: str | None
    ciudad: str | None
    logo_url: str | None
    zona_horaria: str


class RecursoReservaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_recurso: int
    nombre: str
    tipo: str
    capacidad: int


class ServicioReservaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_servicio: int
    nombre: str


class ReservaDetalleRespuesta(ReservaRespuesta):

    establecimiento: EstablecimientoReservaRespuesta
    recurso: RecursoReservaRespuesta
    servicio: ServicioReservaRespuesta


class ResumenReservasRespuesta(BaseModel):

    total: int
    pendientes: int
    confirmadas: int
    canceladas: int
    finalizadas: int
    rechazadas: int
    no_asistio: int
    proximas: int

    expiradas: int = 0
    
class ReservaCancelar(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    motivo_cancelacion: str | None = Field(
        default=None,
        max_length=1000
    )

class ClienteReservaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    nombre: str
    correo: str


class ReservaAdminRespuesta(ReservaDetalleRespuesta):
    usuario: ClienteReservaRespuesta


class ResumenReservasAdminRespuesta(ResumenReservasRespuesta):
    id_establecimiento: int
    

class ReservaEstadoActualizar(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    estado: Literal[
        "Confirmada",
        "Rechazada",
        "Finalizada",
        "No asistió"
    ]