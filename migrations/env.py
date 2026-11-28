from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, URL
from database.conexion import Base
from config.settings import settings

import models

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def obtener_url_migraciones():
    usuario = settings.MIGRATION_DB_USER
    secreto = settings.MIGRATION_DB_PASSWORD

    if not usuario or not secreto or not secreto.get_secret_value().strip():
        raise ValueError("Configura MIGRATION_DB_USER y MIGRATION_DB_PASSWORD")

    return URL.create(
        drivername="postgresql+psycopg",
        username=usuario,
        password=secreto.get_secret_value(),
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME
    )


def run_migrations_offline():

    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        compare_server_default=True
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():

    engine = create_engine(obtener_url_migraciones())

    with engine.connect() as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True
        )

        with context.begin_transaction():
            context.run_migrations()

    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
