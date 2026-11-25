from datetime import time
from sqlalchemy import (
    Boolean, SmallInteger, Time, Identity,
    ForeignKey, CheckConstraint, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.recurso_model import Recurso


class HorarioRecurso(Base):
    __tablename__ = "horarios_recursos"

    __table_args__ = (
        CheckConstraint("dia_semana BETWEEN 1 AND 7"),
        CheckConstraint("hora_cierre > hora_apertura"),
        UniqueConstraint(
            "id_recurso",
            "dia_semana",
            "hora_apertura",
            "hora_cierre"
        ),
    )

    id_horario: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    id_recurso: Mapped[int] = mapped_column(
        ForeignKey("recursos.id_recurso")
    )

    dia_semana: Mapped[int] = mapped_column(SmallInteger)

    hora_apertura: Mapped[time] = mapped_column(Time)

    hora_cierre: Mapped[time] = mapped_column(Time)

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    recurso: Mapped[Recurso] = relationship()