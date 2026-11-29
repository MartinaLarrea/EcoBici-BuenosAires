"""Configuración del pipeline, leída de variables de entorno."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Parámetros que cambian según el entorno."""

    network: str
    data_dir: Path


def load_settings() -> Settings:
    """Lee las variables de entorno y aplica valores por defecto."""
    return Settings(
        network=os.getenv("CITYBIKES_NETWORK", "ecobici-buenos-aires"),
        data_dir=Path(os.getenv("DATA_DIR", "data")),
    )
