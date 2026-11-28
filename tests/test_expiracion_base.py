from datetime import datetime, timedelta, timezone
import pytest
from services.expiracion_service import calcular_fecha_expiracion

@pytest.mark.parametrize('inicio,plazo,esperado', [(120,60,60),(30,60,30),(60,60,60),(120,1,1)])
def test_calcular_expiracion(inicio, plazo, esperado):
    ahora = datetime(2026, 11, 28, 10, tzinfo=timezone.utc)
    assert calcular_fecha_expiracion(ahora, ahora + timedelta(minutes=inicio), plazo) == ahora + timedelta(minutes=esperado)
