from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy.exc import IntegrityError
from models.reserva_model import Reserva
from services.acceso_service import dentro_ventana_ingreso


@pytest.mark.parametrize('minutos,esperado', [(-16, False), (-15, True), (0, True), (59, True), (60, False)])
def test_ventana_ingreso(minutos, esperado):
    inicio = datetime(2026, 12, 1, 15, tzinfo=timezone.utc)
    assert dentro_ventana_ingreso(inicio + timedelta(minutes=minutos), inicio, inicio + timedelta(hours=1)) is esperado


def test_ventana_rechaza_fecha_sin_zona():
    inicio = datetime(2026, 12, 1, 15)
    with pytest.raises(ValueError):
        dentro_ventana_ingreso(inicio, inicio, inicio + timedelta(hours=1))


def test_ingreso_inicial_nulo(db, reserva_confirmada):
    registro = db.get(Reserva, reserva_confirmada['id_reserva'])
    assert registro.fecha_ingreso is None
    assert registro.id_usuario_ingreso is None


def test_persistir_ingreso(db, reserva_confirmada, propietario):
    registro = db.get(Reserva, reserva_confirmada['id_reserva'])
    fecha = registro.fecha_inicio
    registro.fecha_ingreso = fecha
    registro.id_usuario_ingreso = propietario['id_usuario']
    db.commit()
    db.refresh(registro)
    assert registro.fecha_ingreso == fecha
    assert registro.id_usuario_ingreso == propietario['id_usuario']
    assert registro.estado == 'Confirmada'
    assert registro.usuario.id_usuario == registro.id_usuario


@pytest.mark.parametrize('solo_fecha', [True, False])
def test_rechazar_ingreso_incompleto(db, reserva_confirmada, propietario, solo_fecha):
    registro = db.get(Reserva, reserva_confirmada['id_reserva'])
    if solo_fecha:
        registro.fecha_ingreso = registro.fecha_inicio
    else:
        registro.id_usuario_ingreso = propietario['id_usuario']
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
