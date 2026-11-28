from sqlalchemy import Column, DateTime, Index, text
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    String, Text, Integer, DateTime, Numeric, CHAR,
    Identity, ForeignKey, ForeignKeyConstraint,
    CheckConstraint, UniqueConstraint, func, text
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.conexion import Base
from models.usuario_model import Usuario
from models.establecimiento_model import Establecimiento
from models.recurso_model import Recurso
from models.servicio_model import Servicio


class Reserva(Base):
    __tablename__ = "reservas"

    __table_args__ = (
        CheckConstraint(
            "(fecha_ingreso IS NULL) = (id_usuario_ingreso IS NULL)",
            name="ck_reservas_ingreso_completo"
        ),
        Index("ix_reservas_pendientes_expiracion", "fecha_expiracion", postgresql_where=text("estado = 'Pendiente'")),
        ForeignKeyConstraint(
            ["id_establecimiento", "id_recurso"],
            ["recursos.id_establecimiento", "recursos.id_recurso"]
        ),
        ForeignKeyConstraint(
            ["id_establecimiento", "id_servicio"],
            ["servicios.id_establecimiento", "servicios.id_servicio"]
        ),
        ForeignKeyConstraint(
            ["id_recurso", "id_servicio"],
            ["recurso_servicio.id_recurso", "recurso_servicio.id_servicio"]
        ),
        CheckConstraint("fecha_termino > fecha_inicio"),
        CheckConstraint("cantidad_personas > 0"),
        CheckConstraint("precio >= 0"),
        CheckConstraint(
            "estado IN ('Pendiente', 'Confirmada', 'Cancelada', 'Finalizada', 'Rechazada', 'No asistió', 'Expirada')"
        ),
        UniqueConstraint("codigo_acceso"),
        ExcludeConstraint(
            ("id_recurso", "="),
            (
                text("tstzrange(fecha_inicio, fecha_termino, '[)')"),
                "&&"
            ),
            where=text("estado IN ('Pendiente', 'Confirmada')"),
            using="gist",
            name="evitar_reservas_superpuestas"
        ),
    )

    id_reserva: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_usuario: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario")
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento")
    )

    id_recurso: Mapped[int] = mapped_column()

    id_servicio: Mapped[int] = mapped_column()

    fecha_inicio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    fecha_termino: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    cantidad_personas: Mapped[int] = mapped_column(
        Integer,
        server_default="1"
    )

    motivo: Mapped[str | None] = mapped_column(Text)

    observaciones: Mapped[str | None] = mapped_column(Text)

    estado: Mapped[str] = mapped_column(
        String(30),
        server_default="Pendiente"
    )

    precio: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        server_default="0"
    )

    moneda: Mapped[str] = mapped_column(
        CHAR(3),
        server_default="CLP"
    )

    codigo_acceso: Mapped[str | None] = mapped_column(
        String(20)
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    fecha_confirmacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    fecha_cancelacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    motivo_cancelacion: Mapped[str | None] = mapped_column(Text)

    fecha_ingreso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    id_usuario_ingreso: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id_usuario", name="fk_reservas_usuario_ingreso")
    )

    usuario: Mapped[Usuario] = relationship(foreign_keys=[id_usuario])

    establecimiento: Mapped[Establecimiento] = relationship()

    recurso: Mapped[Recurso] = relationship(viewonly=True)

    servicio: Mapped[Servicio] = relationship(viewonly=True)
    fecha_expiracion = Column(DateTime(timezone=True), nullable=True)
    fecha_expirada = Column(DateTime(timezone=True), nullable=True)
