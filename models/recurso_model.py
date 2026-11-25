from datetime import datetime
from sqlalchemy import (
    String, Text, Boolean, Integer, DateTime,
    Identity, ForeignKey, CheckConstraint,
    UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.establecimiento_model import Establecimiento


class Recurso(Base):
    __tablename__ = "recursos"

    __table_args__ = (
        CheckConstraint("capacidad > 0"),
        UniqueConstraint("id_establecimiento", "nombre"),
        UniqueConstraint(
            "id_establecimiento",
            "id_recurso",
            name="recurso_establecimiento_unico"
        ),
    )

    id_recurso: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento")
    )

    nombre: Mapped[str] = mapped_column(String(150))

    tipo: Mapped[str] = mapped_column(String(100))

    descripcion: Mapped[str | None] = mapped_column(Text)

    capacidad: Mapped[int] = mapped_column(
        Integer,
        server_default="1"
    )

    imagen_url: Mapped[str | None] = mapped_column(Text)

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    establecimiento: Mapped[Establecimiento] = relationship()