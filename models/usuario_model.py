from datetime import datetime
from sqlalchemy import String, Text, Boolean, DateTime, Identity, func
from sqlalchemy.orm import Mapped, mapped_column
from database.conexion import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    nombre: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    correo: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    contrasena_hash: Mapped[str] = mapped_column(
        Text,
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