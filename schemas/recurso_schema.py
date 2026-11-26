from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class RecursoCrear(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nombre: str = Field(min_length=1, max_length=150)
    tipo: str = Field(min_length=1, max_length=100)
    descripcion: str | None = None
    capacidad: int = Field(default=1, gt=0)


class RecursoCreacionMasiva(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    prefijo: str = Field(min_length=1, max_length=130)
    tipo: str = Field(min_length=1, max_length=100)
    cantidad: int = Field(ge=1, le=100)
    numero_inicial: int = Field(default=1, ge=1, le=100000)
    capacidad: int = Field(default=1, gt=0)
    descripcion: str | None = None


class RecursoActualizar(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    nombre: str | None = Field(
        default=None, min_length=1, max_length=150
    )

    tipo: str | None = Field(
        default=None, min_length=1, max_length=100
    )

    descripcion: str | None = None

    capacidad: int | None = Field(
        default=None, gt=0
    )


class RecursoRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_recurso: int
    id_establecimiento: int
    nombre: str
    tipo: str
    descripcion: str | None
    capacidad: int
    imagen_url: str | None
    activo: bool
    fecha_registro: datetime