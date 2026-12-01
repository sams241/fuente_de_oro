"""Configuración de la aplicación, leída de variables de entorno o del archivo .env."""
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Fuente de Oro - API de inventarios"
    app_version: str = "0.1.0"
    app_env: Literal["development", "production"] = "development"

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str
    db_password: SecretStr  # obligatoria: sin ella la aplicación no arranca
    db_name: str = "fuente_de_oro"

    cors_origins: str = "http://localhost:5173"

    @property
    def database_url(self) -> URL:
        # URL.create escapa caracteres especiales de la contraseña.
        return URL.create(
            drivername="mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
