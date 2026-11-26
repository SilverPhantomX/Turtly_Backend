from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.conexion import obtener_db
from schemas.categoria_schema import CategoriaRespuesta
from services.categoria_service import (
    obtener_categorias,
    obtener_categoria
)


router = APIRouter(
    prefix="/categorias",
    tags=["Categorías"]
)


@router.get(
    "",
    response_model=list[CategoriaRespuesta]
)
def listar_categorias(
    db: Session = Depends(obtener_db)
):
    return obtener_categorias(db)


@router.get(
    "/{id_categoria}",
    response_model=CategoriaRespuesta
)
def consultar_categoria(
    id_categoria: int,
    db: Session = Depends(obtener_db)
):

    categoria = obtener_categoria(db, id_categoria)

    if categoria is None:
        raise HTTPException(
            status_code=404,
            detail="Categoría no encontrada"
        )

    return categoria