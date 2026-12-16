"""Carga de los archivos Parquet a las tablas raw de Postgres.

Cada carga es idempotente: antes de insertar se borran las filas de la misma
partición (el mismo archivo, o las mismas horas en el caso del clima), así que
repetirla deja el mismo resultado y no duplica.
"""

import argparse
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import Table, delete, func, select
from sqlalchemy.engine import Engine

from ecobici import db
from ecobici.config import load_settings

CHUNK_SIZE = 10_000


def replace_partition(
    engine: Engine, table: Table, df: pd.DataFrame, partition_col: str
) -> int:
    """Reemplaza en una sola transacción las filas de `table` que comparten la
    partición con `df` y devuelve cuántas filas se insertaron."""
    values = df[partition_col].drop_duplicates().tolist()
    with engine.begin() as conn:
        conn.execute(delete(table).where(table.c[partition_col].in_(values)))
        df.to_sql(
            table.name,
            conn,
            schema=table.schema,
            if_exists="append",
            index=False,
            chunksize=CHUNK_SIZE,
        )
    return len(df)


def is_loaded(engine: Engine, table: Table, source_file: str) -> bool:
    """Dice si ya hay filas cargadas de ese archivo."""
    query = (
        select(table.c.source_file).where(table.c.source_file == source_file).limit(1)
    )
    with engine.connect() as conn:
        return conn.execute(query).first() is not None


def _read(path: Path, table: Table) -> pd.DataFrame:
    """Lee un archivo y verifica que tenga las columnas de la tabla destino."""
    df = pd.read_parquet(path)
    expected = set(table.c.keys()) - {"source_file", "loaded_at"}
    if set(df.columns) != expected:
        raise ValueError(
            f"{path.name} no tiene las columnas de {table.name}. "
            f"Sobran: {sorted(set(df.columns) - expected)}. "
            f"Faltan: {sorted(expected - set(df.columns))}. "
            "Si es un archivo viejo de otra versión, borralo y volvé a extraer."
        )
    df["source_file"] = path.name
    return df


def load_historical_file(engine: Engine, path: Path, skip_loaded: bool = False) -> int:
    """Carga un archivo mensual del histórico.

    Con `skip_loaded` no hace nada si el archivo ya está cargado: sirve para no
    repetir una carga de varios minutos en cada corrida.
    """
    table = db.station_status_historical
    if skip_loaded and is_loaded(engine, table, path.name):
        return 0
    return replace_partition(engine, table, _read(path, table), "source_file")


def load_api_snapshot(engine: Engine, path: Path) -> int:
    """Carga una foto de la API."""
    table = db.station_status_api
    return replace_partition(engine, table, _read(path, table), "source_file")


def load_weather_file(engine: Engine, path: Path) -> int:
    """Carga un archivo de clima. Si las horas ya existían, quedan las nuevas."""
    table = db.weather_hourly
    return replace_partition(engine, table, _read(path, table), "time")


def historical_pending(
    engine: Engine, data_dir: Path, history_start: date
) -> list[str]:
    """Lista lo que le falta cargar al histórico; vacía si ya está todo.

    Lo usa el DAG de tiempo real para esperar al histórico: sin él, dbt armaría
    las tablas finales con una sola hora de datos y sin clima.
    """
    files = sorted(p.name for p in (data_dir / "historical").glob("*.parquet"))
    hist, weather = db.station_status_historical, db.weather_hourly
    with engine.connect() as conn:
        loaded: set[str] = set(
            conn.execute(select(hist.c.source_file).distinct()).scalars()
        )
        first_weather = conn.execute(select(func.min(weather.c.time))).scalar()

    pending = [f"{name} sin cargar" for name in files if name not in loaded]
    if not files:
        pending.append("todavía no se descargó ningún archivo mensual")
    if first_weather is None or first_weather > f"{history_start.isoformat()}T00:00":
        pending.append(f"falta el clima desde {history_start.isoformat()}")
    return pending


def _files(data_dir: Path) -> Iterator[tuple[str, Path]]:
    for path in sorted((data_dir / "historical").glob("*.parquet")):
        yield "historical", path
    for path in sorted((data_dir / "raw" / "citybikes").glob("date=*/*.parquet")):
        yield "api", path
    for path in sorted((data_dir / "raw" / "open-meteo").glob("*.parquet")):
        yield "weather", path


def load_all(engine: Engine, data_dir: Path) -> int:
    """Carga todos los archivos que haya en `data_dir`."""
    loaders = {
        "historical": load_historical_file,
        "api": load_api_snapshot,
        "weather": load_weather_file,
    }
    total = 0
    for kind, path in _files(data_dir):
        rows = loaders[kind](engine, path)
        print(f"{rows} filas de {path.name} -> {kind}")
        total += rows
    return total


def main() -> None:
    """Crea las tablas raw si hace falta y carga todos los archivos de data/."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.parse_args()
    settings = load_settings()
    engine = db.default_engine()
    db.create_raw_tables(engine)
    total = load_all(engine, settings.data_dir)
    print(f"Listo: {total} filas cargadas")


if __name__ == "__main__":
    main()
