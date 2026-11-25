from sqlalchemy import String, Text, Boolean, Identity
from sqlalchemy.orm import Mapped, mapped_column
from database.conexion import Base


class Categoria(Base):
    __tablename__ = "categorias"

    id_categoria: Mapped[int] = mapped_column(
        Identity(always=True),
        primary_key=True
    )

    nombre: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    descripcion: Mapped[str | None] = mapped_column(Text)

    activo: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true",
        nullable=False
    )