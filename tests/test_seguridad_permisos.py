import pytest

from models.usuario_model import Usuario

from tests.test_logout import iniciar_sesion
from tests.test_disponibilidad import consultar_disponibilidad


@pytest.fixture
def otro_establecimiento(
    cliente2,
    crear_establecimiento
):

    return crear_establecimiento(cliente2)

@pytest.mark.parametrize(
    "ruta",
    [
        "/admin",
        "/configuracion",
        "/recursos",
        "/servicios",
        "/asociaciones",
        "/horarios",
        "/bloqueos",
        "/reservas/admin",
        "/reservas/admin/resumen",
        "/imagenes/admin",
        "/personal",
        "/requisitos-publicacion"
    ]
)
def test_propietario_no_accede_a_negocio_ajeno(
    client,
    establecimiento_publicado,
    otro_establecimiento,
    cliente2,
    ruta
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}{ruta}",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text


@pytest.mark.parametrize(
    "ruta, datos",
    [
        (
            "",
            {"nombre": "Modificacion no autorizada"}
        ),
        (
            "/configuracion",
            {"confirmacion_automatica": True}
        ),
        (
            "/despublicar",
            None
        ),
        (
            "/desactivar",
            None
        )
    ]
)
def test_propietario_no_modifica_negocio_ajeno(
    client,
    establecimiento_publicado,
    otro_establecimiento,
    cliente2,
    ruta,
    datos
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}{ruta}",
        headers=cliente2["headers"],
        json=datos
    )

    assert respuesta.status_code == 403, respuesta.text
    
