from services.expiracion_service import (
    calcular_fecha_expiracion,
    reserva_vencida,
    aplicar_expiracion,
    expirar_reservas_establecimiento
)
import secrets

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy.orm import joinedload
from services.auditoria_service import (
    registrar_evento,
    AccionAuditoria,
    EntidadAuditoria
)

from fastapi import HTTPException

from schemas.reserva_schema import ReservaEstadoActualizar

from schemas.reserva_schema import ReservaCancelar

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models.reserva_model import Reserva

from schemas.reserva_schema import ReservaCrear

from services.establecimiento_service import (
    obtener_establecimiento_publico
)

from services.configuracion_service import (
    obtener_configuracion
)

from services.servicio_service import obtener_servicio

from services.disponibilidad_service import (
    calcular_disponibilidad
)

from services.concurrencia_service import (
    bloquear_establecimiento
)


ESTADOS_ACTIVOS = ["Pendiente", "Confirmada"]


def contar_reservas_activas(
    db: Session,
    id_usuario: int,
    id_establecimiento: int
) -> int:

    consulta = select(func.count()).select_from(
        Reserva
    ).where(
        Reserva.id_usuario == id_usuario,
        Reserva.id_establecimiento == id_establecimiento,
        Reserva.estado.in_(ESTADOS_ACTIVOS),
        Reserva.fecha_termino > datetime.now(timezone.utc)
    )

    return db.scalar(consulta) or 0


def generar_codigo_acceso(db: Session) -> str:

    while True:

        codigo = secrets.token_hex(5).upper()

        existente = db.scalar(
            select(Reserva.id_reserva).where(
                Reserva.codigo_acceso == codigo
            )
        )

        if existente is None:
            return codigo


