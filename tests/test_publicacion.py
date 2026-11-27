def test_publicar_establecimiento(establecimiento_publicado):

    assert establecimiento_publicado["activo"] is True
    assert establecimiento_publicado["publicado"] is True


def test_consultar_establecimiento_publicado(
    client, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}"
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["id_establecimiento"] == id_est


def test_requisitos_publicacion_completos(
    client, propietario, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/requisitos-publicacion",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["puede_publicar"] is True


def test_despublicar_establecimiento(
    client, propietario, establecimiento_publicado
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/despublicar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["publicado"] is False

    consulta = client.get(
        f"/establecimientos/{id_est}"
    )

    assert consulta.status_code == 404, consulta.text


def test_despublicacion_automatica(
    client, propietario, establecimiento_publicado, recurso
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/recursos/{id_rec}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    consulta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=propietario["headers"]
    )

    assert consulta.status_code == 200, consulta.text
    assert consulta.json()["publicado"] is False


def test_reactivacion_no_publica_automaticamente(
    client, propietario, establecimiento_publicado, recurso
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    ruta = f"/establecimientos/{id_est}/recursos/{id_rec}"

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

    consulta = client.get(
        f"/establecimientos/{id_est}/admin",
        headers=propietario["headers"]
    )

    assert consulta.status_code == 200, consulta.text
    assert consulta.json()["publicado"] is False