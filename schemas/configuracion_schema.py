from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ConfiguracionRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_establecimiento: int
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
    modo_asignacion: Literal["manual", "automatica"]

    tiempo_confirmacion_minutos: int


class ConfiguracionActualizar(BaseModel):

    model_config = ConfigDict(extra="forbid")

    confirmacion_automatica: bool | None = None
    permite_cancelacion: bool | None = None

    horas_limite_cancelacion: int | None = Field(
        default=None, ge=0
    )

    anticipacion_minima_minutos: int | None = Field(
        default=None, ge=0
    )

    anticipacion_maxima_dias: int | None = Field(
        default=None, gt=0
    )

    intervalo_reserva_minutos: int | None = Field(
        default=None, gt=0
    )

    requiere_codigo_acceso: bool | None = None
    requiere_motivo: bool | None = None
    permite_acompanantes: bool | None = None

    max_reservas_activas: int | None = Field(
        default=None, gt=0
    )

    instrucciones_reserva: str | None = Field(
        default=None, max_length=5000
    )

    modo_asignacion: Literal[
        "manual", "automatica"
    ] | None = None
    tiempo_confirmacion_minutos: int | None = Field(default=None, ge=1, le=10080)
