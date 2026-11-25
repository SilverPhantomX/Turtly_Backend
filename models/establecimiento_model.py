from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String, Text, Boolean, DateTime,
    Numeric, Identity, ForeignKey, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.categoria_model import Categoria


class Establecimiento(Base):
    __tablename__ = "establecimientos"

    id_establecimiento: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_categoria: Mapped[int] = mapped_column(
        ForeignKey("categorias.id_categoria"),
        nullable=False
    )

    nombre: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    descripcion: Mapped[str | None] = mapped_column(Text)

    direccion: Mapped[str | None] = mapped_column(String(255))
    ciudad: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))

    pais: Mapped[str | None] = mapped_column(
        String(100),
        server_default="Chile"
    )

    latitud: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitud: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))

    telefono: Mapped[str | None] = mapped_column(String(30))
    correo: Mapped[str | None] = mapped_column(String(255))

    zona_horaria: Mapped[str] = mapped_column(
        String(100),
        server_default="America/Santiago",
        nullable=False
    )

    logo_url: Mapped[str | None] = mapped_column(Text)

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true",
        nullable=False
    )

    publicado: Mapped[bool] = mapped_column(
        Boolean,
        server_default="false",
        nullable=False
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    categoria: Mapped[Categoria] = relationship()