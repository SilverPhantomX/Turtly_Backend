from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text

from database.conexion import engine
from main import app


def verificar_base():

    if engine.url.database != "turtly_db_test":
        raise RuntimeError("Base de datos incorrecta")

    with engine.connect() as conexion:

        nombre = conexion.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if nombre != "turtly_db_test":
            raise RuntimeError("Base de datos incorrecta")


def ejecutar_simultaneamente(*solicitudes):

    barrera = Barrier(len(solicitudes))

    def ejecutar(solicitud):

        metodo, ruta, datos = solicitud

        with TestClient(app) as cliente:

            barrera.wait(timeout=15)

            return cliente.request(
                metodo,
                ruta,
                **datos
            )

    with ThreadPoolExecutor(
        max_workers=len(solicitudes)
    ) as executor:

        tareas = [
            executor.submit(ejecutar, solicitud)
            for solicitud in solicitudes
        ]

        return [
            tarea.result(timeout=30)
            for tarea in tareas
        ]


class EscenarioConcurrencia:

    def __init__(self):

        verificar_base()

        self.identificador = uuid4().hex

        self.correos = []

        self.id_categoria = None
        self.id_establecimiento = None

        self.zona = ZoneInfo("America/Santiago")

        self.fecha = (
            datetime.now(self.zona).date()
            + timedelta(days=2)
        )

        self.inicio = datetime.combine(
            self.fecha,
            time(10, 0),
            tzinfo=self.zona
        )

        self.termino = self.inicio + timedelta(hours=1)

        self.client = TestClient(app)


    def crear_usuario(self, nombre):

        correo = (
            f"concurrencia-{uuid4().hex}@example.com"
        )

        self.correos.append(correo)

        contrasena = "TurtlyTest2026!"

        registro = self.client.post(
            "/auth/registro",
            json={
                "nombre": nombre,
                "correo": correo,
                "contrasena": contrasena
            }
        )

        assert registro.status_code == 201, registro.text

        login = self.client.post(
            "/auth/login",
            json={
                "correo": correo,
                "contrasena": contrasena
            }
        )

        assert login.status_code == 200, login.text

        return {
            **registro.json(),
            "headers": {
                "Authorization":
                    f"Bearer {login.json()['access_token']}"
            }
        }


    def preparar(self):

        with engine.begin() as conexion:

            self.id_categoria = conexion.execute(
                text("""
                    INSERT INTO categorias (
                        nombre,
                        descripcion,
                        activo
                    )
                    VALUES (
                        :nombre,
                        :descripcion,
                        true
                    )
                    RETURNING id_categoria
                """),
                {
                    "nombre": (
                        f"Concurrencia {self.identificador}"
                    ),
                    "descripcion": "Categoria temporal"
                }
            ).scalar_one()

        self.propietario = self.crear_usuario(
            "Propietario concurrencia"
        )

        self.cliente1 = self.crear_usuario(
            "Cliente concurrencia 1"
        )

        self.cliente2 = self.crear_usuario(
            "Cliente concurrencia 2"
        )

        respuesta = self.client.post(
            "/establecimientos",
            headers=self.propietario["headers"],
            json={
                "id_categoria": self.id_categoria,
                "nombre": (
                    f"Turtly Concurrencia {self.identificador}"
                ),
                "descripcion": "Pruebas simultaneas",
                "ciudad": "Temuco",
                "pais": "Chile"
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        self.id_establecimiento = (
            respuesta.json()["id_establecimiento"]
        )

        self.ruta = (
            f"/establecimientos/{self.id_establecimiento}"
        )

        configuracion = self.client.patch(
            f"{self.ruta}/configuracion",
            headers=self.propietario["headers"],
            json={
                "modo_asignacion": "manual",
                "confirmacion_automatica": False,
                "anticipacion_minima_minutos": 30,
                "anticipacion_maxima_dias": 30,
                "intervalo_reserva_minutos": 30,
                "permite_acompanantes": True,
                "requiere_motivo": False
            }
        )

        assert configuracion.status_code == 200, (
            configuracion.text
        )

        servicio = self.client.post(
            f"{self.ruta}/servicios",
            headers=self.propietario["headers"],
            json={
                "nombre": "Reserva concurrencia",
                "duracion_minutos": 60,
                "precio": 5000,
                "moneda": "CLP"
            }
        )

        assert servicio.status_code == 201, servicio.text

        self.id_servicio = servicio.json()["id_servicio"]

        self.recurso1 = self.crear_recurso(
            "Sala 1",
            4
        )

        publicacion = self.client.patch(
            f"{self.ruta}/publicar",
            headers=self.propietario["headers"]
        )

        assert publicacion.status_code == 200, (
            publicacion.text
        )


    def crear_recurso(self, nombre, capacidad):

        respuesta = self.client.post(
            f"{self.ruta}/recursos",
            headers=self.propietario["headers"],
            json={
                "nombre": nombre,
                "tipo": "Sala",
                "capacidad": capacidad
            }
        )

        assert respuesta.status_code == 201, respuesta.text

        id_recurso = respuesta.json()["id_recurso"]

        asociacion = self.client.post(
            f"{self.ruta}/asociaciones",
            headers=self.propietario["headers"],
            json={
                "id_recurso": id_recurso,
                "id_servicio": self.id_servicio
            }
        )

        assert asociacion.status_code == 200, (
            asociacion.text
        )

        horario = self.client.post(
            f"{self.ruta}/horarios/recurso/{id_recurso}",
            headers=self.propietario["headers"],
            json={
                "dia_semana": self.fecha.isoweekday(),
                "hora_apertura": "09:00:00",
                "hora_cierre": "18:00:00"
            }
        )

        assert horario.status_code == 200, horario.text

        return id_recurso


    def solicitud_reserva(
        self,
        usuario,
        id_recurso=None,
        automatica=False
    ):

        datos = {
            "id_servicio": self.id_servicio,
            "fecha_inicio": self.inicio.isoformat(),
            "cantidad_personas": 2,
            "motivo": "Prueba de concurrencia"
        }

        if not automatica:

            datos["id_recurso"] = (
                id_recurso
                if id_recurso is not None
                else self.recurso1
            )

        return (
            "POST",
            f"{self.ruta}/reservas",
            {
                "headers": usuario["headers"],
                "json": datos
            }
        )


    def contar_reservas(self):

        with engine.connect() as conexion:

            return conexion.execute(
                text("""
                    SELECT COUNT(*)
                    FROM reservas
                    WHERE id_establecimiento = :id
                    AND estado IN (
                        'Pendiente',
                        'Confirmada'
                    )
                """),
                {"id": self.id_establecimiento}
            ).scalar_one()


    def contar_bloqueos(self):

        with engine.connect() as conexion:

            return conexion.execute(
                text("""
                    SELECT COUNT(*)
                    FROM bloqueos_horarios
                    WHERE id_establecimiento = :id
                    AND activo = true
                """),
                {"id": self.id_establecimiento}
            ).scalar_one()


    def limpiar(self):

        verificar_base()

        with engine.begin() as conexion:

            if self.id_categoria is not None:

                establecimientos = conexion.execute(
                    text("""
                        SELECT id_establecimiento
                        FROM establecimientos
                        WHERE id_categoria = :categoria
                    """),
                    {"categoria": self.id_categoria}
                ).scalars().all()

                for id_est in establecimientos:

                    parametros = {"id": id_est}

                    conexion.execute(
                        text("""
                            DELETE FROM horarios_recursos
                            WHERE id_recurso IN (
                                SELECT id_recurso
                                FROM recursos
                                WHERE id_establecimiento = :id
                            )
                        """),
                        parametros
                    )

                    tablas = [
                        "reservas",
                        "bloqueos_horarios",
                        "imagenes_establecimientos",
                        "recurso_servicio",
                        "configuracion_establecimiento",
                        "membresias",
                        "recursos",
                        "servicios",
                        "establecimientos"
                    ]

                    for tabla in tablas:

                        conexion.execute(
                            text(
                                f"DELETE FROM {tabla} "
                                "WHERE id_establecimiento = :id"
                            ),
                            parametros
                        )

                conexion.execute(
                    text("""
                        DELETE FROM categorias
                        WHERE id_categoria = :id
                    """),
                    {"id": self.id_categoria}
                )

            for correo in self.correos:

                conexion.execute(
                    text("""
                        DELETE FROM usuarios
                        WHERE correo = :correo
                    """),
                    {"correo": correo}
                )

        self.client.close()