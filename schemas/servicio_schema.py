from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ServicioCrear(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nombre: str = Field(min_length=1, max_length=150)

    descripcion: str | None = None

    duracion_minutos: int = Field(
        default=60, gt=0, le=1440
    )

    precio: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    moneda: str = Field(
        default="CLP",
        pattern=r"^[A-Z]{3}$"
    )


class ServicioActualizar(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nombre: str | None = Field(
        default=None, min_length=1, max_length=150
    )

    descripcion: str | None = None

    duracion_minutos: int | None = Field(
        default=None, gt=0, le=1440
    )

    precio: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    moneda: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{3}$"
    )


class ServicioRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_servicio: int
    id_establecimiento: int
    nombre: str
    descripcion: str | None
    duracion_minutos: int
    precio: Decimal
    moneda: str
    activo: bool
    fecha_registro: datetime