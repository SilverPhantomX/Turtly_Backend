import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, URL
from database.conexion import Base

import models

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


MIGRATION_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["MIGRATION_DB_USER"],
    password=os.environ["MIGRATION_DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"]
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

    engine = create_engine(MIGRATION_DATABASE_URL)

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