from pydantic import BaseModel


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos de vigencia


class UsuarioOut(BaseModel):
    id: int
    nombre_usuario: str
