from datetime import datetime, timedelta, timezone

from models.reserva_model import Reserva
from services.expiracion_service import expirar_reservas_establecimiento


def vencer(db, datos):
    r = db.get(Reserva, datos['id_reserva'])
    r.fecha_expiracion = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    return r


def consultar(client, reserva):
    inicio = datetime.fromisoformat(reserva['fecha_inicio'].replace('Z','+00:00'))
    from zoneinfo import ZoneInfo
    fecha = inicio.astimezone(ZoneInfo('America/Santiago')).date()
    respuesta = client.get(f"/establecimientos/{reserva['id_establecimiento']}/disponibilidad", params={
        'id_servicio': reserva['id_servicio'], 'fecha': fecha.isoformat(),
        'cantidad_personas': 2, 'id_recurso': reserva['id_recurso']})
    assert respuesta.status_code == 200, respuesta.text
    return any(datetime.fromisoformat(h['fecha_inicio'].replace('Z','+00:00')) == inicio for h in respuesta.json()['horarios'])


def test_disponibilidad_ignora_vencida_sin_escribir(client, db, reserva):
    r = vencer(db, reserva)
    assert consultar(client, reserva)
    db.refresh(r)
    assert r.estado == 'Pendiente'
    assert r.fecha_expirada is None


def test_disponibilidad_respeta_pendiente_vigente(client, reserva):
    assert not consultar(client, reserva)


def test_disponibilidad_respeta_confirmada(client, db, reserva_confirmada):
    vencer(db, reserva_confirmada)
    assert not consultar(client, reserva_confirmada)


def test_historial_personal_filtra_expirada(client, db, cliente, reserva):
    r = vencer(db, reserva)
    expirar_reservas_establecimiento(db, r.id_establecimiento)
    db.commit()
    respuesta = client.get('/reservas/mis-reservas', headers=cliente['headers'], params={'estado':'Expirada'})
    assert respuesta.status_code == 200, respuesta.text
    assert any(x['id_reserva']==reserva['id_reserva'] and x['estado']=='Expirada' for x in respuesta.json())


def test_resumen_personal_expiradas(client, db, cliente, reserva):
    r = vencer(db, reserva)
    expirar_reservas_establecimiento(db, r.id_establecimiento)
    db.commit()
    respuesta = client.get('/reservas/mis-reservas/resumen', headers=cliente['headers'])
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()['expiradas'] == 1
