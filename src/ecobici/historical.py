"""Descarga del histórico mensual de CityBikes."""

import argparse
from datetime import datetime
from pathlib import Path

from ecobici import http
from ecobici.config import load_settings

BASE_URL = "https://data.citybik.es/dumps/by-network"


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
