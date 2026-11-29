from datetime import UTC, datetime

import pandas as pd
import pytest

from ecobici.extract import stations_to_dataframe

EXTRACTED_AT = datetime(2026, 11, 29, 13, 0, tzinfo=UTC)


def make_payload(**extra):
    station = {
        "id": "abc",
        "name": "019 - PLAZA SAN MARTIN",
        "latitude": -34.59,
        "longitude": -58.37,
        "timestamp": "2026-11-29T12:59:28.469850+00:00Z",
        "free_bikes": 3,
        "empty_slots": 17,
        "extra": extra,
    }
    return {"network": {"stations": [station]}}


def test_una_fila_por_estacion_con_fechas_en_utc():
    payload = make_payload(uid="536", slots=20, last_updated="2026-11-29T12:58:00")

    df = stations_to_dataframe(payload, EXTRACTED_AT)

    assert len(df) == 1
    row = df.iloc[0]
    assert row["station_id"] == "abc"
    assert row["capacity"] == 20
    assert row["free_bikes"] == 3
    assert row["last_updated"] == pd.Timestamp("2026-11-29T12:58:00Z")
    assert row["api_timestamp"] == pd.Timestamp("2026-11-29T12:59:28.469850Z")
    assert row["extracted_at"] == pd.Timestamp(EXTRACTED_AT)


def test_campos_extra_faltantes_quedan_vacios():
    df = stations_to_dataframe(make_payload(), EXTRACTED_AT)

    assert pd.isna(df.loc[0, "capacity"])
    assert pd.isna(df.loc[0, "last_updated"])


def test_falla_si_no_hay_estaciones():
    with pytest.raises(ValueError):
        stations_to_dataframe({"network": {"stations": []}}, EXTRACTED_AT)
