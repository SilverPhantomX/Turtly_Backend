"""Comprobaciones de seguridad sobre PostgreSQL real (solo base de pruebas)."""
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from database.conexion import engine

TABLAS = set('alembic_version bloqueos_horarios categorias configuracion_establecimiento establecimientos eventos_auditoria horarios_recursos imagenes_establecimientos membresias recurso_servicio recursos refresh_tokens reservas servicios sesiones usuarios'.split())


@pytest.fixture
def conexion_segura():
    with engine.connect() as conn:
        assert conn.execute(text('SELECT current_database()')).scalar_one() == 'turtly_db_test'
        assert conn.execute(text('SELECT current_user')).scalar_one() == 'turtly_backend'
        yield conn


def test_pg_identidad(conexion_segura):
    assert conexion_segura.execute(text('SELECT session_user')).scalar_one() == 'turtly_backend'


def test_pg_roles_sin_privilegios(conexion_segura):
    filas = conexion_segura.execute(text("""
        SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
               rolreplication, rolbypassrls FROM pg_roles
        WHERE rolname IN ('turtly_backend','turtly_migraciones')
    """)).all()
    assert len(filas) == 2
    for nombre, login, *privilegios in filas:
        assert login and not any(privilegios), nombre


def test_pg_sin_membresias_backend(conexion_segura):
    assert not conexion_segura.execute(text("""
        SELECT rolname FROM pg_roles WHERE rolname <> current_user
          AND pg_has_role(current_user, oid, 'MEMBER')
    """)).all()


def test_pg_propiedad_tablas(conexion_segura):
    filas = dict(conexion_segura.execute(text("""
        SELECT c.relname, pg_get_userbyid(c.relowner) FROM pg_class c
        JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p')
    """)).all())
    assert TABLAS <= filas.keys()
    assert all(filas[t] == 'turtly_migraciones' for t in TABLAS)


def test_pg_esquema_y_base(conexion_segura):
    assert tuple(conexion_segura.execute(text("""
        SELECT has_schema_privilege(current_user,'public','USAGE'),
               has_schema_privilege(current_user,'public','CREATE'),
               has_database_privilege(current_user,current_database(),'CONNECT'),
               has_database_privilege(current_user,current_database(),'CREATE')
    """)).one()) == (True, False, True, False)


def test_pg_permisos_auditoria(conexion_segura):
    assert tuple(conexion_segura.execute(text("""
        SELECT has_table_privilege(current_user,'public.eventos_auditoria','SELECT'),
               has_table_privilege(current_user,'public.eventos_auditoria','INSERT'),
               has_any_column_privilege(current_user,'public.eventos_auditoria','UPDATE'),
               has_table_privilege(current_user,'public.eventos_auditoria','DELETE,TRUNCATE,TRIGGER')
    """)).one()) == (True, True, False, False)


def test_pg_permisos_alembic(conexion_segura):
    assert tuple(conexion_segura.execute(text("""
        SELECT has_table_privilege(current_user,'public.alembic_version','SELECT'),
               has_any_column_privilege(current_user,'public.alembic_version','INSERT,UPDATE'),
               has_table_privilege(current_user,'public.alembic_version','DELETE,TRUNCATE,TRIGGER')
    """)).one()) == (True, False, False)


def test_pg_sin_truncate(conexion_segura):
    assert not conexion_segura.execute(text("""
        SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p')
          AND has_table_privilege(current_user,c.oid,'TRUNCATE')
    """)).all()


def test_pg_limites_conexiones(conexion_segura):
    assert dict(conexion_segura.execute(text("""
        SELECT rolname,rolconnlimit FROM pg_roles
        WHERE rolname IN ('turtly_backend','turtly_migraciones')
    """)).all()) == {'turtly_backend':30, 'turtly_migraciones':5}


def test_pg_timeouts_efectivos(conexion_segura):
    valores = dict(conexion_segura.execute(text("""
        SELECT name, setting FROM pg_settings WHERE name IN
        ('statement_timeout','lock_timeout','idle_in_transaction_session_timeout')
    """)).all())
    assert valores == {'statement_timeout':'30000','lock_timeout':'5000','idle_in_transaction_session_timeout':'60000'}


def test_pg_red_local(conexion_segura):
    assert conexion_segura.execute(text('SHOW listen_addresses')).scalar_one() == 'localhost'


@pytest.mark.parametrize('sql', [
    'UPDATE public.eventos_auditoria SET accion=accion WHERE false',
    'DELETE FROM public.eventos_auditoria WHERE false',
    'UPDATE public.alembic_version SET version_num=version_num WHERE false',
    'CREATE TABLE public.seguridad_prueba_{identificador} (id integer)',
])
def test_pg_operacion_denegada(conexion_segura, sql):
    # Incluso si la seguridad falla, el savepoint revierte cualquier DDL.
    sp = conexion_segura.begin_nested()
    try:
        with pytest.raises(DBAPIError) as error:
            conexion_segura.execute(text(sql.format(identificador=uuid4().hex)))
        assert getattr(error.value.orig, 'sqlstate', None) == '42501'
    finally:
        sp.rollback()
