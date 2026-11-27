import pytest


def test_crear_imagen(imagen):

    assert imagen["id_imagen"] > 0
    assert imagen["activo"] is True
    assert imagen["es_portada"] is True


def test_galeria_publica(
    client, establecimiento_publicado, imagen
):

    id_est = establecimiento_publicado["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/imagenes"
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        i["id_imagen"] == imagen["id_imagen"]
        for i in respuesta.json()
    )


def test_galeria_administrativa(
    client, propietario, establecimiento, imagen
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/imagenes/admin",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert len(respuesta.json()) == 1


def test_imagen_portada_unica(
    client, propietario, establecimiento, imagen, crear_imagen
):

    segunda = crear_imagen(
        descripcion="Segunda portada",
        orden=1,
        es_portada=True
    )

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/imagenes/admin",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    portadas = [
        i for i in respuesta.json()
        if i["es_portada"] and i["activo"]
    ]

    assert len(portadas) == 1

    assert portadas[0]["id_imagen"] == segunda["id_imagen"]


def test_cambiar_portada(
    client, propietario, establecimiento, imagen, crear_imagen
):

    segunda = crear_imagen(
        descripcion="Nueva portada",
        orden=1
    )

    id_est = establecimiento["id_establecimiento"]
    id_img = segunda["id_imagen"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/imagenes/{id_img}/portada",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["es_portada"] is True

    listado = client.get(
        f"/establecimientos/{id_est}/imagenes/admin",
        headers=propietario["headers"]
    )

    assert listado.status_code == 200, listado.text

    portadas = [
        i for i in listado.json()
        if i["es_portada"] and i["activo"]
    ]

    assert len(portadas) == 1
    assert portadas[0]["id_imagen"] == id_img


def test_actualizar_imagen(
    client, propietario, establecimiento, imagen
):

    id_est = establecimiento["id_establecimiento"]
    id_img = imagen["id_imagen"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/imagenes/{id_img}",
        headers=propietario["headers"],
        json={
            "descripcion": "Imagen actualizada",
            "orden": 5
        }
    )

    assert respuesta.status_code == 200, respuesta.text

    datos = respuesta.json()

    assert datos["descripcion"] == "Imagen actualizada"
    assert datos["orden"] == 5


def test_desactivar_imagen(
    client, propietario, establecimiento_publicado, imagen
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_img = imagen["id_imagen"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/imagenes/{id_img}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False
    assert respuesta.json()["es_portada"] is False

    galeria = client.get(
        f"/establecimientos/{id_est}/imagenes"
    )

    assert galeria.status_code == 200, galeria.text

    assert not any(
        i["id_imagen"] == id_img
        for i in galeria.json()
    )


def test_reactivar_imagen(
    client, propietario, establecimiento_publicado, imagen
):

    id_est = establecimiento_publicado["id_establecimiento"]
    id_img = imagen["id_imagen"]

    ruta = f"/establecimientos/{id_est}/imagenes/{id_img}"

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
    assert respuesta.json()["es_portada"] is False

    galeria = client.get(
        f"/establecimientos/{id_est}/imagenes"
    )

    assert galeria.status_code == 200, galeria.text

    assert any(
        i["id_imagen"] == id_img
        for i in galeria.json()
    )


def test_url_imagen_invalida(
    client, propietario, establecimiento
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/imagenes",
        headers=propietario["headers"],
        json={
            "imagen_url": "imagen_invalida",
            "descripcion": "URL incorrecta"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


@pytest.mark.parametrize(
    "rol, esperado",
    [
        ("propietario", 201),
        ("administrador", 201),
        ("trabajador", 403),
        ("cliente", 403)
    ]
)
def test_permisos_crear_imagen(
    client, establecimiento, personal,
    request, rol, esperado
):

    usuario = request.getfixturevalue(rol)

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/imagenes",
        headers=usuario["headers"],
        json={
            "imagen_url": "https://placehold.co/800x600/png",
            "descripcion": "Prueba de permisos"
        }
    )

    assert respuesta.status_code == esperado, respuesta.text