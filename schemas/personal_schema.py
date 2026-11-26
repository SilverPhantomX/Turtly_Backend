from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field
)


class PersonalAgregar(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    correo: EmailStr = Field(max_length=255)

    rol: Literal[
        "administrador",
        "trabajador"
    ]


class PersonalRolActualizar(BaseModel):

    model_config = ConfigDict(extra="forbid")

    rol: Literal[
        "administrador",
        "trabajador"
    ]


class UsuarioPersonalRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    nombre: str
    correo: EmailStr
    activo: bool


class PersonalRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_membresia: int
    id_establecimiento: int
    id_usuario: int

    rol: Literal[
        "propietario",
        "administrador",
        "trabajador"
    ]

    activo: bool
    fecha_registro: datetime

    usuario: UsuarioPersonalRespuesta