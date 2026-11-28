"""Agrega registro de ingreso de reservas."""
from alembic import op
import sqlalchemy as sa

revision = 'a28100010001'
down_revision = '92e7b6a965bc'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('reservas', sa.Column('fecha_ingreso', sa.DateTime(timezone=True), nullable=True))
    op.add_column('reservas', sa.Column('id_usuario_ingreso', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_reservas_usuario_ingreso', 'reservas', 'usuarios', ['id_usuario_ingreso'], ['id_usuario'])
    op.create_check_constraint('ck_reservas_ingreso_completo', 'reservas', '(fecha_ingreso IS NULL) = (id_usuario_ingreso IS NULL)')


def downgrade():
    if op.get_bind().execute(sa.text('SELECT EXISTS (SELECT 1 FROM reservas WHERE fecha_ingreso IS NOT NULL)')).scalar():
        raise RuntimeError('No se puede revertir: existen ingresos registrados.')
    op.drop_constraint('ck_reservas_ingreso_completo', 'reservas', type_='check')
    op.drop_constraint('fk_reservas_usuario_ingreso', 'reservas', type_='foreignkey')
    op.drop_column('reservas', 'id_usuario_ingreso')
    op.drop_column('reservas', 'fecha_ingreso')
