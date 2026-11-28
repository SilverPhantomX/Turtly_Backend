from services.auditoria_service import (
    registrar_evento, AccionAuditoria, EntidadAuditoria
)

from fastapi import HTTPException
from services.concurrencia_service import bloquear_establecimiento

from sqlalchemy.orm import Session

from models.establecimiento_model import Establecimiento
from models.membresia_model import Membresia
from models.configuracion_model import ConfiguracionEstablecimiento

from schemas.establecimiento_schema import EstablecimientoCrear
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from models.categoria_model import Categoria

from schemas.establecimiento_schema import EstablecimientoActualizar

from sqlalchemy import extract

from models.recurso_model import Recurso
from models.servicio_model import Servicio
from models.recurso_servicio_model import RecursoServicio
from models.horario_model import HorarioRecurso


def crear_establecimiento(
    db: Session,
    datos: EstablecimientoCrear,
    id_usuario: int
):

    try:
        establecimiento = Establecimiento(
            **datos.model_dump(),
            activo=True,
            publicado=False
        )

        db.add(establecimiento)
        db.flush()

        membresia = Membresia(
            id_usuario=id_usuario,
            id_establecimiento=establecimiento.id_establecimiento,
            rol="propietario",
            activo=True
        )

        configuracion = ConfiguracionEstablecimiento(
            id_establecimiento=establecimiento.id_establecimiento
        )

        db.add(membresia)
        db.add(configuracion)

        registrar_evento(
            db=db,
            accion=AccionAuditoria.ESTABLECIMIENTO_CREADO,
            entidad=EntidadAuditoria.ESTABLECIMIENTO,
            id_entidad=establecimiento.id_establecimiento,
            id_usuario=id_usuario,
            id_establecimiento=establecimiento.id_establecimiento,
        )
        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(establecimiento)

    return establecimiento

def obtener_establecimientos(
    db: Session,
    id_categoria: int | None = None,
    nombre: str | None = None,
    ciudad: str | None = None,
    limite: int = 20,
    desplazamiento: int = 0
):

    consulta = (
        select(Establecimiento)
        .join(Establecimiento.categoria)
        .options(joinedload(Establecimiento.categoria))
        .where(
            Establecimiento.activo.is_(True),
            Establecimiento.publicado.is_(True),
            Categoria.activo.is_(True)
        )
    )

    if id_categoria is not None:
        consulta = consulta.where(
            Establecimiento.id_categoria == id_categoria
        )

    if nombre:
        consulta = consulta.where(
            Establecimiento.nombre.icontains(
                nombre.strip(), autoescape=True
            )
        )

    if ciudad:
        consulta = consulta.where(
            Establecimiento.ciudad.icontains(
                ciudad.strip(), autoescape=True
            )
        )

    consulta = (
        consulta
        .order_by(
            Establecimiento.nombre,
            Establecimiento.id_establecimiento
        )
        .limit(limite)
        .offset(desplazamiento)
    )

    return db.scalars(consulta).all()

def obtener_establecimiento_publico(
    db: Session,
    id_establecimiento: int
):

    consulta = (
        select(Establecimiento)
        .join(Establecimiento.categoria)
        .options(joinedload(Establecimiento.categoria))
        .where(
            Establecimiento.id_establecimiento == id_establecimiento,
            Establecimiento.activo.is_(True),
            Establecimiento.publicado.is_(True),
            Categoria.activo.is_(True)
        )
    )

    return db.scalar(consulta)

def obtener_establecimiento_privado(
    db: Session,
    id_establecimiento: int
):

    consulta = (
        select(Establecimiento)
        .options(joinedload(Establecimiento.categoria))
        .where(
            Establecimiento.id_establecimiento == id_establecimiento,
            Establecimiento.activo.is_(True)
        )
    )

    return db.scalar(consulta)


def actualizar_establecimiento(db: Session, establecimiento: Establecimiento, datos: EstablecimientoActualizar, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, establecimiento.id_establecimiento)
        db.refresh(establecimiento)
        cambios = datos.model_dump(exclude_unset=True)
        if "zona_horaria" in cambios and cambios["zona_horaria"] != establecimiento.zona_horaria:
            from datetime import datetime, timezone
            from models.reserva_model import Reserva
            if db.scalar(select(Reserva.id_reserva).where(Reserva.id_establecimiento == establecimiento.id_establecimiento, Reserva.estado.in_(["Pendiente", "Confirmada"]), Reserva.fecha_termino > datetime.now(timezone.utc)).limit(1)) is not None:
                raise HTTPException(409, "No se puede cambiar la zona horaria con reservas activas")
        hubo_cambios = any(getattr(establecimiento, campo) != valor for campo, valor in cambios.items())
        for campo, valor in cambios.items():
            setattr(establecimiento, campo, valor)
        revisar_publicacion(db, establecimiento.id_establecimiento, id_operador=id_operador)
        if hubo_cambios:
            registrar_evento(
                db=db,
                accion=AccionAuditoria.ESTABLECIMIENTO_MODIFICADO,
                entidad=EntidadAuditoria.ESTABLECIMIENTO,
                id_entidad=establecimiento.id_establecimiento,
                id_usuario=id_operador,
                id_establecimiento=establecimiento.id_establecimiento,
            )
        db.commit()
        db.refresh(establecimiento)
        return establecimiento
    except Exception:
        db.rollback()
        raise

