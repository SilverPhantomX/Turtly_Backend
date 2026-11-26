from datetime import (
    datetime, timedelta, time, timezone
)
from zoneinfo import ZoneInfo
from getpass import getpass

from sqlalchemy import select

from database.conexion import SessionLocal
from services.seguridad import generar_hash

from models import (
    Usuario,
    Categoria,
    Establecimiento,
    Membresia,
    ConfiguracionEstablecimiento,
    Recurso,
    Servicio,
    RecursoServicio,
    HorarioRecurso,
    BloqueoHorario,
    Reserva
)


def crear_turtly_lab():

    with SessionLocal() as db:

        existente = db.scalar(
            select(Establecimiento).where(
                Establecimiento.nombre == "Turtly Lab"
            )
        )

        if existente is not None:
            print("Turtly Lab ya existe.")
            return

        cuentas = [
            ("Propietario Lab", "propietario@turtlylab.com"),
            ("Administrador Lab", "admin@turtlylab.com"),
            ("Trabajador Lab", "trabajador@turtlylab.com"),
            ("Cliente 1 Lab", "cliente1@turtlylab.com"),
            ("Cliente 2 Lab", "cliente2@turtlylab.com")
        ]

        correos = [correo for _, correo in cuentas]

        if db.scalar(
            select(Usuario.id_usuario)
            .where(Usuario.correo.in_(correos))
            .limit(1)
        ) is not None:
            print("Ya existen cuentas con los correos de prueba.")
            return

        categoria = db.scalar(
            select(Categoria).where(
                Categoria.nombre == "Otros",
                Categoria.activo.is_(True)
            )
        )

        if categoria is None:
            print("No se encontró la categoría Otros.")
            return

        contrasena = getpass(
            "Contraseña para las cuentas de prueba: "
        )

        if not 8 <= len(contrasena) <= 128:
            print("La contraseña debe tener entre 8 y 128 caracteres.")
            return

        try:

            # 1. USUARIOS

            usuarios = []

            for nombre, correo in cuentas:

                usuario = Usuario(
                    nombre=nombre,
                    correo=correo,
                    contrasena_hash=generar_hash(contrasena),
                    activo=True
                )

                db.add(usuario)
                usuarios.append(usuario)

            db.flush()

            # 2. ESTABLECIMIENTO

            establecimiento = Establecimiento(
                id_categoria=categoria.id_categoria,
                nombre="Turtly Lab",
                descripcion="Establecimiento exclusivo para pruebas",
                direccion="Dirección ficticia de pruebas",
                ciudad="Temuco",
                region="La Araucanía",
                pais="Chile",
                zona_horaria="America/Santiago",
                activo=True,
                publicado=False
            )

            db.add(establecimiento)
            db.flush()

            id_est = establecimiento.id_establecimiento

            # 3. MEMBRESÍAS

            roles = [
                "propietario",
                "administrador",
                "trabajador"
            ]

            for usuario, rol in zip(usuarios[:3], roles):

                db.add(Membresia(
                    id_usuario=usuario.id_usuario,
                    id_establecimiento=id_est,
                    rol=rol,
                    activo=True
                ))

            # 4. CONFIGURACIÓN

            db.add(ConfiguracionEstablecimiento(
                id_establecimiento=id_est,
                confirmacion_automatica=False,
                permite_cancelacion=True,
                horas_limite_cancelacion=2,
                anticipacion_minima_minutos=30,
                anticipacion_maxima_dias=30,
                intervalo_reserva_minutos=30,
                requiere_codigo_acceso=True,
                requiere_motivo=True,
                permite_acompanantes=True,
                max_reservas_activas=3,
                modo_asignacion="manual",
                instrucciones_reserva="Reserva de prueba Turtly Lab"
            ))

            # 5. RECURSOS

            recursos = {}

            capacidades = {
                "A": 2,
                "B": 4,
                "C": 6,
                "D": 10,
                "E": 20,
                "F": 4
            }

            for letra, capacidad in capacidades.items():

                recurso = Recurso(
                    id_establecimiento=id_est,
                    nombre=f"Sala {letra}",
                    tipo="Sala de pruebas",
                    capacidad=capacidad,
                    activo=letra != "F"
                )

                db.add(recurso)
                recursos[letra] = recurso

            db.flush()

            # 6. SERVICIOS

            servicios = {}

            datos_servicios = [
                ("corta", "Reserva corta", 30, 0),
                ("estandar", "Reserva estándar", 60, 5000),
                ("extendida", "Reserva extendida", 90, 8000),
                ("grupal", "Reserva grupal", 120, 12000)
            ]

            for clave, nombre, duracion, precio in datos_servicios:

                servicio = Servicio(
                    id_establecimiento=id_est,
                    nombre=nombre,
                    duracion_minutos=duracion,
                    precio=precio,
                    moneda="CLP",
                    activo=True
                )

                db.add(servicio)
                servicios[clave] = servicio

            db.flush()

            # 7. ASOCIACIONES

            for letra, recurso in recursos.items():

                for clave, servicio in servicios.items():

                    if clave == "grupal" and letra not in ("C", "D", "E"):
                        continue

                    db.add(RecursoServicio(
                        id_establecimiento=id_est,
                        id_recurso=recurso.id_recurso,
                        id_servicio=servicio.id_servicio,
                        activo=True
                    ))

            # 8. HORARIOS

            for recurso in recursos.values():

                for dia in range(1, 6):

                    for apertura, cierre in [
                        (time(9), time(13)),
                        (time(14), time(20))
                    ]:

                        db.add(HorarioRecurso(
                            id_recurso=recurso.id_recurso,
                            dia_semana=dia,
                            hora_apertura=apertura,
                            hora_cierre=cierre,
                            activo=True
                        ))

                db.add(HorarioRecurso(
                    id_recurso=recurso.id_recurso,
                    dia_semana=6,
                    hora_apertura=time(10),
                    hora_cierre=time(16),
                    activo=True
                ))

            db.flush()

            # 9. FECHAS DINÁMICAS PARA LAS PRUEBAS

            zona = ZoneInfo("America/Santiago")

            hoy = datetime.now(zona).date()

            lunes = hoy + timedelta(
                days=7 - hoy.weekday()
            )

            sabado = lunes + timedelta(days=5)

            def fecha_hora(fecha, hora):
                return datetime.combine(
                    fecha,
                    time(hora),
                    tzinfo=zona
                )

            # 10. BLOQUEOS

            db.add_all([

                BloqueoHorario(
                    id_establecimiento=id_est,
                    id_recurso=recursos["D"].id_recurso,
                    id_usuario=usuarios[0].id_usuario,
                    fecha_inicio=fecha_hora(lunes, 10),
                    fecha_termino=fecha_hora(lunes, 12),
                    motivo="Mantenimiento de prueba",
                    activo=True
                ),

                BloqueoHorario(
                    id_establecimiento=id_est,
                    id_recurso=None,
                    id_usuario=usuarios[0].id_usuario,
                    fecha_inicio=fecha_hora(sabado, 12),
                    fecha_termino=fecha_hora(sabado, 14),
                    motivo="Cierre general de prueba",
                    activo=True
                )

            ])

            # 11. RESERVAS DE PRUEBA

            servicio = servicios["estandar"]
            ahora = datetime.now(timezone.utc)

            datos_reservas = [
                ("A", 9, 10, "Confirmada", usuarios[3]),
                ("B", 10, 11, "Pendiente", usuarios[4]),
                ("C", 11, 12, "Cancelada", usuarios[3])
            ]

            for letra, inicio, termino, estado, usuario in datos_reservas:

                db.add(Reserva(
                    id_usuario=usuario.id_usuario,
                    id_establecimiento=id_est,
                    id_recurso=recursos[letra].id_recurso,
                    id_servicio=servicio.id_servicio,
                    fecha_inicio=fecha_hora(lunes, inicio),
                    fecha_termino=fecha_hora(lunes, termino),
                    cantidad_personas=2,
                    motivo="Reserva de prueba",
                    estado=estado,
                    precio=servicio.precio,
                    moneda="CLP",
                    fecha_confirmacion=(
                        ahora if estado == "Confirmada" else None
                    ),
                    fecha_cancelacion=(
                        ahora if estado == "Cancelada" else None
                    )
                ))

            db.commit()

            # 12. MOSTRAR RESULTADOS

            print("\nTURTLY LAB CREADO CORRECTAMENTE")
            print("ID establecimiento:", id_est)
            print("Fecha de prueba:", lunes)
            print("Sábado de prueba:", sabado)

            print("\nUSUARIOS")

            for usuario in usuarios:
                print(usuario.id_usuario, usuario.correo)

            print("\nRECURSOS")

            for recurso in recursos.values():
                print(recurso.id_recurso, recurso.nombre)

            print("\nSERVICIOS")

            for servicio in servicios.values():
                print(servicio.id_servicio, servicio.nombre)

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    crear_turtly_lab()