from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import ValidationError
from pwdlib.exceptions import UnknownHashError

from config.settings import Settings
from dependencies import auth
from services import seguridad


class SettingsAislados(Settings):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings,
                                   env_settings, dotenv_settings, file_secret_settings):
        return (init_settings,)


@pytest.fixture
def crear_settings():
    def crear(**cambios):
        datos = dict(APP_ENV='development', DB_NAME='turtly_db',
                     DB_USER='turtly_backend', DB_PASSWORD='clave-ficticia',
                     JWT_SECRET_KEY='x' * 32)
        datos.update(cambios)
        return SettingsAislados(_env_file=None, **datos)
    return crear


@pytest.mark.parametrize('cambios,mensaje', [
    ({'DB_PASSWORD': '  '}, 'DB_PASSWORD no puede estar vacia'),
    ({'JWT_SECRET_KEY': 'x' * 31}, 'JWT_SECRET_KEY debe tener al menos 32 caracteres'),
    ({'APP_ENV': 'production', 'RATE_LIMIT_ENABLED': False}, 'Rate Limiting no puede estar desactivado'),
    ({'APP_ENV': 'production', 'APP_DEBUG': True}, 'APP_DEBUG no puede estar activo'),
    ({'APP_ENV': 'production', 'DB_USER': 'POSTGRES'}, 'No utilizar el usuario postgres'),
    ({'APP_ENV': 'production', 'DB_NAME': 'turtly_db_test'}, 'No utilizar la base de pruebas'),
    ({'APP_ENV': 'testing'}, 'Base de datos incorrecta para pruebas'),
])
def test_configuracion_insegura_rechazada(crear_settings, cambios, mensaje):
    with pytest.raises(ValidationError, match=mensaje):
        crear_settings(**cambios)


@pytest.mark.parametrize('entorno,base', [
    ('development', 'turtly_db'),
    ('testing', 'turtly_db_test'),
    ('production', 'turtly_db'),
])
def test_configuracion_valida(crear_settings, entorno, base):
    configuracion = crear_settings(APP_ENV=entorno, DB_NAME=base)
    assert configuracion.es_produccion == (entorno == 'production')
    assert configuracion.DB_NAME == base
    assert configuracion.RATE_LIMIT_ENABLED
    assert not configuracion.APP_DEBUG


def test_url_base_datos_preserva_clave_sin_exponerla(crear_settings):
    clave = 'ficticia:@/%#?'
    url = crear_settings(DB_PASSWORD=clave).database_url
    assert url.password == clave
    assert url.username == 'turtly_backend'
    assert url.database == 'turtly_db'
    assert clave not in str(url)
    assert '***' in str(url)


@pytest.mark.parametrize('caso', ['sin_credenciales', 'sin_identidad', 'usuario_distinto'])
def test_dependencia_sesion_rechaza_inconsistencias(monkeypatch, caso):
    credenciales = HTTPAuthorizationCredentials(scheme='Bearer', credentials='ficticio')
    identidad = None if caso == 'sin_identidad' else (2, uuid4())
    monkeypatch.setattr(auth, 'obtener_identidad_token', lambda _: identidad)
    if caso == 'sin_credenciales':
        credenciales = None
    with pytest.raises(HTTPException) as exc:
        auth.obtener_id_sesion_actual(credenciales=credenciales,
                                      usuario=SimpleNamespace(id_usuario=1))
    assert exc.value.status_code == 401
    assert exc.value.headers['WWW-Authenticate'] == 'Bearer'



@pytest.mark.parametrize("error", [UnknownHashError, ValueError])
def test_verificar_contrasena_falla_de_forma_segura(monkeypatch, error):
    def verificar(*args, **kwargs):
        raise error("hash-ficticio")

    monkeypatch.setattr(
        type(seguridad.password_hash),
        "verify",
        verificar
    )

    assert seguridad.verificar_contrasena(
        "ficticia",
        "hash-ficticio"
    ) is False



@pytest.mark.parametrize('identificador', [0, -1, True])
def test_generar_token_rechaza_identificador_invalido(identificador):
    with pytest.raises(ValueError, match='Identificador de usuario invalido'):
        seguridad.generar_token(identificador)
