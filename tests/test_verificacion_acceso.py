from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import select, func
from models.reserva_model import Reserva
from models.auditoria_model import EventoAuditoria
import services.verificacion_acceso_service as servicio


def ruta(id_est):
    return f'/establecimientos/{id_est}/reservas/admin/verificar-codigo'


def enviar(client, reserva, usuario=None, codigo=None, id_est=None):
    return client.post(ruta(id_est or reserva['id_establecimiento']),
                       headers=usuario['headers'] if usuario else {},
                       json={'codigo_acceso': codigo if codigo is not None else reserva['codigo_acceso']})


@pytest.fixture
def ingreso_disponible(db, reserva_confirmada):
    registro = db.get(Reserva, reserva_confirmada['id_reserva'])
    registro.fecha_inicio = datetime.now(timezone.utc) - timedelta(minutes=5)
    registro.fecha_termino = registro.fecha_inicio + timedelta(hours=1)
    db.commit()
    return reserva_confirmada


def cantidad_eventos(db, reserva):
    return db.scalar(select(func.count()).select_from(EventoAuditoria).where(
        EventoAuditoria.accion == 'reserva.ingreso_registrado',
        EventoAuditoria.id_entidad == str(reserva['id_reserva'])))


@pytest.mark.parametrize('rol', ['propietario', 'administrador', 'trabajador'])
def test_ingreso_personal(client, db, ingreso_disponible, personal, request, rol):
    usuario = request.getfixturevalue(rol)
    r = enviar(client, ingreso_disponible, usuario)
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos['estado'] == 'Confirmada'
    assert datos['id_usuario_ingreso'] == usuario['id_usuario']
    assert 'codigo_acceso' not in datos
    registro = db.get(Reserva, datos['id_reserva'], populate_existing=True)
    assert registro.fecha_ingreso is not None
    assert registro.id_usuario_ingreso == usuario['id_usuario']
    evento = db.scalar(select(EventoAuditoria).where(
        EventoAuditoria.accion == 'reserva.ingreso_registrado',
        EventoAuditoria.id_entidad == str(registro.id_reserva)))
    assert evento.id_usuario == usuario['id_usuario']
    assert evento.id_establecimiento == registro.id_establecimiento
    assert registro.codigo_acceso not in str(evento.detalles)
    assert cantidad_eventos(db, ingreso_disponible) == 1


def test_ingreso_requiere_login(client, ingreso_disponible):
    assert enviar(client, ingreso_disponible).status_code == 401


def test_cliente_no_registra_ingreso(client, ingreso_disponible, cliente):
    assert enviar(client, ingreso_disponible, cliente).status_code == 403


def test_codigo_no_cruza_establecimientos(client, ingreso_disponible, cliente2, crear_establecimiento):
    otro = crear_establecimiento(cliente2)
    assert enviar(client, ingreso_disponible, cliente2, id_est=otro['id_establecimiento']).status_code == 404


def test_codigo_inexistente(client, ingreso_disponible, propietario):
    codigo = '0000000000' if ingreso_disponible['codigo_acceso'] != '0000000000' else '1111111111'
    assert enviar(client, ingreso_disponible, propietario, codigo=codigo).status_code == 404


@pytest.mark.parametrize('codigo', ['ABC', 'G'*10, 'A'*11])
def test_formato_codigo(client, ingreso_disponible, propietario, codigo):
    r = enviar(client, ingreso_disponible, propietario, codigo=codigo)
    assert r.status_code == 422
    assert codigo not in r.text


@pytest.mark.parametrize('minutos', [30, -90])
def test_fuera_ventana(client, db, ingreso_disponible, propietario, minutos):
    registro = db.get(Reserva, ingreso_disponible['id_reserva'])
    registro.fecha_inicio = datetime.now(timezone.utc) + timedelta(minutes=minutos)
    registro.fecha_termino = registro.fecha_inicio + timedelta(hours=1)
    db.commit()
    assert enviar(client, ingreso_disponible, propietario).status_code == 409
    assert cantidad_eventos(db, ingreso_disponible) == 0


def test_no_reutilizar_codigo(client, db, ingreso_disponible, propietario):
    primera = enviar(client, ingreso_disponible, propietario, codigo=ingreso_disponible['codigo_acceso'].lower())
    assert primera.status_code == 200, primera.text
    segunda = enviar(client, ingreso_disponible, propietario)
    assert segunda.status_code == 409
    registro = db.get(Reserva, ingreso_disponible['id_reserva'], populate_existing=True)
    assert registro.fecha_ingreso == datetime.fromisoformat(primera.json()['fecha_ingreso'])
    assert cantidad_eventos(db, ingreso_disponible) == 1


def test_estado_no_confirmado(client, db, ingreso_disponible, propietario):
    registro = db.get(Reserva, ingreso_disponible['id_reserva'])
    registro.estado = 'Cancelada'
    db.commit()
    assert enviar(client, ingreso_disponible, propietario).status_code == 409
    assert cantidad_eventos(db, ingreso_disponible) == 0


def test_ingreso_rollback(db, ingreso_disponible, propietario, monkeypatch):
    def falla(**kwargs):
        raise RuntimeError('fallo de auditoria')
    monkeypatch.setattr(servicio, 'registrar_evento', falla)
    with pytest.raises(RuntimeError):
        servicio.verificar_codigo(db, ingreso_disponible['id_establecimiento'], propietario['id_usuario'], ingreso_disponible['codigo_acceso'])
    registro = db.get(Reserva, ingreso_disponible['id_reserva'], populate_existing=True)
    assert registro.fecha_ingreso is None
    assert registro.id_usuario_ingreso is None
    assert cantidad_eventos(db, ingreso_disponible) == 0
