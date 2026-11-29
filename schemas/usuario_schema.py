from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UsuarioRegistro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=2, max_length=100, pattern=r"^[^\x00]*$")

    correo: EmailStr = Field(max_length=255)

    contrasena: str = Field(min_length=8, max_length=128)


class UsuarioLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: EmailStr = Field(max_length=255)

    contrasena: str = Field(min_length=1, max_length=128)


class UsuarioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    nombre: str
    correo: EmailStr
    activo: bool
    fecha_registro: datetime


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"