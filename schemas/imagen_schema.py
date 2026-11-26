from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl
)


class ImagenCrear(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    imagen_url: HttpUrl

    descripcion: str | None = Field(
        default=None,
        max_length=255
    )

    orden: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    es_portada: bool = False


class ImagenActualizar(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    imagen_url: HttpUrl | None = None

    descripcion: str | None = Field(
        default=None,
        max_length=255
    )

    orden: int | None = Field(
        default=None,
        ge=0,
        le=2147483647
    )


class ImagenPublicaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_imagen: int
    imagen_url: str
    descripcion: str | None
    orden: int
    es_portada: bool


class ImagenRespuesta(ImagenPublicaRespuesta):

    id_establecimiento: int
    activo: bool
    fecha_registro: datetime