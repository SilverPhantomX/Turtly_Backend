from sqlalchemy import Column, Integer, CheckConstraint
from sqlalchemy import (
    String, Boolean, Integer, Text,
    ForeignKey, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.establecimiento_model import Establecimiento


class ConfiguracionEstablecimiento(Base):
    __tablename__ = "configuracion_establecimiento"

    __table_args__ = (
        CheckConstraint("tiempo_confirmacion_minutos BETWEEN 1 AND 10080", name="tiempo_confirmacion_valido"),
        CheckConstraint("horas_limite_cancelacion >= 0"),
        CheckConstraint("anticipacion_minima_minutos >= 0"),
        CheckConstraint("anticipacion_maxima_dias > 0"),
        CheckConstraint("intervalo_reserva_minutos > 0"),
        CheckConstraint("max_reservas_activas > 0"),
        CheckConstraint(
            "modo_asignacion IN ('manual', 'automatica')"
        ),
    )

    id_establecimiento: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id_establecimiento"),
        primary_key=True
    )

    confirmacion_automatica: Mapped[bool] = mapped_column(
        Boolean,
        server_default="false"
    )

    permite_cancelacion: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    horas_limite_cancelacion: Mapped[int] = mapped_column(
        Integer,
        server_default="2"
    )

    anticipacion_minima_minutos: Mapped[int] = mapped_column(
        Integer,
        server_default="30"
    )

    anticipacion_maxima_dias: Mapped[int] = mapped_column(
        Integer,
        server_default="30"
    )

    intervalo_reserva_minutos: Mapped[int] = mapped_column(
        Integer,
        server_default="30"
    )

    requiere_codigo_acceso: Mapped[bool] = mapped_column(
        Boolean,
        server_default="false"
    )

    requiere_motivo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="false"
    )

    permite_acompanantes: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    max_reservas_activas: Mapped[int | None] = mapped_column(
        Integer
    )

    instrucciones_reserva: Mapped[str | None] = mapped_column(
        Text
    )

    modo_asignacion: Mapped[str] = mapped_column(
        String(20),
        server_default="manual"
    )

    establecimiento: Mapped[Establecimiento] = relationship()
    tiempo_confirmacion_minutos = Column(Integer, nullable=False, default=60, server_default="60")
