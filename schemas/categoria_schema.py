from pydantic import BaseModel, ConfigDict


class CategoriaRespuesta(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id_categoria: int
    nombre: str
    descripcion: str | None