def crear_reserva(
    db: Session,
    id_establecimiento: int,
    id_usuario: int,
    datos: ReservaCrear
):

    try:

        # 1. BLOQUEO TRANSACCIONAL

        if not bloquear_establecimiento(
            db, id_establecimiento
        ):
            raise HTTPException(
                status_code=404,
                detail="Establecimiento no encontrado"
            )

        # 2. VALIDAR ESTABLECIMIENTO

        establecimiento = obtener_establecimiento_publico(
            db,
            id_establecimiento
        )

        if establecimiento is None:
            raise HTTPException(
                status_code=404,
                detail="Establecimiento no disponible"
            )

        # EXPIRAR RESERVAS VENCIDAS

        expirar_reservas_establecimiento(
            db,
            id_establecimiento
        )


        # 3. OBTENER CONFIGURACIÓN

        configuracion = obtener_configuracion(
            db,
            id_establecimiento
        )

        if configuracion is None:
            raise HTTPException(
                status_code=409,
                detail="Configuración no disponible"
            )

        # 4. VALIDAR SERVICIO

        servicio = obtener_servicio(
            db,
            id_establecimiento,
            datos.id_servicio
        )

        if servicio is None or not servicio.activo:
            raise HTTPException(
                status_code=404,
                detail="Servicio no disponible"
            )

        # 5. VALIDAR ACOMPAÑANTES

        if (
            datos.cantidad_personas > 1
            and not configuracion.permite_acompanantes
        ):
            raise HTTPException(
                status_code=422,
                detail="El establecimiento no permite acompañantes"
            )

        # 6. VALIDAR MOTIVO

        if configuracion.requiere_motivo:

            if not datos.motivo or not datos.motivo.strip():
                raise HTTPException(
                    status_code=422,
                    detail="Debes indicar el motivo de la reserva"
                )

        # 7. VALIDAR MODO DE ASIGNACIÓN

        if configuracion.modo_asignacion == "manual":

            if datos.id_recurso is None:
                raise HTTPException(
                    status_code=422,
                    detail="Debes seleccionar un recurso"
                )

        else:

            if datos.id_recurso is not None:
                raise HTTPException(
                    status_code=422,
                    detail="El recurso se asigna automáticamente"
                )

        # 8. VALIDAR ANTICIPACIÓN

        ahora = datetime.now(timezone.utc)

        inicio = datos.fecha_inicio.astimezone(
            timezone.utc
        )

        inicio_minimo = ahora + timedelta(
            minutes=configuracion.anticipacion_minima_minutos
        )

        inicio_maximo = ahora + timedelta(
            days=configuracion.anticipacion_maxima_dias
        )

        if inicio < inicio_minimo:
            raise HTTPException(
                status_code=422,
                detail="No se cumple la anticipación mínima"
            )

        if inicio > inicio_maximo:
            raise HTTPException(
                status_code=422,
                detail="Se supera la anticipación máxima"
            )

        # 9. VALIDAR LÍMITE DE RESERVAS

        limite = configuracion.max_reservas_activas

        if limite is not None:

            cantidad = contar_reservas_activas(
                db,
                id_usuario,
                id_establecimiento
            )

            if cantidad >= limite:
                raise HTTPException(
                    status_code=409,
                    detail="Alcanzaste el límite de reservas activas"
                )

        # 10. OBTENER FECHA LOCAL

        try:
            zona = ZoneInfo(
                establecimiento.zona_horaria
            )

        except ZoneInfoNotFoundError:
            raise HTTPException(
                status_code=409,
                detail="Zona horaria inválida"
            )

        fecha_local = inicio.astimezone(zona).date()

        # 11. COMPROBAR DISPONIBILIDAD

        horarios = calcular_disponibilidad(
            db,
            establecimiento,
            servicio,
            configuracion,
            fecha_local,
            datos.cantidad_personas,
            datos.id_recurso
        )

        horario = next(
            (
                h for h in horarios
                if h["fecha_inicio"].astimezone(
                    timezone.utc
                ) == inicio
            ),
            None
        )

        if horario is None or not horario["recursos"]:
            raise HTTPException(
                status_code=409,
                detail="El horario solicitado no está disponible"
            )

        # 12. ASIGNAR RECURSO

        recurso = min(
            horario["recursos"],
            key=lambda r: (
                r["capacidad"],
                r["id_recurso"]
            )
        )

        # 13. DETERMINAR ESTADO

        estado = (
            "Confirmada"
            if configuracion.confirmacion_automatica
            else "Pendiente"
        )

        # 14. GENERAR CÓDIGO DE ACCESO

        fecha_expiracion = (
            calcular_fecha_expiracion(ahora, inicio, configuracion.tiempo_confirmacion_minutos)
            if estado == "Pendiente" else None
        )

        codigo = None

        if (
            configuracion.requiere_codigo_acceso
            and estado == "Confirmada"
        ):
            codigo = generar_codigo_acceso(db)

        # 15. CREAR RESERVA

        reserva = Reserva(
            id_usuario=id_usuario,
            id_establecimiento=id_establecimiento,
            id_recurso=recurso["id_recurso"],
            id_servicio=servicio.id_servicio,

            fecha_inicio=inicio,

            fecha_termino=horario[
                "fecha_termino"
            ].astimezone(timezone.utc),

            cantidad_personas=datos.cantidad_personas,

            motivo=datos.motivo,
            observaciones=datos.observaciones,

            estado=estado,
            fecha_expiracion=fecha_expiracion,

            precio=servicio.precio,
            moneda=servicio.moneda,

            codigo_acceso=codigo,

            fecha_confirmacion=(
                ahora if estado == "Confirmada"
                else None
            )
        )

        db.add(reserva)
        
        db.flush()
        
        registrar_evento(
            db=db,
            accion=AccionAuditoria.RESERVA_CREADA,
            entidad=EntidadAuditoria.RESERVA,
            id_entidad=reserva.id_reserva,
            id_usuario=id_usuario,
            id_establecimiento=id_establecimiento,
            detalles={
                "estado_nuevo": reserva.estado,
                "id_recurso": reserva.id_recurso,
                "id_servicio": reserva.id_servicio
            }
        )
        
        db.commit()
        
        db.refresh(reserva)

        return reserva

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al registrar la reserva"
        )

    except Exception:

        db.rollback()
        raise
    
