from datetime import datetime
from sqlalchemy import (
    String, Text, Boolean, Integer, DateTime,
    Identity, ForeignKey, CheckConstraint,
    Index, func, text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.conexion import Base
from models.establecimiento_model import Establecimiento


class ImagenEstablecimiento(Base):
    __tablename__ = "imagenes_establecimientos"

    __table_args__ = (
        CheckConstraint("orden >= 0"),
        Index(
            "portada_unica_establecimiento",
            "id_establecimiento",
            unique=True,
            postgresql_where=text(
                "es_portada = true AND activo = true"
            )
        ),
    )

    id_imagen: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento")
    )

    imagen_url: Mapped[str] = mapped_column(Text)

    descripcion: Mapped[str | None] = mapped_column(
        String(255)
    )

    orden: Mapped[int] = mapped_column(
        Integer,
        server_default="0"
    )

    es_portada: Mapped[bool] = mapped_column(
        Boolean,
        server_default="false"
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