from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict, StringConstraints


class VerificarCodigoSolicitud(BaseModel):
    model_config = ConfigDict(extra='forbid', hide_input_in_errors=True)
    codigo_acceso: Annotated[str, StringConstraints(strict=True, strip_whitespace=True, pattern=r'^[A-Fa-f0-9]{10}$')]


class IngresoRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_reserva: int
    id_establecimiento: int
    id_recurso: int
    id_servicio: int
    id_usuario: int
    fecha_inicio: datetime
    fecha_termino: datetime
    fecha_ingreso: datetime
    id_usuario_ingreso: int
    estado: str