def obtener_reservas_usuario(
    db: Session,
    id_usuario: int,
    estado: str | None = None,
    solo_proximas: bool = False,
    id_establecimiento: int | None = None,
    limite: int = 20,
    desplazamiento: int = 0
):

    consulta = (
        select(Reserva)
        .options(
            joinedload(Reserva.establecimiento),
            joinedload(Reserva.recurso),
            joinedload(Reserva.servicio)
        )
        .where(
            Reserva.id_usuario == id_usuario
        )
    )

    if estado is not None:
        consulta = consulta.where(
            Reserva.estado == estado
        )

    if id_establecimiento is not None:
        consulta = consulta.where(
            Reserva.id_establecimiento == id_establecimiento
        )

    if solo_proximas:

        consulta = consulta.where(
            Reserva.estado.in_(ESTADOS_ACTIVOS),
            Reserva.fecha_inicio >= datetime.now(timezone.utc)
        )

        consulta = consulta.order_by(
            Reserva.fecha_inicio.asc(),
            Reserva.id_reserva.asc()
        )

    else:

        consulta = consulta.order_by(
            Reserva.fecha_inicio.desc(),
            Reserva.id_reserva.desc()
        )

    consulta = consulta.limit(limite).offset(desplazamiento)

    return db.scalars(consulta).all()

def obtener_reserva_usuario(
    db: Session,
    id_usuario: int,
    id_reserva: int
):

    consulta = (
        select(Reserva)
        .options(
            joinedload(Reserva.establecimiento),
            joinedload(Reserva.recurso),
            joinedload(Reserva.servicio)
        )
        .where(
            Reserva.id_reserva == id_reserva,
            Reserva.id_usuario == id_usuario
        )
    )

    return db.scalar(consulta)

def obtener_reserva_establecimiento(
    db: Session,
    id_establecimiento: int,
    id_reserva: int
):

    consulta = (
        select(Reserva)
        .options(
            joinedload(Reserva.usuario),
            joinedload(Reserva.establecimiento),
            joinedload(Reserva.recurso),
            joinedload(Reserva.servicio)
        )
        .where(
            Reserva.id_establecimiento == id_establecimiento,
            Reserva.id_reserva == id_reserva
        )
    )

    return db.scalar(consulta)

def obtener_resumen_reservas(
    db: Session,
    id_usuario: int
):

    consulta = (
        select(
            Reserva.estado,
            func.count(Reserva.id_reserva)
        )
        .where(
            Reserva.id_usuario == id_usuario
        )
        .group_by(Reserva.estado)
    )

    resultados = dict(db.execute(consulta).all())

    proximas = db.scalar(
        select(func.count(Reserva.id_reserva))
        .where(
            Reserva.id_usuario == id_usuario,
            Reserva.estado.in_(ESTADOS_ACTIVOS),
            Reserva.fecha_inicio >= datetime.now(timezone.utc)
        )
    ) or 0

    return {
        "total": sum(resultados.values()),
        "pendientes": resultados.get("Pendiente", 0),
        "confirmadas": resultados.get("Confirmada", 0),
        "canceladas": resultados.get("Cancelada", 0),
        "finalizadas": resultados.get("Finalizada", 0),
        "rechazadas": resultados.get("Rechazada", 0),
        "no_asistio": resultados.get("No asistió", 0),
        "expiradas": resultados.get("Expirada", 0),
        "proximas": proximas
    }
    
def aplicar_cancelacion(
    db: Session,
    reserva: Reserva,
    motivo: str | None,
    ahora: datetime,
    id_operador: int
):

    estado_anterior = reserva.estado

    reserva.estado = "Cancelada"

    reserva.fecha_cancelacion = ahora

    reserva.motivo_cancelacion = motivo

    reserva.codigo_acceso = None

    registrar_evento(
        db=db,
        accion=AccionAuditoria.RESERVA_CANCELADA,
        entidad=EntidadAuditoria.RESERVA,
        id_entidad=reserva.id_reserva,
        id_usuario=id_operador,
        id_establecimiento=reserva.id_establecimiento,
        detalles={
            "estado_anterior": estado_anterior,
            "estado_nuevo": "Cancelada",
            "id_usuario_afectado": reserva.id_usuario
        }
    )

    db.commit()

    db.refresh(reserva)

    return reserva

