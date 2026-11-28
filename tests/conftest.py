import os
import pytest

from uuid import uuid4

# Configurar la base ANTES de importar el backend.
os.environ["APP_ENV"] = "testing"
os.environ["DB_NAME"] = "turtly_db_test"
os.environ["APP_DEBUG"] = "false"

from fastapi.testclient import TestClient
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from models.reserva_model import Reserva

from sqlalchemy import text
from sqlalchemy.orm import Session

from database.conexion import engine, obtener_db
from models.categoria_model import Categoria
from main import app

@pytest.fixture(scope="session", autouse=True)
def verificar_base_pruebas():

    # Primera protección.
    if engine.url.database != "turtly_db_test":

        pytest.exit(
            "ERROR: No se está utilizando la base de pruebas"
        )

    # Segunda protección: consultar PostgreSQL directamente.
    with engine.connect() as conexion:

        nombre_base = conexion.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if nombre_base != "turtly_db_test":

            pytest.exit(
                "ERROR: Conexión a una base de datos incorrecta"
            )


@pytest.fixture
def db():

    conexion = engine.connect()

    transaccion = conexion.begin()

    sesion = Session(
        bind=conexion,
        autoflush=False,
        join_transaction_mode="create_savepoint"
    )

    try:

        yield sesion

    finally:

        sesion.close()

        if transaccion.is_active:

            transaccion.rollback()

        conexion.close()


@pytest.fixture
def client(db):

    def obtener_db_pruebas():

        yield db

    app.dependency_overrides[obtener_db] = (
        obtener_db_pruebas
    )

    try:

        with TestClient(app) as cliente:

            yield cliente

    finally:

        app.dependency_overrides.pop(
            obtener_db,
            None
        )
        
@pytest.fixture
def crear_usuario(client):

    def crear(nombre="Usuario de prueba"):

        datos = {
            "nombre": nombre,
            "correo": f"test-{uuid4().hex}@example.com",
            "contrasena": "TurtlyTest2026!"
        }

        registro = client.post(
            "/auth/registro",
            json=datos
        )

        assert registro.status_code == 201, registro.text

        login = client.post(
            "/auth/login",
            json={
                "correo": datos["correo"],
                "contrasena": datos["contrasena"]
            }
        )

        assert login.status_code == 200, login.text

        token = login.json()["access_token"]

        return {
            **registro.json(),
            "headers": {
                "Authorization": f"Bearer {token}"
            }
        }

    return crear

@pytest.fixture
def propietario(crear_usuario):
    return crear_usuario("Propietario de prueba")


@pytest.fixture
def administrador(crear_usuario):
    return crear_usuario("Administrador de prueba")


@pytest.fixture
def trabajador(crear_usuario):
    return crear_usuario("Trabajador de prueba")


@pytest.fixture
def cliente(crear_usuario):
    return crear_usuario("Cliente de prueba")


@pytest.fixture
def cliente2(crear_usuario):
    return crear_usuario("Segundo cliente de prueba")

@pytest.fixture
def categoria(db):

    nueva_categoria = Categoria(
        nombre=f"Categoria Test {uuid4().hex[:8]}",
        descripcion="Categoria para pruebas automaticas",
        activo=True
    )

    db.add(nueva_categoria)
    db.commit()
    db.refresh(nueva_categoria)

    return nueva_categoria.id_categoria

@pytest.fixture
def crear_establecimiento(client, categoria):

    def crear(usuario):

        datos = {
            "id_categoria": categoria,
            "nombre": f"Turtly Test {uuid4().hex[:8]}",
            "descripcion": "Establecimiento de prueba",
            "direccion": "Direccion de prueba",
            "ciudad": "Temuco",
            "region": "Araucania",
            "pais": "Chile"
        }

        respuesta = client.post(
            "/establecimientos",
            json=datos,
            headers=usuario["headers"]
        )

        assert respuesta.status_code == 201, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def establecimiento(crear_establecimiento, propietario):

    return crear_establecimiento(propietario)

