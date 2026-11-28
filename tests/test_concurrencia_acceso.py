from datetime import datetime, timedelta, timezone
import secrets
import pytest
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from database.conexion import engine
from models.reserva_model import Reserva
from models.auditoria_model import EventoAuditoria
from schemas.reserva_schema import ReservaCancelar
from services.reserva_service import cancelar_reserva_admin
from services.verificacion_acceso_service import verificar_codigo
from tests.test_concurrencia_expiracion import caso_expiracion, crear_pendiente, ejecutar_dos

pytestmark = pytest.mark.concurrencia


def preparar(e):
    i = crear_pendiente(e,False)
    codigo = secrets.token_hex(5).upper()
    with Session(engine) as db:
        r = db.get(Reserva,i)
        r.estado = 'Confirmada'
        r.fecha_inicio = datetime.now(timezone.utc)+timedelta(minutes=10)
        r.fecha_termino = r.fecha_inicio+timedelta(hours=1)
        r.fecha_confirmacion = datetime.now(timezone.utc)
        r.codigo_acceso = codigo
        db.commit()
    return i,codigo


def verificar(e,codigo,db):
    verificar_codigo(db,e.id_establecimiento,e.propietario['id_usuario'],codigo)
    return 200


def comprobar(e,i,estado,cantidad):
    with Session(engine) as db:
        r = db.get(Reserva,i)
        assert r.estado == estado
        assert (r.fecha_ingreso is not None)==bool(cantidad)
        assert (r.id_usuario_ingreso is not None)==bool(cantidad)
        assert db.scalar(select(func.count()).select_from(EventoAuditoria).where(EventoAuditoria.id_establecimiento==e.id_establecimiento,EventoAuditoria.id_entidad==str(i),EventoAuditoria.accion=='reserva.ingreso_registrado'))==cantidad


def test_doble_verificacion_concurrente(caso_expiracion):
    e=caso_expiracion
    i,codigo=preparar(e)
    def ingreso(db): return verificar(e,codigo,db)
    assert sorted(ejecutar_dos(ingreso,ingreso))==[200,409]
    comprobar(e,i,'Confirmada',1)


def test_ingreso_compite_con_cancelacion(caso_expiracion):
    e=caso_expiracion
    i,codigo=preparar(e)
    def ingreso(db): return verificar(e,codigo,db)
    def cancelar(db):
        cancelar_reserva_admin(db,e.id_establecimiento,i,ReservaCancelar(motivo_cancelacion='Prueba concurrente'),id_operador=e.propietario['id_usuario'])
        return 200
    a,b=ejecutar_dos(ingreso,cancelar)
    if a==200:
        assert b==409
        comprobar(e,i,'Confirmada',1)
    else:
        assert a in (404,409) and b==200
        comprobar(e,i,'Cancelada',0)
