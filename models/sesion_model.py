from uuid import uuid4

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Uuid,
    CheckConstraint,
    func
)

from sqlalchemy.orm import relationship

from database.conexion import Base


class Sesion(Base):

    __tablename__ = "sesiones"

    __table_args__ = (
        CheckConstraint(
            "fecha_expiracion > fecha_creacion",
            name="sesion_expiracion_valida"
        ),
    )

    id_sesion = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    id_usuario = Column(
        Integer,
        ForeignKey(
            "usuarios.id_usuario",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    dispositivo = Column(
        String(200),
        nullable=True
    )

    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    fecha_expiracion = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    fecha_revocacion = Column(
        DateTime(timezone=True),
        nullable=True
    )

    usuario = relationship("Usuario")

    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="sesion",
        cascade="all, delete-orphan",
        passive_deletes=True
    )