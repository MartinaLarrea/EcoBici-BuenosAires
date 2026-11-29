"""Extracción del estado actual de las estaciones desde CityBikes."""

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
    """Convierte la respuesta de la API en una fila por estación."""
    stations = payload["network"]["stations"]
    if not stations:
        raise ValueError("La API no devolvió estaciones")

    rows = []
    for station in stations:
        extra = station.get("extra", {})
        rows.append(
            {
                "station_id": station["id"],
                "station_uid": extra.get("uid"),
                "name": station["name"],
                "address": extra.get("address"),
                "latitude": station["latitude"],
                "longitude": station["longitude"],
                "capacity": extra.get("slots"),
                "free_bikes": station["free_bikes"],
                "empty_slots": station["empty_slots"],
                "is_renting": extra.get("renting"),
                "is_returning": extra.get("returning"),
                "api_timestamp": station["timestamp"],
                "last_updated": extra.get("last_updated"),
            }
        )

    df = pd.DataFrame(rows)
    # La API manda "+00:00Z": dos marcas de zona horaria juntas.
    df["api_timestamp"] = pd.to_datetime(
        df["api_timestamp"].str.removesuffix("Z"), utc=True, format="ISO8601"
    )
    # last_updated llega sin zona horaria; se interpreta como UTC.
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True, format="ISO8601")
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
    print(f"Dato más reciente de la API: {df['last_updated'].max()}")


if __name__ == "__main__":
    main()
