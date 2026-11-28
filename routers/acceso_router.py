from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database.conexion import obtener_db
from dependencies.permisos import requerir_roles
from models.membresia_model import Membresia
from schemas.acceso_schema import VerificarCodigoSolicitud, IngresoRespuesta
from services.verificacion_acceso_service import verificar_codigo

router = APIRouter(prefix='/establecimientos/{id_establecimiento}/reservas/admin', tags=['Acceso'])


from services.limite_acceso_service import limite_acceso

@router.post('/verificar-codigo', response_model=IngresoRespuesta)
def registrar_ingreso(id_establecimiento: int, datos: VerificarCodigoSolicitud,
                      membresia: Membresia = Depends(requerir_roles('propietario', 'administrador', 'trabajador')),
                      db: Session = Depends(obtener_db)):
    limite_acceso.consumir(membresia.id_usuario)
    return verificar_codigo(db, id_establecimiento, membresia.id_usuario, datos.codigo_acceso)