def cancelar_reserva_cliente(
    db: Session,
    id_usuario: int,
    id_reserva: int,
    datos: ReservaCancelar
):

    try:

        id_establecimiento = db.scalar(
            select(Reserva.id_establecimiento).where(
                Reserva.id_reserva == id_reserva,
                Reserva.id_usuario == id_usuario
            )
        )

        if id_establecimiento is None:
            raise HTTPException(
                status_code=404,
                detail="Reserva no encontrada"
            )

        bloquear_establecimiento(
            db,
            id_establecimiento
        )

        reserva = obtener_reserva_usuario(
            db,
            id_usuario,
            id_reserva
        )

        if reserva is None:
            raise HTTPException(
                status_code=404,
                detail="Reserva no encontrada"
            )

        db.refresh(reserva)
        if reserva.fecha_ingreso is not None:
            raise HTTPException(status_code=409, detail="La reserva ya tiene un ingreso registrado")

        if reserva.estado not in ESTADOS_ACTIVOS:
            raise HTTPException(
                status_code=409,
                detail="La reserva no se puede cancelar en su estado actual"
            )

        ahora = datetime.now(timezone.utc)
        if reserva_vencida(reserva, ahora):

            aplicar_expiracion(
                db,
                reserva,
                ahora
            )

            db.commit()

            raise HTTPException(
                status_code=409,
                detail="La reserva ha expirado"
            )

        if reserva.fecha_inicio <= ahora:
            raise HTTPException(
                status_code=409,
                detail="La reserva ya comenzó"
            )

        configuracion = obtener_configuracion(
            db,
            id_establecimiento
        )

        if configuracion is None:
            raise HTTPException(
                status_code=409,
                detail="Configuración no disponible"
            )

        if not configuracion.permite_cancelacion:
            raise HTTPException(
                status_code=409,
                detail="El establecimiento no permite cancelaciones"
            )

        limite = reserva.fecha_inicio - timedelta(
            hours=configuracion.horas_limite_cancelacion
        )

        if ahora > limite:
            raise HTTPException(
                status_code=409,
                detail="Se superó el plazo permitido para cancelar"
            )

        return aplicar_cancelacion(
            db,
            reserva,
            datos.motivo_cancelacion,
            ahora,
            id_operador=id_usuario
        )

    except Exception:
        db.rollback()
        raise
    
def cancelar_reserva_admin(
    db: Session,
    id_establecimiento: int,
    id_reserva: int,
    datos: ReservaCancelar,
    *,
    id_operador: int
):

    try:

        bloquear_establecimiento(
            db,
            id_establecimiento
        )

        reserva = obtener_reserva_establecimiento(
            db,
            id_establecimiento,
            id_reserva
        )

        if reserva is None:
            raise HTTPException(
                status_code=404,
                detail="Reserva no encontrada"
            )

        db.refresh(reserva)
        if reserva.fecha_ingreso is not None:
            raise HTTPException(status_code=409, detail="La reserva ya tiene un ingreso registrado")

        if reserva.estado not in ESTADOS_ACTIVOS:
            raise HTTPException(
                status_code=409,
                detail="La reserva no se puede cancelar en su estado actual"
            )

        ahora = datetime.now(timezone.utc)
        if reserva_vencida(reserva, ahora):

            aplicar_expiracion(
                db,
                reserva,
                ahora
            )
        
            db.commit()
        
            raise HTTPException(
                status_code=409,
                detail="La reserva ha expirado"
            )

        if reserva.fecha_inicio <= ahora:
            raise HTTPException(
                status_code=409,
                detail="La reserva ya comenzó"
            )

        if not datos.motivo_cancelacion:
            raise HTTPException(
                status_code=422,
                detail="Debes indicar el motivo de cancelación"
            )

        return aplicar_cancelacion(
            db,
            reserva,
            datos.motivo_cancelacion,
            ahora,
            id_operador=id_operador
            )

    except Exception:
        db.rollback()
        raise


