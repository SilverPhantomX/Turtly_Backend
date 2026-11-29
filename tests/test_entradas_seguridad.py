from uuid import uuid4

import pytest


def datos_registro():
    return {
        "nombre": "Usuario de prueba",
        "correo": f"test-{uuid4().hex}@example.com",
        "contrasena": "TurtlyTest2026!",
    }


@pytest.mark.parametrize("contrasena", ["' OR '1'='1", "admin'--"])
def test_login_no_interpreta_sql(client, cliente, contrasena):
    respuesta = client.post("/auth/login", json={
        "correo": cliente["correo"], "contrasena": contrasena,
    })
    assert respuesta.status_code == 401, respuesta.text
    assert "access_token" not in respuesta.json()
    assert "refresh_token" not in respuesta.json()


def test_login_correo_inyeccion(client):
    respuesta = client.post("/auth/login", json={
        "correo": "' OR 1=1 --", "contrasena": "TurtlyTest2026!",
    })
    assert respuesta.status_code == 422, respuesta.text


@pytest.mark.parametrize("campo,valor", [
    ("nombre", "' OR 1=1 --"), ("ciudad", "' OR 1=1 --"),
    ("nombre", "%"), ("nombre", "_"),
])
def test_busqueda_no_interpreta_sql_ni_comodines(client, establecimiento_publicado, campo, valor):
    est = establecimiento_publicado
    control = client.get("/establecimientos", params={"nombre": est["nombre"]})
    assert control.status_code == 200, control.text
    assert any(e["id_establecimiento"] == est["id_establecimiento"] for e in control.json())
    respuesta = client.get("/establecimientos", params={campo: valor})
    assert respuesta.status_code == 200, respuesta.text
    assert all(e["id_establecimiento"] != est["id_establecimiento"] for e in respuesta.json())


@pytest.mark.parametrize("ruta", [
    "/establecimientos/1%20OR%201%3D1",
    "/reservas/mis-reservas/1%20OR%201%3D1",
])
def test_identificador_no_admite_sql(client, cliente, ruta):
    respuesta = client.get(ruta, headers=cliente["headers"])
    assert respuesta.status_code == 422, respuesta.text


@pytest.mark.parametrize("campo,valor", [
    ("nombre", "x" * 101), ("contrasena", "x" * 129),
    ("nombre", "Nombre\x00invalido"),
])
def test_registro_entrada_invalida(client, campo, valor):
    datos = datos_registro()
    datos[campo] = valor
    respuesta = client.post("/auth/registro", json=datos)
    assert respuesta.status_code == 422, respuesta.text
    assert valor not in respuesta.text
    # La solicitud rechazada no debe haber creado la cuenta.
    datos = {**datos, "nombre": "Nombre valido", "contrasena": "TurtlyTest2026!"}
    assert client.post("/auth/registro", json=datos).status_code == 201


def test_json_malformado(client):
    respuesta = client.post("/auth/login", content=b'{"correo":',
                            headers={"Content-Type": "application/json"})
    assert respuesta.status_code == 422, respuesta.text
    assert "X-Request-ID" in respuesta.headers


@pytest.mark.parametrize("campo", ["nombre", "ciudad"])
def test_busqueda_rechaza_nulo(client, campo):
    respuesta = client.get("/establecimientos", params={campo: "texto\x00invalido"})
    assert respuesta.status_code == 422, respuesta.text


@pytest.fixture
def solicitud_reserva(client, cliente, establecimiento_publicado, recurso, servicio, inicio_reserva):
    ruta = f"/establecimientos/{establecimiento_publicado['id_establecimiento']}/reservas"
    datos = {"id_servicio": servicio["id_servicio"], "id_recurso": recurso["id_recurso"],
             "fecha_inicio": inicio_reserva.isoformat(), "cantidad_personas": 2}
    return ruta, cliente["headers"], datos


def test_reserva_conserva_texto_literal(client, solicitud_reserva):
    ruta, headers, datos = solicitud_reserva
    texto = "Ensayo de O'Connor; SELECT 1; <script>prueba</script>"
    respuesta = client.post(ruta, headers=headers, json={**datos, "motivo": texto})
    assert respuesta.status_code == 201, respuesta.text
    reserva = respuesta.json()
    detalle = client.get(f"/reservas/mis-reservas/{reserva['id_reserva']}", headers=headers)
    assert detalle.status_code == 200, detalle.text
    assert detalle.json()["motivo"] == texto
    assert detalle.json()["estado"] == "Pendiente"


@pytest.mark.parametrize("campo,valor", [
    ("motivo", "texto\x00invalido"), ("observaciones", "texto\x00invalido"),
    ("motivo", "x" * 1001), ("observaciones", "x" * 2001),
    ("id_servicio", "1 OR 1=1"), ("cantidad_personas", {"valor": 2}),
])
def test_reserva_entrada_invalida(client, solicitud_reserva, campo, valor):
    ruta, headers, datos = solicitud_reserva
    respuesta = client.post(ruta, headers=headers, json={**datos, campo: valor})
    assert respuesta.status_code == 422, respuesta.text
    # Comprueba que no se ocupo el bloque con la solicitud invalida.
    valida = client.post(ruta, headers=headers, json=datos)
    assert valida.status_code == 201, valida.text
