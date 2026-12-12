"""Conexión a Postgres y definición de las tablas de la capa raw.

La capa raw guarda los datos como llegan, con los mismos nombres de columna que
el origen. Solo se suman dos columnas de control: `source_file` (de qué archivo
vino la fila) y `loaded_at` (cuándo se cargó). La limpieza se hace después, en dbt.
"""

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    MetaData,
    Table,
    Text,
    create_engine,
    func,
    text,
)
from sqlalchemy.engine import Engine

from ecobici.config import load_settings

RAW_SCHEMA = "raw"

metadata = MetaData(schema=RAW_SCHEMA)


def _control_columns() -> list[Column]:
    return [
        Column("source_file", Text, nullable=False),
        Column("loaded_at", DateTime(timezone=True), server_default=func.now()),
    ]


# Archivos mensuales de CityBikes (un registro por cambio de estado).
station_status_historical = Table(
    "station_status_historical",
    metadata,
    Column("tag", Text),
    Column("id", Text),
    Column("nuid", Text),
    Column("name", Text),
    Column("latitude", Float),
    Column("longitude", Float),
    Column("bikes", Integer),
    Column("free", Integer),
    Column("extra", Text),
    Column("timestamp", DateTime),
    *_control_columns(),
)

# Fotos de la API de CityBikes (una fila por estación en cada extracción).
station_status_api = Table(
    "station_status_api",
    metadata,
    Column("id", Text),
    Column("name", Text),
    Column("latitude", Float),
    Column("longitude", Float),
    Column("timestamp", Text),
    Column("free_bikes", Integer),
    Column("empty_slots", Integer),
    Column("extra", Text),
    Column("extracted_at", DateTime(timezone=True)),
    *_control_columns(),
)

# Clima por hora de Open-Meteo. `time` queda como texto, tal cual viene.
weather_hourly = Table(
    "weather_hourly",
    metadata,
    Column("time", Text),
    Column("temperature_2m", Float),
    Column("precipitation", Float),
    Column("wind_speed_10m", Float),
    Column("extracted_at", DateTime(timezone=True)),
    *_control_columns(),
)


def get_engine(url: str | None) -> Engine:
    """Crea la conexión. Falla con un mensaje claro si faltan las credenciales."""
    if url is None:
        raise RuntimeError(
            "Faltan POSTGRES_USER y POSTGRES_PASSWORD. Completalos en el archivo .env"
        )
    return create_engine(url)


def create_raw_tables(engine: Engine) -> None:
    """Crea el esquema y las tablas raw si todavía no existen."""
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA}"))
    metadata.create_all(engine)


def default_engine() -> Engine:
    """Conexión armada con las variables de entorno (o el archivo .env)."""
    return get_engine(load_settings().warehouse_url)
