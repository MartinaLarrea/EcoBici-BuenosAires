"""Descarga del histórico mensual de CityBikes."""

import argparse
from datetime import date, datetime
from pathlib import Path

import requests

from ecobici import http
from ecobici.config import load_settings

BASE_URL = "https://data.citybik.es/dumps/by-network"
# Primer mes del histórico: lo usan el DAG histórico y la espera del de tiempo real.
HISTORY_START = date(2026, 1, 1)


def download_month(year: int, month: int, network: str, data_dir: Path) -> Path:
    """Baja el archivo de un mes. Si ya está descargado, no hace nada."""
    name = f"{year}{month:02d}-{network}-stats.parquet"
    path = data_dir / "historical" / name
    if path.exists():
        print(f"Ya existe {path}")
        return path

    response = http.get(f"{BASE_URL}/{year}/{name}", timeout=120)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Se escribe aparte y se renombra: una descarga cortada no queda como completa.
    partial = path.with_name(f"{name}.part")
    partial.write_bytes(response.content)
    partial.replace(path)
    print(f"Descargado {path}")
    return path


def download_available(
    first: date, until: date, network: str, data_dir: Path
) -> list[Path]:
    """Baja los meses desde `first` hasta el mes anterior a `until`.

    Los archivos salen con unas dos semanas de atraso: un mes que todavía no
    está publicado (404) se saltea y se intenta de nuevo en la próxima corrida.
    """
    paths = []
    year, month = first.year, first.month
    while (year, month) < (until.year, until.month):
        try:
            paths.append(download_month(year, month, network, data_dir))
        except requests.HTTPError as error:
            if error.response is None or error.response.status_code != 404:
                raise
            print(f"{year}-{month:02d} todavía no está publicado")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return paths


def main() -> None:
    """Descarga uno o más meses, por ejemplo: 2026-09 2026-10."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("months", nargs="+", help="AAAA-MM")
    args = parser.parse_args()

    settings = load_settings()
    for text in args.months:
        month = datetime.strptime(text, "%Y-%m")
        download_month(month.year, month.month, settings.network, settings.data_dir)


if __name__ == "__main__":
    main()
