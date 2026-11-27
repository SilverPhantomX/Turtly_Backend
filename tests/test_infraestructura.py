from sqlalchemy import text


def test_base_datos_correcta(db):

    nombre = db.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert nombre == "turtly_db_test"


def test_conexion_postgresql(db):

    resultado = db.execute(
        text("SELECT 1")
    ).scalar_one()

    assert resultado == 1


def test_api_operativa(client):

    respuesta = client.get("/")

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["estado"] == "operativo"


def test_tablas_existentes(db):

    tablas_esperadas = {
        "usuarios",
        "categorias",
        "establecimientos",
        "membresias",
        "configuracion_establecimiento",
        "recursos",
        "servicios",
        "recurso_servicio",
        "horarios_recursos",
        "bloqueos_horarios",
        "reservas",
        "imagenes_establecimientos"
    }

    consulta = text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_type = 'BASE TABLE'
    """)

    tablas = set(
        db.execute(consulta).scalars().all()
    )

    faltantes = tablas_esperadas - tablas

    assert not faltantes, (
        f"Faltan las tablas: {faltantes}"
    )