from datetime import datetime, timedelta, timezone
import pytest
from models.reserva_model import Reserva
from tests.test_verificacion_acceso import enviar, cantidad_eventos

@pytest.fixture
def ingreso_registrado(client, db, reserva_confirmada, propietario):
    r = db.get(Reserva, reserva_confirmada['id_reserva'])
    r.fecha_inicio = datetime.now(timezone.utc) + timedelta(minutes=10)
    r.fecha_termino = r.fecha_inicio + timedelta(hours=1)
    db.commit()
    respuesta = enviar(client, reserva_confirmada, propietario)
    assert respuesta.status_code == 200, respuesta.text
    return reserva_confirmada, respuesta.json()

@pytest.mark.parametrize('rol', ['cliente', 'propietario'])
def test_no_cancelar_tras_ingreso(client, db, ingreso_registrado, cliente, propietario, rol):
    reserva, ingreso = ingreso_registrado
    i, e = reserva['id_reserva'], reserva['id_establecimiento']
    if rol == 'cliente':
        ruta = f'/reservas/mis-reservas/{i}/cancelar'
        usuario = cliente
        respuesta = client.patch(f'/establecimientos/{e}/configuracion', headers=propietario['headers'], json={'horas_limite_cancelacion':0, 'permite_cancelacion':True})
        assert respuesta.status_code == 200, respuesta.text
    else:
        ruta = f'/establecimientos/{e}/reservas/admin/{i}/cancelar'
        usuario = propietario
    respuesta = client.patch(ruta, headers=usuario['headers'], json={'motivo_cancelacion':'Prueba'})
    assert respuesta.status_code == 409, respuesta.text
    assert 'ingreso registrado' in respuesta.text
    r = db.get(Reserva,i,populate_existing=True)
    assert r.estado == 'Confirmada'
    assert r.fecha_ingreso == datetime.fromisoformat(ingreso['fecha_ingreso'])
    assert cantidad_eventos(db,reserva) == 1

@pytest.mark.parametrize('estado, esperado', [('No asistió',409),('Finalizada',200)])
def test_estado_tras_ingreso(client,db,propietario,ingreso_registrado,estado,esperado):
    reserva, ingreso = ingreso_registrado
    i,e = reserva['id_reserva'],reserva['id_establecimiento']
    r = db.get(Reserva,i)
    r.fecha_inicio = datetime.now(timezone.utc)-timedelta(hours=2)
    r.fecha_termino = r.fecha_inicio+timedelta(hours=1)
    db.commit()
    respuesta = client.patch(f'/establecimientos/{e}/reservas/admin/{i}/estado',headers=propietario['headers'],json={'estado':estado})
    assert respuesta.status_code == esperado, respuesta.text
    r = db.get(Reserva,i,populate_existing=True)
    assert r.estado == ('Finalizada' if esperado==200 else 'Confirmada')
    assert r.fecha_ingreso == datetime.fromisoformat(ingreso['fecha_ingreso'])
    assert r.id_usuario_ingreso == propietario['id_usuario']
    if esperado==200: assert r.codigo_acceso is None
    assert cantidad_eventos(db,reserva)==1
