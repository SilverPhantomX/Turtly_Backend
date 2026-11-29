from typing import Literal
from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from sqlalchemy import URL


class Settings(BaseSettings):

    # Aplicacion

    APP_NAME: str = "Turtly API"

    APP_ENV: Literal[
        "development",
        "testing",
        "production"
    ] = "development"

    APP_DEBUG: bool = False

    # Base de datos

    DB_HOST: str = "localhost"

    DB_PORT: int = Field(
        default=5432,
        ge=1,
        le=65535
    )

    DB_NAME: str

    DB_USER: str

    DB_PASSWORD: SecretStr

    # Migraciones

    MIGRATION_DB_USER: str | None = None

    MIGRATION_DB_PASSWORD: SecretStr | None = None

    # JWT

    # JWT

    JWT_SECRET_KEY: SecretStr

    JWT_ALGORITHM: Literal["HS256"] = "HS256"

    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=15,
        ge=1,
        le=60
    )

    JWT_ISSUER: str = Field(
        default="turtly-backend",
        min_length=1
    )

    JWT_AUDIENCE: str = Field(
        default="turtly-api",
        min_length=1
    )

    JWT_LEEWAY_SECONDS: int = Field(
        default=5,
        ge=0,
        le=30
    )
    
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
    default=30,
    ge=1,
    le=90
    )
    # Configuracion de Pydantic
    # Rate Limiting

    RATE_LIMIT_ENABLED: bool = True

    RATE_LIMIT_DEFAULT_REQUESTS: int = Field(
        default=120,
        ge=1
    )

    RATE_LIMIT_DEFAULT_SECONDS: int = Field(
        default=60,
        ge=1
    )

    RATE_LIMIT_MAX_KEYS: int = Field(
        default=100000,
        ge=1
    )
    EXPIRACION_ENABLED: bool = True

    EXPIRACION_INTERVAL_SECONDS: int = Field(
        default=30,
        ge=5,
        le=3600
    )
    
    EXPIRACION_BATCH_SIZE: int = Field(
        default=100,
        ge=1,
        le=1000
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        hide_input_in_errors=True
    )

    @property
    def database_url(self):

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME
        )

    @property
    def es_produccion(self):

        return self.APP_ENV == "production"

    @model_validator(mode="after")
    def validar_seguridad(self):

        if not self.DB_PASSWORD.get_secret_value().strip():

            raise ValueError(
                "DB_PASSWORD no puede estar vacia"
            )

        clave = self.JWT_SECRET_KEY.get_secret_value()

        if len(clave.strip()) < 32:

            raise ValueError(
                "JWT_SECRET_KEY debe tener al menos 32 caracteres"
            )

        if self.es_produccion:
            
            if not self.RATE_LIMIT_ENABLED:
                raise ValueError(
                    "Rate Limiting no puede estar desactivado en produccion"
                )

            if self.APP_DEBUG:

                raise ValueError(
                    "APP_DEBUG no puede estar activo en produccion"
                )

            if self.DB_USER.strip().lower() == "postgres":

                raise ValueError(
                    "No utilizar el usuario postgres en produccion"
                )

            if self.DB_NAME.strip().lower().endswith("_test"):

                raise ValueError(
                    "No utilizar la base de pruebas en produccion"
                )

            if not self.DB_HOST.strip() or not self.DB_NAME.strip() or not self.DB_USER.strip():
                raise ValueError("Datos de conexion incompletos en produccion")

            if self.DB_USER.strip().lower() == "turtly_migraciones":
                raise ValueError("El backend no debe utilizar el rol de migraciones")

            if (self.MIGRATION_DB_USER is None) != (self.MIGRATION_DB_PASSWORD is None):
                raise ValueError("Credenciales de migraciones incompletas")

            if self.MIGRATION_DB_USER is not None:
                usuario_migracion = self.MIGRATION_DB_USER.strip().lower()
                clave_migracion = self.MIGRATION_DB_PASSWORD.get_secret_value()
                if not usuario_migracion or not clave_migracion.strip():
                    raise ValueError("Credenciales de migraciones vacias")
                if usuario_migracion in {"postgres", self.DB_USER.strip().lower()}:
                    raise ValueError("Rol de migraciones debe ser independiente y no superusuario postgres")
                if clave_migracion == self.DB_PASSWORD.get_secret_value():
                    raise ValueError("Las claves de backend y migraciones deben ser distintas")

        if self.APP_ENV == "testing":

            if self.DB_NAME != "turtly_db_test":

                raise ValueError(
                    "Base de datos incorrecta para pruebas"
                )

        return self


@lru_cache
def obtener_settings():

    return Settings()
    

settings = obtener_settings()