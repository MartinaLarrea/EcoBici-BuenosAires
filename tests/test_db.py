import pytest
from sqlalchemy import inspect

from ecobici import db


def test_crea_las_tres_tablas_raw(engine):
    names = inspect(engine).get_table_names(schema=db.RAW_SCHEMA)
    assert set(names) == {
        "station_status_historical",
        "station_status_api",
        "weather_hourly",
    }


def test_crear_dos_veces_no_falla(engine):
    db.create_raw_tables(engine)


def test_mantiene_los_nombres_originales_del_origen():
    assert {"bikes", "free", "nuid", "timestamp"} <= set(
        db.station_status_historical.c.keys()
    )
    assert {"free_bikes", "empty_slots"} <= set(db.station_status_api.c.keys())
    assert "temperature_2m" in db.weather_hourly.c


def test_sin_credenciales_da_un_error_claro():
    with pytest.raises(RuntimeError, match="POSTGRES_USER"):
        db.get_engine(None)
