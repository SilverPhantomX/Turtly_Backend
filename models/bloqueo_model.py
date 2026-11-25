from datetime import datetime
from sqlalchemy import (
    Text, Boolean, DateTime, Identity,
    ForeignKey, ForeignKeyConstraint,
    CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.usuario_model import Usuario
from models.recurso_model import Recurso
from models.establecimiento_model import Establecimiento


class BloqueoHorario(Base):
    __tablename__ = "bloqueos_horarios"

    __table_args__ = (
        ForeignKeyConstraint(
            ["id_establecimiento", "id_recurso"],
            ["recursos.id_establecimiento", "recursos.id_recurso"]
        ),
        CheckConstraint("fecha_termino > fecha_inicio"),
    )

    id_bloqueo: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento")
    )

    id_recurso: Mapped[int | None] = mapped_column()

    id_usuario: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario")
    )

    fecha_inicio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    fecha_termino: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    motivo: Mapped[str | None] = mapped_column(Text)

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    establecimiento: Mapped[Establecimiento] = relationship()

    recurso: Mapped[Recurso | None] = relationship(
        viewonly=True
    )

    usuario: Mapped[Usuario] = relationship()