from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    String, Text, Boolean, Integer, DateTime,
    Numeric, CHAR, Identity, ForeignKey,
    CheckConstraint, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.establecimiento_model import Establecimiento


class Servicio(Base):
    __tablename__ = "servicios"

    __table_args__ = (
        CheckConstraint("duracion_minutos > 0"),
        CheckConstraint("precio >= 0"),
        UniqueConstraint("id_establecimiento", "nombre"),
        UniqueConstraint("id_establecimiento", "id_servicio"),
    )

    id_servicio: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento")
    )

    nombre: Mapped[str] = mapped_column(String(150))

    descripcion: Mapped[str | None] = mapped_column(Text)

    duracion_minutos: Mapped[int] = mapped_column(
        Integer,
        server_default="60"
    )

    precio: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        server_default="0"
    )

    moneda: Mapped[str] = mapped_column(
        CHAR(3),
        server_default="CLP"
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    establecimiento: Mapped[Establecimiento] = relationship()