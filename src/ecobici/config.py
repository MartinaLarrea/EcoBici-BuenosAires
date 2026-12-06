"""Configuración del pipeline, leída de variables de entorno o del archivo .env."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


@dataclass(frozen=True)
class Settings:
    """Parámetros que cambian según el entorno."""

    network: str
    data_dir: Path
    warehouse_url: str | None


def _warehouse_url() -> str | None:
    """Arma la URL de Postgres, o devuelve None si faltan usuario o contraseña.

    No hay usuario ni contraseña por defecto para no dejar credenciales en el repo.
    """
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    if not user or not password:
        return None
    url = URL.create(
        "postgresql+psycopg",
        username=user,
        password=password,
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "ecobici"),
    )
    return url.render_as_string(hide_password=False)


def load_settings(env_file: Path | None = Path(".env")) -> Settings:
    """Lee el archivo .env (si existe) y las variables de entorno.

    Una variable ya definida en el entorno tiene prioridad sobre el archivo.
    """
    if env_file is not None and env_file.exists():
        load_dotenv(env_file, override=False)
    return Settings(
        network=os.getenv("CITYBIKES_NETWORK", "ecobici-buenos-aires"),
        data_dir=Path(os.getenv("DATA_DIR", "data")),
        warehouse_url=_warehouse_url(),
    )
