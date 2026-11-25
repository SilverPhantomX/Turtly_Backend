from datetime import datetime
from sqlalchemy import (
    String, Boolean, DateTime, Identity,
    ForeignKey, CheckConstraint, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.usuario_model import Usuario
from models.establecimiento_model import Establecimiento


class Membresia(Base):
    __tablename__ = "membresias"

    __table_args__ = (
        CheckConstraint(
            "rol IN ('propietario', 'administrador', 'trabajador')",
            name="rol_valido"
        ),
        UniqueConstraint(
            "id_usuario",
            "id_establecimiento",
            name="membresia_unica"
        ),
    )

    id_membresia: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_usuario: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario"),
        nullable=False
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento"),
        nullable=False
    )

    rol: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true",
        nullable=False
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    usuario: Mapped[Usuario] = relationship()
    establecimiento: Mapped[Establecimiento] = relationship()