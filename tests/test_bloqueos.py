from datetime import timedelta


def test_crear_bloqueo(bloqueo, recurso):

    assert bloqueo["id_bloqueo"] > 0
    assert bloqueo["id_recurso"] == recurso["id_recurso"]
    assert bloqueo["activo"] is True


def test_crear_bloqueo_general(crear_bloqueo):

    bloqueo = crear_bloqueo()

    assert bloqueo["id_recurso"] is None
    assert bloqueo["activo"] is True


def test_listar_bloqueos(
    client, propietario, establecimiento, bloqueo
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/bloqueos",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        b["id_bloqueo"] == bloqueo["id_bloqueo"]
        for b in respuesta.json()
    )


def test_bloqueo_fecha_invalida(
    client, propietario, establecimiento, inicio_reserva
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/bloqueos",
        headers=propietario["headers"],
        json={
            "fecha_inicio": inicio_reserva.isoformat(),
            "fecha_termino": (
                inicio_reserva - timedelta(hours=1)
            ).isoformat(),
            "motivo": "Bloqueo invalido"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_desactivar_bloqueo(
    client, propietario, establecimiento, bloqueo
):

    id_est = establecimiento["id_establecimiento"]
    id_bloq = bloqueo["id_bloqueo"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/bloqueos/{id_bloq}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False


def test_reactivar_bloqueo(
    client, propietario, establecimiento, bloqueo
):

    id_est = establecimiento["id_establecimiento"]
    id_bloq = bloqueo["id_bloqueo"]

    ruta = f"/establecimientos/{id_est}/bloqueos/{id_bloq}"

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


def test_cliente_no_puede_crear_bloqueo(
    client, cliente, establecimiento, inicio_reserva
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/bloqueos",
        headers=cliente["headers"],
        json={
            "fecha_inicio": inicio_reserva.isoformat(),
            "fecha_termino": (
                inicio_reserva + timedelta(hours=1)
            ).isoformat(),
            "motivo": "Sin permiso"
        }
    )

    assert respuesta.status_code == 403, respuesta.text