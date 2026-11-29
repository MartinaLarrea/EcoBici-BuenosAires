"""Extracción del estado actual de las estaciones desde CityBikes."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

from ecobici.config import load_settings

API_URL = "https://api.citybik.es/v2/networks/{network}"


def fetch_network(network: str, timeout: int = 30) -> dict:
    """Pide a la API el estado actual de una red de bicicletas."""
    response = requests.get(API_URL.format(network=network), timeout=timeout)
    response.raise_for_status()
    return response.json()


def stations_to_dataframe(payload: dict, extracted_at: datetime) -> pd.DataFrame:
    """Arma una fila por estación sin limpiar ni descartar campos.

    Se mantienen los nombres y valores originales de la API. `extra` se guarda
    como texto JSON, igual que en el histórico. La limpieza se hace después.
    """
    stations = payload["network"]["stations"]
    if not stations:
        raise ValueError("La API no devolvió estaciones")

    rows = [
        {**station, "extra": json.dumps(station.get("extra", {}), ensure_ascii=False)}
        for station in stations
    ]
    df = pd.DataFrame(rows)
    df["extracted_at"] = pd.Timestamp(extracted_at)
    return df


def save_parquet(df: pd.DataFrame, data_dir: Path, extracted_at: datetime) -> Path:
    """Guarda la foto cruda en una carpeta por día."""
    folder = data_dir / "raw" / "citybikes" / f"date={extracted_at:%Y-%m-%d}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"stations_{extracted_at:%Y%m%dT%H%M%SZ}.parquet"
    df.to_parquet(path, index=False)
    return path


def main() -> None:
    """Extrae una foto de la red y la guarda."""
    settings = load_settings()
    extracted_at = datetime.now(UTC)
    payload = fetch_network(settings.network)
    df = stations_to_dataframe(payload, extracted_at)
    path = save_parquet(df, settings.data_dir, extracted_at)
    print(f"{len(df)} estaciones guardadas en {path}")
    print(f"Dato más reciente de la API: {df['timestamp'].max()}")


if __name__ == "__main__":
    main()
