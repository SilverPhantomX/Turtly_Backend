from uuid import uuid4

from sqlalchemy import (
    Column,
    String,
    DateTime,
    ForeignKey,
    Uuid,
    CheckConstraint,
    Index,
    text,
    func
)

from sqlalchemy.orm import relationship

from database.conexion import Base


class RefreshToken(Base):

    __tablename__ = "refresh_tokens"

    __table_args__ = (
        CheckConstraint(
            "fecha_expiracion > fecha_creacion",
            name="refresh_expiracion_valida"
        ),

        Index(
            "refresh_token_vigente_unico",
            "id_sesion",
            unique=True,
            postgresql_where=text(
                "fecha_utilizacion IS NULL"
            )
        ),
    )

    id_refresh_token = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    id_sesion = Column(
        Uuid(as_uuid=True),
        ForeignKey(
            "sesiones.id_sesion",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    token_hash = Column(
        String(64),
        nullable=False,
        unique=True
    )

    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    fecha_utilizacion = Column(
        DateTime(timezone=True),
        nullable=True
    )

    fecha_expiracion = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    sesion = relationship(
        "Sesion",
        back_populates="refresh_tokens"
    )