def test_crear_horario(horario, recurso):

    assert horario["id_horario"] > 0
    assert horario["id_recurso"] == recurso["id_recurso"]
    assert horario["dia_semana"] == 1
    assert horario["activo"] is True


def test_listar_horarios(
    client, propietario, establecimiento, horario
):

    id_est = establecimiento["id_establecimiento"]

    respuesta = client.get(
        f"/establecimientos/{id_est}/horarios",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text

    assert any(
        h["id_horario"] == horario["id_horario"]
        for h in respuesta.json()
    )


def test_horario_superpuesto(
    client, propietario, establecimiento, recurso, horario
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/horarios/recurso/{id_rec}",
        headers=propietario["headers"],
        json={
            "dia_semana": 1,
            "hora_apertura": "10:00:00",
            "hora_cierre": "14:00:00"
        }
    )

    assert respuesta.status_code == 409, respuesta.text


def test_horario_invalido(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/horarios/recurso/{id_rec}",
        headers=propietario["headers"],
        json={
            "dia_semana": 1,
            "hora_apertura": "18:00:00",
            "hora_cierre": "09:00:00"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_dia_semana_invalido(
    client, propietario, establecimiento, recurso
):

    id_est = establecimiento["id_establecimiento"]
    id_rec = recurso["id_recurso"]

    respuesta = client.post(
        f"/establecimientos/{id_est}/horarios/recurso/{id_rec}",
        headers=propietario["headers"],
        json={
            "dia_semana": 8,
            "hora_apertura": "09:00:00",
            "hora_cierre": "18:00:00"
        }
    )

    assert respuesta.status_code == 422, respuesta.text


def test_desactivar_horario(
    client, propietario, establecimiento, horario
):

    id_est = establecimiento["id_establecimiento"]
    id_hor = horario["id_horario"]

    respuesta = client.patch(
        f"/establecimientos/{id_est}/horarios/{id_hor}/desactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False


def test_reactivar_horario(
    client, propietario, establecimiento, horario
):

    id_est = establecimiento["id_establecimiento"]
    id_hor = horario["id_horario"]

    ruta = f"/establecimientos/{id_est}/horarios/{id_hor}"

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


def test_reactivar_horario_superpuesto(
    client, propietario, establecimiento,
    recurso, horario, crear_horario
):

    id_est = establecimiento["id_establecimiento"]
    id_hor = horario["id_horario"]

    ruta = f"/establecimientos/{id_est}/horarios/{id_hor}"

    desactivacion = client.patch(
        f"{ruta}/desactivar",
        headers=propietario["headers"]
    )

    assert desactivacion.status_code == 200, desactivacion.text

    crear_horario(
        recurso["id_recurso"],
        dia=1,
        apertura="10:00:00",
        cierre="14:00:00"
    )

    respuesta = client.patch(
        f"{ruta}/reactivar",
        headers=propietario["headers"]
    )

    assert respuesta.status_code == 409, respuesta.text