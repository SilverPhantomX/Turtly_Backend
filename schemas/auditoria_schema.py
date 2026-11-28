from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EventoAuditoriaRespuesta(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id_evento: UUID

    id_usuario: int | None

    id_establecimiento: int | None

    accion: str

    entidad: str

    id_entidad: str | None

    detalles: dict

    request_id: UUID | None

    fecha_evento: datetime
    
class AuditoriaPaginadaRespuesta(BaseModel):

    total: int

    limite: int

    desplazamiento: int

    tiene_mas: bool

    eventos: list[EventoAuditoriaRespuesta]    