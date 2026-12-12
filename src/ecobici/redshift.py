"""Carga final: copia las tablas de marts de Postgres a Redshift.

dbt construye el modelo en Postgres. Este módulo sube a Redshift la capa que
se consulta para responder la pregunta del proyecto: la tabla agregada y las
dimensiones. El hecho (1,6 millones de filas) se queda en Postgres: subirlo
con INSERT sería lento, y lo correcto es un COPY desde S3.

Cada tabla se reemplaza completa dentro de una transacción (DROP + CREATE +
INSERT), así repetir la carga no duplica filas y, si algo falla, la tabla
anterior queda intacta. Las credenciales salen solo de variables de entorno.
"""

import logging
import os
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any

import psycopg
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import NoSuchTableError
from sqlalchemy.sql import sqltypes

logger = logging.getLogger(__name__)

SOURCE_SCHEMA = "prod_marts"

# Tablas que viajan a Redshift (el hecho no: ver el docstring del módulo).
TABLES = (
    "agg_disponibilidad_estacion_hora",
    "dim_estaciones",
    "dim_fecha",
    "dim_clima_hora",
)

# Filas por INSERT. Redshift limita el tamaño de cada sentencia, así que van en tandas.
CHUNK_SIZE = 500


@dataclass(frozen=True)
class RedshiftSettings:
    """Datos de conexión a Redshift."""

    host: str
    port: int
    database: str
    user: str
    password: str
    schema: str


def load_redshift_settings() -> RedshiftSettings | None:
    """Lee `REDSHIFT_*` del entorno. Devuelve None si no están configuradas."""
    values = {
        name: os.getenv(f"REDSHIFT_{variable}", "")
        for name, variable in (
            ("host", "HOST"),
            ("database", "DB"),
            ("user", "USER"),
            ("password", "PASSWORD"),
            ("schema", "SCHEMA"),
        )
    }
    if not all(values.values()):
        return None
    return RedshiftSettings(
        host=values["host"],
        port=int(os.getenv("REDSHIFT_PORT", "5439")),
        database=values["database"],
        user=values["user"],
        password=values["password"],
        schema=values["schema"],
    )


def quote_identifier(name: str) -> str:
    """Entrecomilla un nombre de esquema, tabla o columna.

    Hace falta porque el esquema de la cátedra empieza con un número
    (`2026_...`) y Redshift lo rechaza sin comillas.
    """
    return '"' + name.replace('"', '""') + '"'


def redshift_type(sql_type: Any) -> str:
    """Traduce un tipo de Postgres al equivalente en Redshift."""
    if isinstance(sql_type, sqltypes.Boolean):
        return "BOOLEAN"
    if isinstance(sql_type, sqltypes.BigInteger):
        return "BIGINT"
    if isinstance(sql_type, sqltypes.SmallInteger):
        return "SMALLINT"
    if isinstance(sql_type, sqltypes.Integer):
        return "INTEGER"
    if isinstance(sql_type, sqltypes.Float | sqltypes.Numeric):
        return "DOUBLE PRECISION"
    if isinstance(sql_type, sqltypes.DateTime):
        return "TIMESTAMPTZ" if sql_type.timezone else "TIMESTAMP"
    if isinstance(sql_type, sqltypes.Date):
        return "DATE"
    if isinstance(sql_type, sqltypes.String):
        return "VARCHAR(256)"
    raise ValueError(f"Tipo sin equivalente en Redshift: {sql_type!r}")


def create_table_sql(
    schema: str, table: str, columns: Sequence[tuple[str, str]]
) -> str:
    """Arma el CREATE TABLE a partir de pares (columna, tipo de Redshift)."""
    body = ", ".join(f"{quote_identifier(name)} {kind}" for name, kind in columns)
    return f"CREATE TABLE {quote_identifier(schema)}.{quote_identifier(table)} ({body})"


def insert_sql(schema: str, table: str, columns: Sequence[str], n_rows: int) -> str:
    """Arma un INSERT de varias filas, con un marcador `%s` por valor."""
    names = ", ".join(quote_identifier(name) for name in columns)
    row = "(" + ", ".join(["%s"] * len(columns)) + ")"
    values = ", ".join([row] * n_rows)
    return (
        f"INSERT INTO {quote_identifier(schema)}.{quote_identifier(table)} "
        f"({names}) VALUES {values}"
    )


def chunks(
    rows: Sequence[Sequence[Any]], size: int = CHUNK_SIZE
) -> Iterator[Sequence[Sequence[Any]]]:
    """Parte la lista de filas en tandas de como máximo `size`."""
    for start in range(0, len(rows), size):
        yield rows[start : start + size]


def read_table(
    engine: Engine, table: str, schema: str = SOURCE_SCHEMA
) -> tuple[list[tuple[str, str]], list[tuple[Any, ...]]]:
    """Lee una tabla de Postgres: sus columnas (con tipo de Redshift) y sus filas."""
    try:
        found = inspect(engine).get_columns(table, schema=schema)
    except NoSuchTableError:
        found = []
    if not found:
        raise RuntimeError(f"No existe {schema}.{table} en Postgres. ¿Corrió dbt?")
    columns = [(col["name"], redshift_type(col["type"])) for col in found]
    names = ", ".join(quote_identifier(name) for name, _ in columns)
    query = text(
        f"SELECT {names} FROM {quote_identifier(schema)}.{quote_identifier(table)}"
    )
    with engine.connect() as conn:
        rows = [tuple(row) for row in conn.execute(query)]
    return columns, rows


def replace_table(
    conn: Any,
    schema: str,
    table: str,
    columns: Sequence[tuple[str, str]],
    rows: Sequence[Sequence[Any]],
) -> int:
    """Reemplaza la tabla en Redshift y devuelve cuántas filas quedaron.

    Todo ocurre en una transacción: si falla, no se toca la tabla anterior.
    Al final cuenta las filas y falla si no coinciden con las que se mandaron.
    """
    full_name = f"{quote_identifier(schema)}.{quote_identifier(table)}"
    names = [name for name, _ in columns]
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {full_name}")
        cur.execute(create_table_sql(schema, table, columns))
        for batch in chunks(rows):
            params = [value for row in batch for value in row]
            cur.execute(insert_sql(schema, table, names, len(batch)), params)
        cur.execute(f"SELECT COUNT(*) FROM {full_name}")
        found = cur.fetchone()
        count = int(found[0]) if found else 0
        if count != len(rows):
            raise RuntimeError(
                f"{schema}.{table}: se enviaron {len(rows)} filas y Redshift tiene {count}"
            )
    return count


def connect(settings: RedshiftSettings) -> Any:
    """Abre la conexión a Redshift.

    Usa `ClientCursor`: los valores se arman del lado del cliente y viajan en el
    texto de la consulta. Es el modo más compatible con Redshift, que no
    implementa del todo los parámetros del protocolo extendido de Postgres.
    """
    return psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname=settings.database,
        user=settings.user,
        password=settings.password,
        connect_timeout=30,
        cursor_factory=psycopg.ClientCursor,
    )


def load_marts(engine: Engine, settings: RedshiftSettings) -> dict[str, int]:
    """Copia todas las tablas de `TABLES` de Postgres a Redshift."""
    loaded: dict[str, int] = {}
    with connect(settings) as conn:
        for table in TABLES:
            columns, rows = read_table(engine, table)
            loaded[table] = replace_table(conn, settings.schema, table, columns, rows)
            logger.info(
                "Redshift %s.%s: %d filas", settings.schema, table, loaded[table]
            )
    return loaded
