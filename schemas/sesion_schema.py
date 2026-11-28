from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)


class TokenSesionRespuesta(BaseModel):

    access_token: str

    refresh_token: str

    token_type: str = "bearer"

    expires_in: int


class RefreshTokenSolicitud(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    refresh_token: str = Field(
        min_length=64,
        max_length=128
    )


class SesionRespuesta(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )
    es_actual: bool = False

    id_sesion: UUID

    dispositivo: str | None

    fecha_creacion: datetime

    fecha_expiracion: datetime

    fecha_revocacion: datetime | None
    
class LogoutAllRespuesta(BaseModel):

    mensaje: str

    sesiones_revocadas: int