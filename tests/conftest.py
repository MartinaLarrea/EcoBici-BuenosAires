import pytest
from sqlalchemy import create_engine, event

from ecobici import db


@pytest.fixture
def engine():
    """Base SQLite en memoria con un esquema `raw`, para probar sin Postgres."""
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def attach_raw(dbapi_connection, _):
        dbapi_connection.execute(f"ATTACH DATABASE ':memory:' AS {db.RAW_SCHEMA}")

    db.create_raw_tables(engine)
    return engine