def obtener_reservas_establecimiento(
    db: Session,
    id_establecimiento: int,
    zona_horaria: str,
    estado: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_recurso: int | None = None,
    id_servicio: int | None = None,
    solo_proximas: bool = False,
    limite: int = 20,
    desplazamiento: int = 0
):
    zona = ZoneInfo(zona_horaria)
    consulta = (
        select(Reserva)
        .options(
            joinedload(Reserva.usuario),
            joinedload(Reserva.establecimiento),
            joinedload(Reserva.recurso),
            joinedload(Reserva.servicio)
        )
        .where(Reserva.id_establecimiento == id_establecimiento)
    )
    if estado is not None:
        consulta = consulta.where(Reserva.estado == estado)
    if id_recurso is not None:
        consulta = consulta.where(Reserva.id_recurso == id_recurso)
    if id_servicio is not None:
        consulta = consulta.where(Reserva.id_servicio == id_servicio)
    if fecha_desde is not None:
        inicio = datetime.combine(fecha_desde, time.min, tzinfo=zona)
        consulta = consulta.where(Reserva.fecha_inicio >= inicio)
    if fecha_hasta is not None:
        termino = datetime.combine(fecha_hasta + timedelta(days=1), time.min, tzinfo=zona)
        consulta = consulta.where(Reserva.fecha_inicio < termino)
    if solo_proximas:
        consulta = consulta.where(
            Reserva.estado.in_(ESTADOS_ACTIVOS),
            Reserva.fecha_inicio >= datetime.now(timezone.utc)
        ).order_by(Reserva.fecha_inicio.asc(), Reserva.id_reserva.asc())
    else:
        consulta = consulta.order_by(Reserva.fecha_inicio.desc(), Reserva.id_reserva.desc())
    return db.scalars(consulta.limit(limite).offset(desplazamiento)).all()


def obtener_resumen_establecimiento(db: Session, id_establecimiento: int):
    consulta = (
        select(Reserva.estado, func.count(Reserva.id_reserva))
        .where(Reserva.id_establecimiento == id_establecimiento)
        .group_by(Reserva.estado)
    )
    resultados = dict(db.execute(consulta).all())
    proximas = db.scalar(
        select(func.count(Reserva.id_reserva)).where(
            Reserva.id_establecimiento == id_establecimiento,
            Reserva.estado.in_(ESTADOS_ACTIVOS),
            Reserva.fecha_inicio >= datetime.now(timezone.utc)
        )
    ) or 0
    return {
        "id_establecimiento": id_establecimiento,
        "total": sum(resultados.values()),
        "pendientes": resultados.get("Pendiente", 0),
        "confirmadas": resultados.get("Confirmada", 0),
        "canceladas": resultados.get("Cancelada", 0),
        "finalizadas": resultados.get("Finalizada", 0),
        "rechazadas": resultados.get("Rechazada", 0),
        "no_asistio": resultados.get("No asistió", 0),
        "expiradas": resultados.get("Expirada", 0),
        "proximas": proximas
    }
    
