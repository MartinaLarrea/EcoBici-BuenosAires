"""Extracción del estado actual de las estaciones desde CityBikes."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ecobici import http
from ecobici.config import load_settings

API_URL = "https://api.citybik.es/v2/networks/{network}"


def fetch_network(network: str, timeout: int = 30) -> dict:
    """Pide a la API el estado actual de una red de bicicletas."""
    return http.get(API_URL.format(network=network), timeout=timeout).json()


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


def save_parquet(
    df: pd.DataFrame,
    data_dir: Path,
    extracted_at: datetime,
    run_time: datetime | None = None,
) -> Path:
    """Guarda la foto cruda en una carpeta por día.

    El nombre sale de `run_time` (la hora del intervalo que está procesando
    Airflow) y, si no se pasa, de `extracted_at`. Así reintentar un mismo
    intervalo pisa el mismo archivo en vez de crear otro.
    """
    label = run_time or extracted_at
    folder = data_dir / "raw" / "citybikes" / f"date={label:%Y-%m-%d}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"stations_{label:%Y%m%dT%H%M%SZ}.parquet"
    df.to_parquet(path, index=False)
    return path


def extract_snapshot(
    network: str, data_dir: Path, run_time: datetime | None = None
) -> Path:
    """Pide el estado actual de la red y lo guarda. Devuelve la ruta del archivo."""
    extracted_at = datetime.now(UTC)
    payload = fetch_network(network)
    df = stations_to_dataframe(payload, extracted_at)
    return save_parquet(df, data_dir, extracted_at, run_time)


def main() -> None:
    """Extrae una foto de la red y la guarda."""
    settings = load_settings()
    path = extract_snapshot(settings.network, settings.data_dir)
    df = pd.read_parquet(path)
    print(f"{len(df)} estaciones guardadas en {path}")
    print(f"Dato más reciente de la API: {df['timestamp'].max()}")


if __name__ == "__main__":
    main()