def verificar_requisitos_publicacion(
    db: Session,
    establecimiento: Establecimiento
):

    id_establecimiento = establecimiento.id_establecimiento

    categoria_activa = establecimiento.categoria.activo

    tiene_configuracion = db.get(
        ConfiguracionEstablecimiento,
        id_establecimiento
    ) is not None

    tiene_recursos = db.scalar(
        select(Recurso.id_recurso).where(
            Recurso.id_establecimiento == id_establecimiento,
            Recurso.activo.is_(True)
        ).limit(1)
    ) is not None

    tiene_servicios = db.scalar(
        select(Servicio.id_servicio).where(
            Servicio.id_establecimiento == id_establecimiento,
            Servicio.activo.is_(True)
        ).limit(1)
    ) is not None

    consulta_asociaciones = (
        select(RecursoServicio.id_recurso)
        .join(RecursoServicio.recurso)
        .join(RecursoServicio.servicio)
        .where(
            RecursoServicio.id_establecimiento == id_establecimiento,
            RecursoServicio.activo.is_(True),
            Recurso.activo.is_(True),
            Servicio.activo.is_(True)
        )
    )

    tiene_asociaciones = db.scalar(
        consulta_asociaciones.limit(1)
    ) is not None

    tiene_horarios = db.scalar(
        select(HorarioRecurso.id_horario)
        .join(HorarioRecurso.recurso)
        .where(
            Recurso.id_establecimiento == id_establecimiento,
            Recurso.activo.is_(True),
            HorarioRecurso.activo.is_(True)
        ).limit(1)
    ) is not None

    duracion_horario = extract(
        "epoch",
        HorarioRecurso.hora_cierre -
        HorarioRecurso.hora_apertura
    ) / 60

    tiene_combinacion_reservable = db.scalar(
        consulta_asociaciones
        .join(
            HorarioRecurso,
            HorarioRecurso.id_recurso == Recurso.id_recurso
        )
        .where(
            HorarioRecurso.activo.is_(True),
            duracion_horario >= Servicio.duracion_minutos
        )
        .limit(1)
    ) is not None

    requisitos = {
        "El establecimiento debe estar activo": establecimiento.activo,
        "La categoría debe estar activa": categoria_activa,
        "Debes configurar las reglas de reserva": tiene_configuracion,
        "Debes crear al menos un recurso activo": tiene_recursos,
        "Debes crear al menos un servicio activo": tiene_servicios,
        "Debes asociar recursos y servicios": tiene_asociaciones,
        "Debes configurar los horarios": tiene_horarios,
        "Debe existir una combinación reservable": tiene_combinacion_reservable
    }

    pendientes = [
        mensaje
        for mensaje, cumplido in requisitos.items()
        if not cumplido
    ]

    return {
        "id_establecimiento": id_establecimiento,
        "puede_publicar": not pendientes,
        "publicado": establecimiento.publicado,
        "categoria_activa": categoria_activa,
        "tiene_configuracion": tiene_configuracion,
        "tiene_recursos": tiene_recursos,
        "tiene_servicios": tiene_servicios,
        "tiene_asociaciones": tiene_asociaciones,
        "tiene_horarios": tiene_horarios,
        "tiene_combinacion_reservable": tiene_combinacion_reservable,
        "requisitos_pendientes": pendientes
    }
    
def cambiar_publicacion(db: Session, establecimiento: Establecimiento, publicado: bool, *, id_operador: int):
    try:
        bloquear_establecimiento_activo(db, establecimiento.id_establecimiento)
        db.refresh(establecimiento)
        if publicado:
            requisitos = verificar_requisitos_publicacion(db, establecimiento)
            if not requisitos["puede_publicar"]:
                raise HTTPException(409, detail={"mensaje": "No cumple los requisitos de publicación", "requisitos_pendientes": requisitos["requisitos_pendientes"]})
        publicado_anterior = establecimiento.publicado
        establecimiento.publicado = publicado
        if publicado_anterior != publicado:
            accion = (AccionAuditoria.ESTABLECIMIENTO_PUBLICADO if publicado
                      else AccionAuditoria.ESTABLECIMIENTO_DESPUBLICADO)
            registrar_evento(
                db=db,
                accion=accion,
                entidad=EntidadAuditoria.ESTABLECIMIENTO,
                id_entidad=establecimiento.id_establecimiento,
                id_usuario=id_operador,
                id_establecimiento=establecimiento.id_establecimiento,
                detalles={"publicado_anterior": publicado_anterior, "publicado_nuevo": publicado},
            )
        db.commit()
        db.refresh(establecimiento)
        return establecimiento
    except Exception:
        db.rollback()
        raise


def bloquear_establecimiento_activo(db: Session, id_establecimiento: int):
    """Bloquear antes de validar o modificar. No confirma la transacción."""
    if not bloquear_establecimiento(db, id_establecimiento):
        raise HTTPException(404, "Establecimiento no encontrado")
    establecimiento = db.get(Establecimiento, id_establecimiento, populate_existing=True)
    if not establecimiento.activo:
        raise HTTPException(409, "El establecimiento está inactivo")
    return establecimiento


def revisar_publicacion(db: Session, id_establecimiento: int, *, id_operador: int | None = None):
    """Revisar cambios pendientes dentro de la misma transacción."""
    db.flush()
    establecimiento = db.get(Establecimiento, id_establecimiento)
    if establecimiento is None or not establecimiento.publicado:
        return
    db.expire(establecimiento, ["categoria"])
    if not verificar_requisitos_publicacion(db, establecimiento)["puede_publicar"]:
        establecimiento.publicado = False
        registrar_evento(
            db=db,
            accion=AccionAuditoria.ESTABLECIMIENTO_DESPUBLICADO,
            entidad=EntidadAuditoria.ESTABLECIMIENTO,
            id_entidad=establecimiento.id_establecimiento,
            id_usuario=id_operador,
            id_establecimiento=establecimiento.id_establecimiento,
            detalles={"publicado_anterior": True, "publicado_nuevo": False},
        )