def actualizar_estado_reserva(
    db: Session,
    id_establecimiento: int,
    id_reserva: int,
    datos: ReservaEstadoActualizar,
    *,
    id_operador: int
):

    try:

        # 1. BLOQUEO TRANSACCIONAL

        if not bloquear_establecimiento(
            db,
            id_establecimiento
        ):
            raise HTTPException(
                status_code=404,
                detail="Establecimiento no encontrado"
            )

        # 2. OBTENER RESERVA

        reserva = db.scalar(
            select(Reserva)
            .where(
                Reserva.id_establecimiento == id_establecimiento,
                Reserva.id_reserva == id_reserva
            )
            .execution_options(populate_existing=True)
        )

        if reserva is None:
            raise HTTPException(
                status_code=404,
                detail="Reserva no encontrada"
            )

        db.refresh(reserva)
        if reserva.fecha_ingreso is not None and datos.estado == "No asistió":
            raise HTTPException(status_code=409, detail="La reserva ya tiene un ingreso registrado")

        ahora = datetime.now(timezone.utc)
        nuevo_estado = datos.estado
        estado_anterior = reserva.estado
        if reserva_vencida(reserva, ahora):

            aplicar_expiracion(
                db,
                reserva,
                ahora
            )

            db.commit()

            raise HTTPException(
                status_code=409,
                detail="El plazo de confirmación de la reserva ha expirado"
            )

        # 3. CONFIRMAR RESERVA

        if nuevo_estado == "Confirmada":

            if reserva.estado != "Pendiente":
                raise HTTPException(
                    status_code=409,
                    detail="Solo se pueden confirmar reservas pendientes"
                )

            if reserva.fecha_inicio <= ahora:
                raise HTTPException(
                    status_code=409,
                    detail="La reserva ya comenzó"
                )

            configuracion = obtener_configuracion(
                db,
                id_establecimiento
            )

            if configuracion is None:
                raise HTTPException(
                    status_code=409,
                    detail="Configuración no disponible"
                )

            reserva.fecha_confirmacion = ahora

            if configuracion.requiere_codigo_acceso:

                reserva.codigo_acceso = (
                    generar_codigo_acceso(db)
                )

            else:

                reserva.codigo_acceso = None

        # 4. RECHAZAR RESERVA

        elif nuevo_estado == "Rechazada":

            if reserva.estado != "Pendiente":
                raise HTTPException(
                    status_code=409,
                    detail="Solo se pueden rechazar reservas pendientes"
                )

            if reserva.fecha_inicio <= ahora:
                raise HTTPException(
                    status_code=409,
                    detail="La reserva ya comenzó"
                )

            reserva.codigo_acceso = None

        # 5. FINALIZAR RESERVA

        elif nuevo_estado == "Finalizada":

            if reserva.estado != "Confirmada":
                raise HTTPException(
                    status_code=409,
                    detail="Solo se pueden finalizar reservas confirmadas"
                )

            if reserva.fecha_termino > ahora:
                raise HTTPException(
                    status_code=409,
                    detail="La reserva aún no ha terminado"
                )

            reserva.codigo_acceso = None

        # 6. REGISTRAR INASISTENCIA

        elif nuevo_estado == "No asistió":

            if reserva.estado != "Confirmada":
                raise HTTPException(
                    status_code=409,
                    detail="La reserva debe estar confirmada"
                )

            if reserva.fecha_termino > ahora:
                raise HTTPException(
                    status_code=409,
                    detail="La reserva aún no ha terminado"
                )

            reserva.codigo_acceso = None

        # 7. ACTUALIZAR ESTADO

        reserva.estado = nuevo_estado
        acciones = {
            "Confirmada": AccionAuditoria.RESERVA_CONFIRMADA,
            "Rechazada": AccionAuditoria.RESERVA_RECHAZADA,
            "Finalizada": AccionAuditoria.RESERVA_FINALIZADA,
            "No asistió": AccionAuditoria.RESERVA_NO_ASISTIO
        }

        registrar_evento(
            db=db,
            accion=acciones[nuevo_estado],
            entidad=EntidadAuditoria.RESERVA,
            id_entidad=reserva.id_reserva,
            id_usuario=id_operador,
            id_establecimiento=id_establecimiento,
            detalles={
                "estado_anterior": estado_anterior,
                "estado_nuevo": nuevo_estado,
                "id_usuario_afectado": reserva.id_usuario
            }
        )

        db.commit()

        db.refresh(reserva)

        return reserva

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Conflicto al actualizar la reserva"
        )

    except Exception:

        db.rollback()
        raise
