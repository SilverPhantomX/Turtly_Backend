import pytest
from pydantic import ValidationError
from config.settings import Settings


class SettingsAislados(Settings):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings,
                                   env_settings, dotenv_settings, file_secret_settings):
        return (init_settings,)


def crear(**cambios):
    datos = dict(APP_ENV="production", DB_HOST="localhost", DB_NAME="turtly_db",
                 DB_USER="turtly_backend", DB_PASSWORD="clave-ficticia-runtime",
                 JWT_SECRET_KEY="x" * 48)
    datos.update(cambios)
    return SettingsAislados(_env_file=None, **datos)


@pytest.mark.parametrize("cambios,mensaje", [
    ({"DB_HOST": " "}, "Datos de conexion incompletos"),
    ({"DB_NAME": " "}, "Datos de conexion incompletos"),
    ({"DB_USER": " "}, "Datos de conexion incompletos"),
    ({"DB_USER": " POSTGRES "}, "No utilizar el usuario postgres"),
    ({"DB_NAME": "TURTLY_DB_TEST"}, "No utilizar la base de pruebas"),
    ({"DB_USER": "turtly_migraciones"}, "rol de migraciones"),
    ({"MIGRATION_DB_USER": "turtly_migraciones"}, "Credenciales de migraciones incompletas"),
    ({"MIGRATION_DB_PASSWORD": "clave"}, "Credenciales de migraciones incompletas"),
    ({"MIGRATION_DB_USER": " ", "MIGRATION_DB_PASSWORD": "clave"}, "Credenciales de migraciones vacias"),
    ({"MIGRATION_DB_USER": "turtly_migraciones", "MIGRATION_DB_PASSWORD": " "}, "Credenciales de migraciones vacias"),
    ({"MIGRATION_DB_USER": "TURTLY_BACKEND", "MIGRATION_DB_PASSWORD": "otra"}, "Rol de migraciones debe ser independiente"),
    ({"MIGRATION_DB_USER": "postgres", "MIGRATION_DB_PASSWORD": "otra"}, "Rol de migraciones debe ser independiente"),
    ({"MIGRATION_DB_USER": "turtly_migraciones", "MIGRATION_DB_PASSWORD": "clave-ficticia-runtime"}, "Las claves de backend y migraciones deben ser distintas"),
])
def test_produccion_rechaza_configuracion(cambios, mensaje):
    with pytest.raises(ValidationError, match=mensaje):
        crear(**cambios)


def test_produccion_sin_credenciales_migraciones():
    cfg = crear()
    assert cfg.es_produccion
    assert cfg.MIGRATION_DB_USER is None
    assert cfg.MIGRATION_DB_PASSWORD is None


def test_produccion_credenciales_migraciones_independientes():
    cfg = crear(MIGRATION_DB_USER="turtly_migraciones", MIGRATION_DB_PASSWORD="otra-clave-ficticia")
    assert cfg.database_url.username == "turtly_backend"
    assert cfg.MIGRATION_DB_USER == "turtly_migraciones"
