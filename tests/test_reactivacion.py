import pytest


def test_desactivar_establecimiento(
    client, propietario, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False
    assert respuesta.json()["publicado"] is False

    consulta = client.get(
        f"/establecimientos/{id_est}"
    )

    assert consulta.status_code == 404, consulta.text


def test_reactivar_establecimiento(
    client, propietario, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    ruta = f"/establecimientos/{id_est}"

    desactivacion = client.patch(
        f"{ruta}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    respuesta = client.patch(
        f"{ruta}/reactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is True
    assert respuesta.json()["publicado"] is False


def test_consultar_establecimientos_inactivos(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    desactivacion = client.patch(
        f"/establecimientos/{id_est}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    respuesta = client.get(
        "/auth/mis-establecimientos-inactivos",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        e["id_establecimiento"] == id_est
        for e in respuesta.json()
    )


def test_reactivado_desaparece_de_inactivos(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    ruta = f"/establecimientos/{id_est}"

    desactivacion = client.patch(
        f"{ruta}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    reactivacion = client.patch(
        f"{ruta}/reactivar",
        headers=propietario["headers"]
    )

    assert reactivacion.status_code == 200, reactivacion.text

    respuesta = client.get(
        "/auth/mis-establecimientos-inactivos",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert not any(
        e["id_establecimiento"] == id_est
        for e in respuesta.json()
    )


@pytest.mark.parametrize(
    "rol",
    ["administrador", "trabajador", "cliente"]
)
def test_solo_propietario_desactiva_establecimiento(
    client, establecimiento, personal, request, rol
):

    usuario = request.getfixturevalue(rol)

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/desactivar",
        headers=usuario["headers"]
    )

    assert respuesta.status_code == 403, respuesta.text


def test_no_desactivar_establecimiento_con_reservas(
    client, propietario, establecimiento_publicado, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_desactivar_recurso_reservado(
    client, propietario, establecimiento_publicado,
    recurso, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_reducir_capacidad_insuficiente(
    client, propietario, establecimiento_publicado,
    recurso, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}",
        headers=propietario["headers"],
        json={
            "capacidad": 1
        }
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_desactivar_servicio_reservado(
    client, propietario, establecimiento_publicado,
    servicio, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_modificar_duracion_servicio_reservado(
    client, propietario, establecimiento_publicado,
    servicio, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/servicios/{id_serv}",
        headers=propietario["headers"],
        json={
            "duracion_minutos": 90
        }
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_desactivar_asociacion_reservada(
    client, propietario, establecimiento_publicado,
    recurso, servicio, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]
    id_serv = servicio["id_servicio"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/asociaciones/{id_rec}/{id_serv}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_desactivar_horario_reservado(
    client, propietario, establecimiento_publicado,
    recurso, reserva, fecha_reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    listado = client.get(
        f"/establecimientos/{id_est}/horarios",
        headers=propietario["headers"],
        params={
            "id_recurso": id_rec
        }
    )

    assert listado.status_code == 200, listado.text

    horario = next(
        h for h in listado.json()
        if h["id_recurso"] == id_rec
        and h["dia_semana"] == fecha_reserva.isoweekday()
    )

    id_hor = horario["id_horario"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/horarios/{id_hor}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_no_reactivar_bloqueo_con_reserva(
    client, propietario, establecimiento_publicado,
    recurso, crear_bloqueo, crear_reserva, cliente
):

    bloqueo = crear_bloqueo(recurso["id_recurso"])

    id_est = establecimiento_publicado["id_establecimiento"]
    id_bloq = bloqueo["id_bloqueo"]

    ruta = f"/establecimientos/{id_est}/bloqueos/{id_bloq}"

    desactivacion = client.patch(
        f"{ruta}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    reserva = crear_reserva(cliente)

    assert reserva.status_code == 201, reserva.text

    respuesta = client.patch(
        f"{ruta}/reactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text


def test_desactivar_recurso_despues_de_cancelar(
    client, propietario, cliente,
    establecimiento_publicado, recurso, reserva
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]
    id_res = reserva["id_reserva"]

    cancelacion = client.patch(
        f"/reservas/mis-reservas/{id_res}/cancelar",
        headers=cliente["headers"],
        json={
            "motivo_cancelacion": "Prueba de desactivacion"
        }
    )

    assert cancelacion.status_code == 200, cancelacion.text

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False

    historial = client.get(
        f"/reservas/mis-reservas/{id_res}",
        headers=cliente["headers"]
    )

    assert historial.status_code == 200, historial.text
    assert historial.json()["estado"] == "Cancelada"


def test_despublicacion_al_perder_ultimo_horario(
    client, propietario, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    listado = client.get(
        f"/establecimientos/{id_est}/horarios",
        headers=propietario["headers"]
    )

    assert listado.status_code == 200, listado.text

    horarios = listado.json()

    assert len(horarios) == 1

    id_hor = horarios[0]["id_horario"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/horarios/{id_hor}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    consulta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=propietario["headers"]
    )

    assert consulta.status_code == 200, consulta.text
    assert consulta.json()["publicado"] is False