from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session

from database.conexion import engine
from models.reserva_model import Reserva
from models.recurso_servicio_model import RecursoServicio
from models.auditoria_model import EventoAuditoria
from schemas.reserva_schema import ReservaEstadoActualizar
from services.expiracion_service import expirar_reservas_establecimiento
from services.reserva_service import actualizar_estado_reserva
from tests.concurrencia_helper import EscenarioConcurrencia

pytestmark = pytest.mark.concurrencia


@pytest.fixture
def caso_expiracion():
    assert engine.url.database == 'turtly_db_test'
    with engine.connect() as conn:
        assert conn.scalar(text('SELECT current_database()')) == 'turtly_db_test'
    e = EscenarioConcurrencia()
    try:
        e.preparar()
        yield e
    finally:
        e.limpiar()


def crear_pendiente(e, vencida):
    # Datos comprometidos y visibles para ambas conexiones independientes.
    with Session(engine) as db:
        asociacion = db.scalars(select(RecursoServicio).where(
            RecursoServicio.id_establecimiento == e.id_establecimiento,
            RecursoServicio.activo.is_(True))).first()
        assert asociacion is not None
        ahora = datetime.now(timezone.utc)
        r = Reserva(id_usuario=e.propietario['id_usuario'],
            id_establecimiento=e.id_establecimiento,
            id_recurso=asociacion.id_recurso, id_servicio=asociacion.id_servicio,
            fecha_inicio=ahora+timedelta(days=3), fecha_termino=ahora+timedelta(days=3,hours=1),
            fecha_registro=ahora-timedelta(hours=2), cantidad_personas=1,
            estado='Pendiente', precio=0, moneda='CLP',
            fecha_expiracion=ahora+timedelta(minutes=-1 if vencida else 60))
        db.add(r); db.flush(); identificador=r.id_reserva; db.commit()
        return identificador


def ejecutar_dos(a,b):
    barrera=Barrier(2)
    def ejecutar(fn):
        with Session(engine) as db:
            db.execute(text("SET LOCAL lock_timeout = '10s'"))
            db.execute(text("SET LOCAL statement_timeout = '20s'"))
            pid=db.scalar(text('SELECT pg_backend_pid()'))
            barrera.wait(timeout=10)
            try:
                resultado=fn(db)
                db.commit()
            except HTTPException as exc:
                db.rollback()
                resultado=exc.status_code
            return pid,resultado
    with ThreadPoolExecutor(max_workers=2) as pool:
        fa=pool.submit(ejecutar,a); fb=pool.submit(ejecutar,b)
        x=fa.result(timeout=35); y=fb.result(timeout=35)
    assert x[0]!=y[0], 'Las operaciones deben usar conexiones independientes'
    return x[1],y[1]


def comprobar(e,id_reserva,estado,eventos):
    with Session(engine) as db:
        r=db.get(Reserva,id_reserva)
        assert r.estado==estado
        assert (r.fecha_expirada is not None)==(estado=='Expirada')
        cantidad=db.scalar(select(func.count()).select_from(EventoAuditoria).where(
            EventoAuditoria.id_establecimiento==e.id_establecimiento,
            EventoAuditoria.id_entidad==str(id_reserva), EventoAuditoria.accion=='reserva.expirada'))
        assert cantidad==eventos


def test_dos_procesos_expiran_una_sola_vez(caso_expiracion):
    e=caso_expiracion; identificador=crear_pendiente(e,True)
    def expirar(db): return expirar_reservas_establecimiento(db,e.id_establecimiento)
    assert sorted(ejecutar_dos(expirar,expirar))==[0,1]
    comprobar(e,identificador,'Expirada',1)


@pytest.mark.parametrize('vencida',[True,False])
def test_confirmacion_compite_con_expiracion(caso_expiracion,vencida):
    e=caso_expiracion; identificador=crear_pendiente(e,vencida)
    def expirar(db): return expirar_reservas_establecimiento(db,e.id_establecimiento)
    def confirmar(db):
        actualizar_estado_reserva(db,e.id_establecimiento,identificador,
            ReservaEstadoActualizar(estado='Confirmada'),id_operador=e.propietario['id_usuario'])
        return 200
    _, resultado=ejecutar_dos(expirar,confirmar)
    assert resultado==(409 if vencida else 200)
    comprobar(e,identificador,'Expirada' if vencida else 'Confirmada',1 if vencida else 0)
