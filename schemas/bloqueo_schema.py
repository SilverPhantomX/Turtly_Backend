from datetime import datetime
from pydantic import (
    BaseModel, ConfigDict, Field,
    AwareDatetime, model_validator
)


class BloqueoCrear(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    id_recurso: int | None = Field(
        default=None, gt=0
    )

    fecha_inicio: AwareDatetime
    fecha_termino: AwareDatetime

    motivo: str | None = Field(
        default=None, max_length=1000
    )

    @model_validator(mode="after")
    def validar_fechas(self):

        if self.fecha_termino <= self.fecha_inicio:
            raise ValueError(
                "La fecha de término debe ser posterior al inicio"
            )

        return self


class BloqueoRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_bloqueo: int
    id_establecimiento: int
    id_recurso: int | None
    id_usuario: int

    fecha_inicio: datetime
    fecha_termino: datetime

    motivo: str | None
    activo: bool
    fecha_registro: datetime