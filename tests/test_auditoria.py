from uuid import uuid4

import pytest

from sqlalchemy import select, text

from models.auditoria_model import EventoAuditoria

from services.auditoria_service import (
    AccionAuditoria,
    EntidadAuditoria,
    registrar_evento,
    sanitizar_detalles
)


def test_registrar_evento(db, cliente):

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.LOGIN,
        entidad=EntidadAuditoria.USUARIO,
        id_usuario=cliente["id_usuario"],
        id_entidad=cliente["id_usuario"]
    )

    db.commit()

    assert evento.id_evento is not None

    assert evento.accion == "auth.login"

    assert evento.entidad == "usuario"

    assert evento.fecha_evento is not None


def test_evento_asociado_establecimiento(
    db, propietario, establecimiento
):

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.ESTABLECIMIENTO_CREADO,
        entidad=EntidadAuditoria.ESTABLECIMIENTO,
        id_usuario=propietario["id_usuario"],
        id_establecimiento=establecimiento["id_establecimiento"],
        id_entidad=establecimiento["id_establecimiento"]
    )

    db.commit()

    assert evento.id_establecimiento == (
        establecimiento["id_establecimiento"]
    )


def test_evento_automatico_sin_usuario(db):

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.RESERVA_EXPIRADA,
        entidad=EntidadAuditoria.RESERVA,
        id_entidad=1
    )

    db.commit()

    assert evento.id_usuario is None


def test_evento_entidad_uuid(db):

    identificador = uuid4()

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.LOGOUT,
        entidad=EntidadAuditoria.SESION,
        id_entidad=identificador
    )

    assert evento.id_entidad == str(identificador)


def test_evento_request_id(db):

    request_id = uuid4()

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.LOGIN,
        entidad=EntidadAuditoria.USUARIO,
        request_id=str(request_id)
    )

    assert evento.request_id == request_id


def test_evento_detalles_estado(db):

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.RESERVA_CONFIRMADA,
        entidad=EntidadAuditoria.RESERVA,
        id_entidad=1,
        detalles={
            "estado_anterior": "Pendiente",
            "estado_nuevo": "Confirmada"
        }
    )

    db.commit()

    db.refresh(evento)

    assert evento.detalles == {
        "estado_anterior": "Pendiente",
        "estado_nuevo": "Confirmada"
    }


def test_evento_detalles_rol():

    resultado = sanitizar_detalles({
        "rol_anterior": "trabajador",
        "rol_nuevo": "administrador"
    })

    assert resultado == {
        "rol_anterior": "trabajador",
        "rol_nuevo": "administrador"
    }


@pytest.mark.parametrize(
    "campo",
    [
        "contrasena",
        "contrasena_hash",
        "access_token",
        "refresh_token",
        "token_hash",
        "codigo_acceso"
    ]
)
def test_detalles_no_guardan_secretos(campo):

    resultado = sanitizar_detalles({
        campo: "SECRETO_PRUEBA",
        "estado_nuevo": "Confirmada"
    })

    assert campo not in resultado

    assert resultado == {
        "estado_nuevo": "Confirmada"
    }


def test_detalles_rechazan_valores_invalidos():

    resultado = sanitizar_detalles({
        "estado_nuevo": "SECRETO_PRUEBA",
        "rol_nuevo": "superadmin",
        "id_usuario_afectado": "123",
        "activo_nuevo": "true",
        "campo_desconocido": "dato privado"
    })

    assert resultado == {}


def test_evento_rollback(db):

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.RESERVA_CREADA,
        entidad=EntidadAuditoria.RESERVA,
        id_entidad=1
    )

    id_evento = evento.id_evento

    db.rollback()

    resultado = db.scalar(
        select(EventoAuditoria)
        .where(
            EventoAuditoria.id_evento == id_evento
        )
    )

    assert resultado is None


def test_permisos_tabla_auditoria(db):

    permisos = db.execute(
        text("""
            SELECT
                has_table_privilege(
                    current_user,
                    'public.eventos_auditoria',
                    'SELECT'
                ),
                has_table_privilege(
                    current_user,
                    'public.eventos_auditoria',
                    'INSERT'
                ),
                has_table_privilege(
                    current_user,
                    'public.eventos_auditoria',
                    'UPDATE'
                ),
                has_table_privilege(
                    current_user,
                    'public.eventos_auditoria',
                    'DELETE'
                ),
                has_table_privilege(
                    current_user,
                    'public.eventos_auditoria',
                    'TRUNCATE'
                )
        """)
    ).one()

    assert tuple(permisos) == (
        True,
        True,
        False,
        False,
        False
    )