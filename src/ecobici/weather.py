"""Extracción del clima por hora desde Open-Meteo para un rango de fechas."""

import argparse
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd

from ecobici import http
from ecobici.config import load_settings

API_URL = "https://archive-api.open-meteo.com/v1/archive"
# Centro de la red EcoBici según CityBikes.
LATITUDE = -34.630665
LONGITUDE = -58.41156
VARIABLES = "temperature_2m,precipitation,wind_speed_10m"
# El archivo de Open-Meteo tarda unos 5 días en tener datos definitivos.
LAG_DAYS = 5
# Cada corrida vuelve a pedir unos días, así se completan huecos de corridas anteriores.
WINDOW_DAYS = 3


def fetch_weather(start: date, end: date) -> dict:
    """Pide el clima por hora entre dos fechas, incluidas, en horario UTC."""
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": VARIABLES,
        "timezone": "GMT",
    }
    return http.get(API_URL, params=params).json()


def weather_to_dataframe(payload: dict, extracted_at: datetime) -> pd.DataFrame:
    """Arma una fila por hora con los nombres y valores originales."""
    df = pd.DataFrame(payload["hourly"])
    if df.empty:
        raise ValueError("Open-Meteo no devolvió datos")
    df["extracted_at"] = pd.Timestamp(extracted_at)
    return df


def recent_window(run_end: datetime) -> tuple[date, date]:
    """Rango de fechas que le toca pedir a una corrida que termina en `run_end`."""
    end = run_end.date() - timedelta(days=LAG_DAYS)
    return end - timedelta(days=WINDOW_DAYS - 1), end


def extract_weather(start: date, end: date, data_dir: Path) -> Path:
    """Pide el clima del rango y lo guarda. Devuelve la ruta del archivo."""
    payload = fetch_weather(start, end)
    df = weather_to_dataframe(payload, datetime.now(UTC))
    return save_weather(df, data_dir, start, end)


def save_weather(df: pd.DataFrame, data_dir: Path, start: date, end: date) -> Path:
    """Guarda un archivo por rango. Repetir el rango reemplaza el archivo."""
    folder = data_dir / "raw" / "open-meteo"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"weather_{start:%Y%m%d}_{end:%Y%m%d}.parquet"
    df.to_parquet(path, index=False)
    return path


def main() -> None:
    """Descarga el clima del rango pasado por línea de comandos."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("start", type=date.fromisoformat, help="AAAA-MM-DD")
    parser.add_argument("end", type=date.fromisoformat, help="AAAA-MM-DD")
    args = parser.parse_args()

    path = extract_weather(args.start, args.end, load_settings().data_dir)
    print(f"{len(pd.read_parquet(path))} horas guardadas en {path}")


if __name__ == "__main__":
    main()