@pytest.fixture
def personal(
    client,
    establecimiento,
    propietario,
    administrador,
    trabajador
):

    id_est = establecimiento["id_establecimiento"]

    integrantes = {}

    for usuario, rol in [
        (administrador, "administrador"),
        (trabajador, "trabajador")
    ]:

        respuesta = client.post(
            f"/establecimientos/{id_est}/personal",
            headers=propietario["headers"],
            json={
                "correo": usuario["correo"],
                "rol": rol
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        integrantes[rol] = respuesta.json()

    return integrantes

@pytest.fixture
def crear_recurso(client, establecimiento, propietario):

    def crear(nombre="Sala de prueba", capacidad=4):

        id_est = establecimiento["id_establecimiento"]

        respuesta = client.post(
            f"/establecimientos/{id_est}/recursos",
            headers=propietario["headers"],
            json={
                "nombre": nombre,
                "tipo": "Sala",
                "descripcion": "Recurso de prueba",
                "capacidad": capacidad
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def recurso(crear_recurso):

    return crear_recurso()

@pytest.fixture
def crear_servicio(client, establecimiento, propietario):

    def crear(
        nombre="Reserva de prueba",
        duracion=60,
        precio=5000
    ):

        id_est = establecimiento["id_establecimiento"]

        respuesta = client.post(
            f"/establecimientos/{id_est}/servicios",
            headers=propietario["headers"],
            json={
                "nombre": nombre,
                "descripcion": "Servicio de prueba",
                "duracion_minutos": duracion,
                "precio": precio,
                "moneda": "CLP"
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def servicio(crear_servicio):

    return crear_servicio()

@pytest.fixture
def asociacion(
    client,
    establecimiento,
    propietario,
    recurso,
    servicio
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/asociaciones",
        headers=propietario["headers"],
        json={
            "id_recurso": recurso["id_recurso"],
            "id_servicio": servicio["id_servicio"]
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    return respuesta.json()

@pytest.fixture
def crear_horario(client, establecimiento, propietario):

    def crear(
        id_recurso,
        dia=1,
        apertura="09:00:00",
        cierre="18:00:00"
    ):

        id_est = establecimiento["id_establecimiento"]

        respuesta = client.post(
            f"/establecimientos/{id_est}/horarios/recurso/{id_recurso}",
            headers=propietario["headers"],
            json={
                "dia_semana": dia,
                "hora_apertura": apertura,
                "hora_cierre": cierre
            }
        )

        assert respuesta.status_code == 200, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def horario(crear_horario, recurso):

    return crear_horario(recurso["id_recurso"])

@pytest.fixture
def fecha_reserva():

    zona = ZoneInfo("America/Santiago")

    fecha = datetime.now(zona).date() + timedelta(days=2)

    return fecha


@pytest.fixture
def inicio_reserva(fecha_reserva):

    return datetime.combine(
        fecha_reserva,
        time(10, 0),
        tzinfo=ZoneInfo("America/Santiago")
    )
    
@pytest.fixture
def establecimiento_publicado(
    client,
    propietario,
    establecimiento,
    recurso,
    servicio,
    asociacion,
    crear_horario,
    fecha_reserva
):

    id_est = establecimiento["id_establecimiento"]

    crear_horario(
        recurso["id_recurso"],
        dia=fecha_reserva.isoweekday(),
        apertura="09:00:00",
        cierre="18:00:00"
    )

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "modo_asignacion": "manual",
            "confirmacion_automatica": False,
            "permite_cancelacion": True,
            "horas_limite_cancelacion": 2,
            "anticipacion_minima_minutos": 30,
            "anticipacion_maxima_dias": 30,
            "intervalo_reserva_minutos": 30,
            "requiere_codigo_acceso": True,
            "requiere_motivo": False,
            "permite_acompanantes": True
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = client.patch(
        f"/establecimientos/{id_est}/publicar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["publicado"] is True

    return respuesta.json()

@pytest.fixture
def crear_bloqueo(
    client,
    establecimiento,
    propietario,
    inicio_reserva
):

    def crear(id_recurso=None, inicio=None, termino=None):

        inicio = inicio or inicio_reserva
        termino = termino or (inicio + timedelta(hours=1))

        respuesta = client.post(
            f"/establecimientos/{establecimiento['id_establecimiento']}/bloqueos",
            headers=propietario["headers"],
            json={
                "id_recurso": id_recurso,
                "fecha_inicio": inicio.isoformat(),
                "fecha_termino": termino.isoformat(),
                "motivo": "Bloqueo de prueba"
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def bloqueo(crear_bloqueo, recurso):

    return crear_bloqueo(recurso["id_recurso"])

@pytest.fixture
def crear_reserva(
    client,
    establecimiento_publicado,
    recurso,
    servicio,
    inicio_reserva
):

    def crear(
        usuario,
        inicio=None,
        id_recurso=None,
        cantidad_personas=2,
        automatica=False
    ):

        id_est = establecimiento_publicado["id_establecimiento"]

        datos = {
            "id_servicio": servicio["id_servicio"],
            "fecha_inicio": (
                inicio or inicio_reserva
            ).isoformat(),
            "cantidad_personas": cantidad_personas,
            "motivo": "Reserva de prueba"
        }

        if not automatica:

            datos["id_recurso"] = (
                id_recurso if id_recurso is not None
                else recurso["id_recurso"]
            )

        return client.post(
            f"/establecimientos/{id_est}/reservas",
            headers=usuario["headers"],
            json=datos
        )

    return crear

@pytest.fixture
def reserva(crear_reserva, cliente):

    respuesta = crear_reserva(cliente)

    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()

@pytest.fixture
def reserva_confirmada(
    client,
    propietario,
    establecimiento_publicado,
    crear_reserva,
    cliente
):

    id_est = establecimiento_publicado["id_establecimiento"]

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "confirmacion_automatica": True,
            "requiere_codigo_acceso": True
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    respuesta = crear_reserva(cliente)

    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()

@pytest.fixture
def escenario_automatico(
    client,
    propietario,
    establecimiento_publicado,
    recurso,
    servicio,
    crear_recurso,
    crear_horario,
    fecha_reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    sala_pequena = crear_recurso(
        nombre="Sala pequena",
        capacidad=2
    )

    sala_grande = crear_recurso(
        nombre="Sala grande",
        capacidad=10
    )

    for sala in (sala_pequena, sala_grande):

        respuesta = client.post(
            f"/establecimientos/{id_est}/asociaciones",
            headers=propietario["headers"],
            json={
                "id_recurso": sala["id_recurso"],
                "id_servicio": servicio["id_servicio"]
            }
        )

        assert respuesta.status_code == 200, respuesta.text

        crear_horario(
            sala["id_recurso"],
            dia=fecha_reserva.isoweekday(),
            apertura="09:00:00",
            cierre="18:00:00"
        )

    configuracion = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=propietario["headers"],
        json={
            "modo_asignacion": "automatica"
        }
    )

    assert configuracion.status_code == 200, configuracion.text

    return {
        "pequena": sala_pequena,
        "mediana": recurso,
        "grande": sala_grande
    }
    
@pytest.fixture
def reserva_finalizada_en_tiempo(db, reserva_confirmada):

    id_res = reserva_confirmada["id_reserva"]

    registro = db.get(Reserva, id_res)

    assert registro is not None

    ahora = datetime.now(ZoneInfo("America/Santiago"))

    registro.fecha_inicio = ahora - timedelta(hours=2)
    registro.fecha_termino = ahora - timedelta(hours=1)

    db.commit()
    db.refresh(registro)

    return id_res

@pytest.fixture
def crear_imagen(client, propietario, establecimiento):

    def crear(
        descripcion="Imagen de prueba",
        orden=0,
        es_portada=False
    ):

        id_est = establecimiento["id_establecimiento"]

        respuesta = client.post(
            f"/establecimientos/{id_est}/imagenes",
            headers=propietario["headers"],
            json={
                "imagen_url": (
                    f"https://placehold.co/1200x800/png?text=Imagen{orden}"
                ),
                "descripcion": descripcion,
                "orden": orden,
                "es_portada": es_portada
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        return respuesta.json()

    return crear


@pytest.fixture
def imagen(crear_imagen):

    return crear_imagen(es_portada=True)
