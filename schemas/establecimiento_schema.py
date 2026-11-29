from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, EmailStr
from schemas.categoria_schema import CategoriaRespuesta


class EstablecimientoCrear(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    id_categoria: int = Field(gt=0)

    nombre: str = Field(min_length=2, max_length=150)

    descripcion: str | None = None

    direccion: str | None = Field(default=None, max_length=255)
    ciudad: str | None = Field(default=None, max_length=100)
    region: str | None = Field(default=None, max_length=100)
    pais: str = Field(default="Chile", max_length=100)

    latitud: Decimal | None = Field(
        default=None, ge=-90, le=90
    )

    longitud: Decimal | None = Field(
        default=None, ge=-180, le=180
    )

    telefono: str | None = Field(default=None, max_length=30)
    correo: EmailStr | None = Field(default=None, max_length=255)


class EstablecimientoRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_establecimiento: int
    id_categoria: int
    nombre: str
    descripcion: str | None
    direccion: str | None
    ciudad: str | None
    region: str | None
    pais: str | None
    latitud: Decimal | None
    longitud: Decimal | None
    telefono: str | None
    correo: str | None
    zona_horaria: str
    logo_url: str | None
    activo: bool
    publicado: bool
    fecha_registro: datetime

    categoria: CategoriaRespuesta
    
class EstablecimientoActualizar(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    id_categoria: int | None = Field(default=None, gt=0)

    nombre: str | None = Field(
        default=None, min_length=2, max_length=150
    )

    descripcion: str | None = None

    direccion: str | None = Field(default=None, max_length=255)
    ciudad: str | None = Field(default=None, max_length=100)
    region: str | None = Field(default=None, max_length=100)

    pais: str | None = Field(default=None, max_length=100)

    latitud: Decimal | None = Field(
        default=None, ge=-90, le=90
    )

    longitud: Decimal | None = Field(
        default=None, ge=-180, le=180
    )

    telefono: str | None = Field(default=None, max_length=30)
    correo: EmailStr | None = Field(default=None, max_length=255)
    
class RequisitosPublicacionRespuesta(BaseModel):

    id_establecimiento: int
    puede_publicar: bool
    publicado: bool

    categoria_activa: bool
    tiene_configuracion: bool
    tiene_recursos: bool
    tiene_servicios: bool
    tiene_asociaciones: bool
    tiene_horarios: bool
    tiene_combinacion_reservable: bool

    requisitos_pendientes: list[str]