def test_no_consultar_recurso_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    recurso
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/recursos/{id_rec}",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_modificar_recurso_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    recurso
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}",
        headers=cliente2["headers"],
        json={
            "nombre": "Recurso modificado"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_desactivar_recurso_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    recurso
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/desactivar",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_modificar_servicio_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    servicio
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}",
        headers=cliente2["headers"],
        json={
            "precio": 0
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_desactivar_servicio_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    servicio
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}/desactivar",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_desactivar_horario_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    horario
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_hor = horario["id_horario"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/horarios/{id_hor}/desactivar",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_desactivar_bloqueo_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    bloqueo
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_bloq = bloqueo["id_bloqueo"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/bloqueos/{id_bloq}/desactivar",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_modificar_imagen_ajena(
    client,
    otro_establecimiento,
    cliente2,
    imagen
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_img = imagen["id_imagen"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/imagenes/{id_img}",
        headers=cliente2["headers"],
        json={
            "descripcion": "Imagen modificada"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_reactivar_recurso_ajeno(
    client,
    otro_establecimiento,
    cliente2,
    recurso
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/reactivar",
        headers=cliente2["headers"]
    )

    assert respuesta.status_code == 404, respuesta.text
    
@pytest.mark.parametrize(
    "ruta, datos",
    [
        (
            "/configuracion",
            {"confirmacion_automatica": True}
        ),
        (
            "",
            {"nombre": "Nombre no autorizado"}
        ),
        (
            "/publicar",
            None
        ),
        (
            "/despublicar",
            None
        ),
        (
            "/desactivar",
            None
        )
    ]
)
def test_trabajador_no_ejecuta_acciones_administrativas(
    client,
    trabajador,
    establecimiento_publicado,
    personal,
    ruta,
    datos
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}{ruta}",
        headers=trabajador["headers"],
        json=datos
    )

    assert respuesta.status_code == 403, respuesta.text


def test_trabajador_no_puede_aumentar_su_rol(
    client,
    trabajador,
    establecimiento,
    personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=trabajador["headers"],
        json={
            "rol": "administrador"
        }
    )

    assert respuesta.status_code == 403, respuesta.text


def test_administrador_no_puede_desactivar_otro_administrador(
    client,
    propietario,
    administrador,
    establecimiento,
    personal,
    cliente
):

    id_est = establecimiento["id_establecimiento"]

    nuevo = client.post(
        f"/establecimientos/{id_est}/personal",
        headers=propietario["headers"],
        json={
            "correo": cliente["correo"],
            "rol": "administrador"
        }
    )

    assert nuevo.status_code == 201, nuevo.text

    id_mem = nuevo.json()["id_membresia"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/desactivar",
        headers=administrador["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text
    
def test_membresia_desactivada_invalida_permisos(
    client,
    propietario,
    trabajador,
    establecimiento,
    personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    antes = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=trabajador["headers"]
    )

    assert antes.status_code == 200, antes.text

    respuesta = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    despues = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=trabajador["headers"]
    )

    assert despues.status_code == 403, despues.text


def test_reduccion_rol_invalida_privilegios(
    client,
    propietario,
    administrador,
    establecimiento,
    personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["administrador"]["id_membresia"]

    antes = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=administrador["headers"],
        json={
            "confirmacion_automatica": True
        }
    )

    assert antes.status_code == 200, antes.text

    cambio = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=propietario["headers"],
        json={
            "rol": "trabajador"
        }
    )

    assert cambio.status_code == 200, cambio.text

    despues = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=administrador["headers"],
        json={
            "confirmacion_automatica": False
        }
    )

    assert despues.status_code == 403, despues.text


def test_aumento_rol_actualiza_privilegios(
    client,
    propietario,
    trabajador,
    establecimiento,
    personal
):

    id_est = establecimiento["id_establecimiento"]
    id_mem = personal["trabajador"]["id_membresia"]

    antes = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=trabajador["headers"],
        json={
            "confirmacion_automatica": True
        }
    )

    assert antes.status_code == 403, antes.text

    cambio = client.patch(
        f"/establecimientos/{id_est}/personal/{id_mem}/rol",
        headers=propietario["headers"],
        json={
            "rol": "administrador"
        }
    )

    assert cambio.status_code == 200, cambio.text

    despues = client.patch(
        f"/establecimientos/{id_est}/configuracion",
        headers=trabajador["headers"],
        json={
            "confirmacion_automatica": True
        }
    )

    assert despues.status_code == 200, despues.text


def test_usuario_desactivado_no_accede(
    client,
    db,
    cliente
):

    usuario = db.get(
        Usuario,
        cliente["id_usuario"]
    )

    usuario.activo = False

    db.commit()

    respuesta = client.get(
        "/auth/perfil",
        headers=cliente["headers"]
    )

    assert respuesta.status_code == 401, respuesta.text


def test_usuario_desactivado_no_renueva_sesion(
    client,
    db,
    cliente
):

    tokens = iniciar_sesion(
        client,
        cliente
    )

    usuario = db.get(
        Usuario,
        cliente["id_usuario"]
    )

    usuario.activo = False

    db.commit()

    respuesta = client.post(
        "/auth/refresh",
        json={
            "refresh_token": tokens["refresh_token"]
        }
    )

    assert respuesta.status_code == 401, respuesta.text
    
def test_no_confirmar_reserva_de_otro_negocio(
    client,
    cliente2,
    otro_establecimiento,
    reserva
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/estado",
        headers=cliente2["headers"],
        json={
            "estado": "Confirmada"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


def test_no_cancelar_reserva_de_otro_negocio(
    client,
    cliente2,
    otro_establecimiento,
    reserva
):

    id_est = otro_establecimiento["id_establecimiento"]
    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/reservas/admin/{id_res}/cancelar",
        headers=cliente2["headers"],
        json={
            "motivo_cancelacion": "Cancelacion no autorizada"
        }
    )

    assert respuesta.status_code == 404, respuesta.text


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("estado", "Confirmada"),
        ("precio", 0),
        ("id_usuario", 1),
        ("codigo_acceso", "CODIGO1234")
    ]
)
def test_cliente_no_manipula_campos_reserva(
    client,
    cliente,
    establecimiento_publicado,
    recurso,
    servicio,
    inicio_reserva,
    campo,
    valor
):

    id_est = establecimiento_publicado["id_establecimiento"]

    datos = {
        "id_servicio": servicio["id_servicio"],
        "id_recurso": recurso["id_recurso"],
        "fecha_inicio": inicio_reserva.isoformat(),
        "cantidad_personas": 2
    }

    datos[campo] = valor

    respuesta = client.post(
        f"/establecimientos/{id_est}/reservas",
        headers=cliente["headers"],
        json=datos
    )

    assert respuesta.status_code == 422, respuesta.text


def test_cancelacion_no_autorizada_no_libera_horario(
    client,
    cliente2,
    establecimiento_publicado,
    servicio,
    fecha_reserva,
    reserva
):

    id_res = reserva["id_reserva"]

    respuesta = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente2["headers"],
        json={
            "motivo_cancelacion": "Sin autorizacion"
        }
    )

    assert respuesta.status_code == 404, respuesta.text

    horarios = consultar_disponibilidad(
        client,
        establecimiento_publicado,
        servicio,
        fecha_reserva
    )

    assert len(horarios) == 14