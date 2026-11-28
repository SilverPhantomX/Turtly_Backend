from uuid import uuid4

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Uuid,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from database.conexion import Base


class EventoAuditoria(Base):

    __tablename__ = "eventos_auditoria"

    __table_args__ = (
        Index(
            "ix_auditoria_establecimiento_fecha",
            "id_establecimiento",
            "fecha_evento"
        ),

        Index(
            "ix_auditoria_usuario_fecha",
            "id_usuario",
            "fecha_evento"
        ),

        Index(
            "ix_auditoria_entidad",
            "entidad",
            "id_entidad"
        ),
    )

    id_evento = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    id_usuario = Column(
        Integer,
        ForeignKey(
            "usuarios.id_usuario",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    id_establecimiento = Column(
        Integer,
        ForeignKey(
            "establecimientos.id_establecimiento",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    accion = Column(
        String(100),
        nullable=False,
        index=True
    )

    entidad = Column(
        String(50),
        nullable=False
    )

    id_entidad = Column(
        String(100),
        nullable=True
    )

    detalles = Column(
        JSONB,
        nullable=False,
        default=dict
    )

    request_id = Column(
        Uuid(as_uuid=True),
        nullable=True,
        index=True
    )

    fecha_evento = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    usuario = relationship("Usuario")

    establecimiento = relationship(
        "Establecimiento"
    )