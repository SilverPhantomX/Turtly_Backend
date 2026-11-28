"""agrega expiracion de reservas pendientes

Revision ID: 92e7b6a965bc
Revises: 7bfbbf98fa71
Create Date: 2026-11-28 14:51:03.151486

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '92e7b6a965bc'
down_revision: Union[str, Sequence[str], None] = '7bfbbf98fa71'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ESTADOS_ANTERIORES = (
    "estado IN ('Pendiente', 'Confirmada', 'Cancelada', "
    "'Finalizada', 'Rechazada', 'No asistió')"
)

ESTADOS_NUEVOS = (
    "estado IN ('Pendiente', 'Confirmada', 'Cancelada', "
    "'Finalizada', 'Rechazada', 'No asistió', 'Expirada')"
)


def _nombre_restriccion_estado(*, incluye_expirada: bool) -> str:
    """Localiza el CHECK de estado, sin tocar la restricción de exclusión."""
    restricciones = sa.inspect(op.get_bind()).get_check_constraints("reservas")
    estados = (
        "Pendiente", "Confirmada", "Cancelada",
        "Finalizada", "Rechazada", "No asistió"
    )
    candidatos = []
    for restriccion in restricciones:
        sql = restriccion.get("sqltext") or ""
        if (
            "estado" in sql.lower()
            and all(f"'{estado}'" in sql for estado in estados)
            and ("'Expirada'" in sql) == incluye_expirada
        ):
            candidatos.append(restriccion["name"])

    if len(candidatos) != 1 or not candidatos[0]:
        raise RuntimeError(
            "No se pudo identificar de forma única el CHECK de estados de reservas"
        )
    return candidatos[0]


def upgrade() -> None:
    """Upgrade schema."""
    nombre = _nombre_restriccion_estado(incluye_expirada=False)

    op.add_column(
        "configuracion_establecimiento",
        sa.Column("tiempo_confirmacion_minutos", sa.Integer(),
                  server_default="60", nullable=False)
    )
    op.create_check_constraint(
        "tiempo_confirmacion_valido",
        "configuracion_establecimiento",
        "tiempo_confirmacion_minutos BETWEEN 1 AND 10080"
    )

    op.add_column(
        "reservas", sa.Column("fecha_expiracion", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "reservas", sa.Column("fecha_expirada", sa.DateTime(timezone=True), nullable=True)
    )

    op.drop_constraint(op.f(nombre), "reservas", type_="check")
    op.create_check_constraint(op.f(nombre), "reservas", ESTADOS_NUEVOS)

    # Asignar el plazo original a las pendientes existentes, sin cambiar su estado.
    op.execute(sa.text("""
        UPDATE reservas AS r
        SET fecha_expiracion = LEAST(
            r.fecha_inicio,
            r.fecha_registro + make_interval(mins => COALESCE(
                (SELECT c.tiempo_confirmacion_minutos
                 FROM configuracion_establecimiento AS c
                 WHERE c.id_establecimiento = r.id_establecimiento),
                60
            ))
        )
        WHERE r.estado = 'Pendiente'
          AND r.fecha_expiracion IS NULL
    """))

    op.create_index(
        "ix_reservas_pendientes_expiracion", "reservas", ["fecha_expiracion"],
        unique=False, postgresql_where=sa.text("estado = 'Pendiente'")
    )


def downgrade() -> None:
    """Downgrade schema sin reinterpretar reservas expiradas."""
    existe = op.get_bind().execute(sa.text("""
        SELECT EXISTS (SELECT 1 FROM reservas WHERE estado = 'Expirada')
    """)).scalar_one()
    if existe:
        raise RuntimeError(
            "No se puede revertir la migración mientras existan reservas Expirada. "
            "Se requiere una política explícita de migración de esos datos."
        )

    nombre = _nombre_restriccion_estado(incluye_expirada=True)
    op.drop_constraint(op.f(nombre), "reservas", type_="check")
    op.create_check_constraint(op.f(nombre), "reservas", ESTADOS_ANTERIORES)
    op.drop_index("ix_reservas_pendientes_expiracion", table_name="reservas")
    op.drop_column("reservas", "fecha_expirada")
    op.drop_column("reservas", "fecha_expiracion")
    op.drop_constraint(
        "tiempo_confirmacion_valido", "configuracion_establecimiento", type_="check"
    )
    op.drop_column("configuracion_establecimiento", "tiempo_confirmacion_minutos")
