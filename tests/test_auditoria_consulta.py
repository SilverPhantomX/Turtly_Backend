from datetime import datetime, timedelta, timezone

import pytest

from services.auditoria_service import (
    registrar_evento,
    AccionAuditoria,
    EntidadAuditoria
)


def ruta_auditoria(establecimiento):

    return (
        f"/establecimientos/"
        f"{establecimiento['id_establecimiento']}"
        f"/auditoria"
    )


def registrar_eventos_prueba(
    db,
    establecimiento,
    propietario,
    cantidad=5
):

    eventos = []

    for numero in range(cantidad):

        evento = registrar_evento(
            db=db,
            accion=AccionAuditoria.RECURSO_CREADO,
            entidad=EntidadAuditoria.RECURSO,
            id_entidad=900000 + numero,
            id_usuario=propietario["id_usuario"],
            id_establecimiento=(
                establecimiento["id_establecimiento"]
            )
        )

        eventos.append(evento)

    db.commit()

    return eventos

def test_propietario_consulta_auditoria(
    client, propietario, establecimiento
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200

    assert "eventos" in respuesta.json()


def test_administrador_consulta_auditoria(
    client, administrador, establecimiento, personal
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=administrador["headers"]
    )

    assert respuesta.status_code == 200


def test_trabajador_no_consulta_auditoria(
    client, trabajador, establecimiento, personal
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=trabajador["headers"]
    )

    assert respuesta.status_code == 403


def test_cliente_no_consulta_auditoria(
    client, cliente, establecimiento
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 403


def test_auditoria_requiere_autenticacion(
    client, establecimiento
):

    respuesta = client.get(
        ruta_auditoria(establecimiento)
    )

    assert respuesta.status_code == 401
    
def test_propietario_no_consulta_auditoria_ajena(
    client,
    cliente2,
    establecimiento,
    crear_establecimiento
):

    crear_establecimiento(cliente2)

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 403


def test_auditoria_solo_eventos_propios(
    client,
    db,
    propietario,
    establecimiento,
    cliente2,
    crear_establecimiento
):

    otro = crear_establecimiento(cliente2)

    evento = registrar_evento(
        db=db,
        accion=AccionAuditoria.RECURSO_CREADO,
        entidad=EntidadAuditoria.RECURSO,
        id_entidad=999999,
        id_usuario=cliente2["id_usuario"],
        id_establecimiento=otro["id_establecimiento"]
    )

    db.commit()

    id_evento_ajeno = str(evento.id_evento)

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200

    for evento in respuesta.json()["eventos"]:

        assert evento["id_evento"] != id_evento_ajeno

        assert evento["id_establecimiento"] == (
            establecimiento["id_establecimiento"]
        )


def test_auditoria_no_expone_eventos_auth(
    client, db, propietario, establecimiento
):

    registrar_evento(
        db=db,
        accion=AccionAuditoria.LOGIN,
        entidad=EntidadAuditoria.SESION,
        id_usuario=propietario["id_usuario"],
        id_establecimiento=(
            establecimiento["id_establecimiento"]
        )
    )

    db.commit()

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200

    for evento in respuesta.json()["eventos"]:

        assert not evento["accion"].startswith("auth.")
        
def test_filtrar_por_accion(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={"accion": "recurso.creado"}
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["total"] == 5

    assert all(
        e["accion"] == "recurso.creado"
        for e in datos["eventos"]
    )


def test_filtrar_por_entidad(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={"entidad": "recurso"}
    )

    assert respuesta.status_code == 200

    assert respuesta.json()["total"] == 5


def test_filtrar_por_id_entidad(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "id_entidad": "900002"
        }
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["total"] == 1

    assert datos["eventos"][0]["id_entidad"] == "900002"


def test_filtrar_por_usuario(
    client,
    db,
    propietario,
    establecimiento,
    administrador,
    personal
):

    registrar_evento(
        db=db,
        accion=AccionAuditoria.RECURSO_MODIFICADO,
        entidad=EntidadAuditoria.RECURSO,
        id_entidad=999999,
        id_usuario=administrador["id_usuario"],
        id_establecimiento=(
            establecimiento["id_establecimiento"]
        )
    )

    db.commit()

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "id_usuario": administrador["id_usuario"]
        }
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["total"] >= 1

    assert all(
        e["id_usuario"] == administrador["id_usuario"]
        for e in datos["eventos"]
    )


def test_filtrar_por_fechas(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    ahora = datetime.now(timezone.utc)

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "fecha_desde": (
                ahora - timedelta(minutes=10)
            ).isoformat(),

            "fecha_hasta": (
                ahora + timedelta(minutes=10)
            ).isoformat()
        }
    )

    assert respuesta.status_code == 200

    assert respuesta.json()["total"] >= 5


def test_filtro_sin_resultados(
    client, propietario, establecimiento
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "id_entidad": "999999999"
        }
    )

    assert respuesta.status_code == 200

    assert respuesta.json()["total"] == 0

    assert respuesta.json()["eventos"] == []

    assert respuesta.json()["tiene_mas"] is False
    
def test_paginacion_auditoria(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "limite": 2
        }
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["total"] == 5

    assert len(datos["eventos"]) == 2

    assert datos["tiene_mas"] is True


def test_paginas_no_repetidas(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    primera = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "limite": 2,
            "desplazamiento": 0
        }
    )

    segunda = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "limite": 2,
            "desplazamiento": 2
        }
    )

    assert primera.status_code == 200

    assert segunda.status_code == 200

    ids_primera = {
        e["id_evento"]
        for e in primera.json()["eventos"]
    }

    ids_segunda = {
        e["id_evento"]
        for e in segunda.json()["eventos"]
    }

    assert not ids_primera.intersection(ids_segunda)


def test_ultima_pagina_auditoria(
    client, db, propietario, establecimiento
):

    registrar_eventos_prueba(
        db, establecimiento, propietario
    )

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params={
            "entidad": "recurso",
            "limite": 2,
            "desplazamiento": 4
        }
    )

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert len(datos["eventos"]) == 1

    assert datos["tiene_mas"] is False
    
@pytest.mark.parametrize(
    "parametros",
    [
        {"limite": 101},

        {"desplazamiento": -1},

        {
            "fecha_desde": "2026-12-02T00:00:00Z",
            "fecha_hasta": "2026-12-01T00:00:00Z"
        }
    ]
)
def test_parametros_auditoria_invalidos(
    client,
    propietario,
    establecimiento,
    parametros
):

    respuesta = client.get(
        ruta_auditoria(establecimiento),
        headers=propietario["headers"],
        params=parametros
    )

    assert respuesta.status_code == 422