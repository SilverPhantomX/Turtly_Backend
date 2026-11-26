from datetime import time
from pydantic import (
    BaseModel, ConfigDict, Field, model_validator
)


class HorarioCrear(BaseModel):

    model_config = ConfigDict(extra="forbid")

    dia_semana: int = Field(ge=1, le=7)

    hora_apertura: time
    hora_cierre: time

    @model_validator(mode="after")
    def validar_horas(self):

        if self.hora_cierre <= self.hora_apertura:
            raise ValueError(
                "La hora de cierre debe ser posterior a la apertura"
            )

        return self


class HorarioMasivo(BaseModel):

    model_config = ConfigDict(extra="forbid")

    ids_recursos: list[int] = Field(
        min_length=1, max_length=100
    )

    dias_semana: list[int] = Field(
        min_length=1, max_length=7
    )

    hora_apertura: time
    hora_cierre: time

    @model_validator(mode="after")
    def validar_horario(self):

        if any(dia < 1 or dia > 7 for dia in self.dias_semana):
            raise ValueError("Los días deben estar entre 1 y 7")

        if any(id_recurso <= 0 for id_recurso in self.ids_recursos):
            raise ValueError("Identificador de recurso inválido")

        if self.hora_cierre <= self.hora_apertura:
            raise ValueError(
                "La hora de cierre debe ser posterior a la apertura"
            )

        return self


class HorarioActualizar(BaseModel):

    model_config = ConfigDict(extra="forbid")

    dia_semana: int | None = Field(
        default=None, ge=1, le=7
    )

    hora_apertura: time | None = None
    hora_cierre: time | None = None


class HorarioRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_horario: int
    id_recurso: int
    dia_semana: int
    hora_apertura: time
    hora_cierre: time
    activo: bool