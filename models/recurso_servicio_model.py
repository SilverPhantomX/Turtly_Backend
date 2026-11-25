from sqlalchemy import Boolean, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.conexion import Base
from models.recurso_model import Recurso
from models.servicio_model import Servicio


class RecursoServicio(Base):
    __tablename__ = "recurso_servicio"

    __table_args__ = (
        ForeignKeyConstraint(
            ["id_establecimiento", "id_recurso"],
            ["recursos.id_establecimiento", "recursos.id_recurso"]
        ),
        ForeignKeyConstraint(
            ["id_establecimiento", "id_servicio"],
            ["servicios.id_establecimiento", "servicios.id_servicio"]
        ),
    )

    id_establecimiento: Mapped[int] = mapped_column()

    id_recurso: Mapped[int] = mapped_column(
        primary_key=True
    )

    id_servicio: Mapped[int] = mapped_column(
        primary_key=True
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true"
    )

    recurso: Mapped[Recurso] = relationship(
        viewonly=True
    )

    servicio: Mapped[Servicio] = relationship(
        viewonly=True
    )