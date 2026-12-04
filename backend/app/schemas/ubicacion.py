from pydantic import BaseModel, ConfigDict


class UbicacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
