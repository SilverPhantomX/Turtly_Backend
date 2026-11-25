from typing import Literal
from pydantic import BaseModel, ConfigDict


class EstablecimientoMembresiaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_establecimiento: int
    nombre: str
    ciudad: str | None
    logo_url: str | None
    activo: bool
    publicado: bool


class MembresiaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_membresia: int

    rol: Literal[
        "propietario",
        "administrador",
        "trabajador"
    ]

    activo: bool
    establecimiento: EstablecimientoMembresiaRespuesta