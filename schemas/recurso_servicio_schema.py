from pydantic import BaseModel, ConfigDict, Field

from schemas.recurso_schema import RecursoRespuesta
from schemas.servicio_schema import ServicioRespuesta


class RecursoServicioCrear(BaseModel):

    model_config = ConfigDict(extra="forbid")

    id_recurso: int = Field(gt=0)
    id_servicio: int = Field(gt=0)


class RecursoServicioMasivo(BaseModel):

    model_config = ConfigDict(extra="forbid")

    ids_recursos: list[int] = Field(
        min_length=1, max_length=100
    )

    ids_servicios: list[int] = Field(
        min_length=1, max_length=20
    )


class RecursoServicioRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_establecimiento: int
    id_recurso: int
    id_servicio: int
    activo: bool

    recurso: RecursoRespuesta
    servicio: ServicioRespuesta