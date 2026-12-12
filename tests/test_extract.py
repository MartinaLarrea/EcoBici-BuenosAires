import json
from datetime import UTC, datetime

import pandas as pd
import pytest

from ecobici.extract import save_parquet, stations_to_dataframe

EXTRACTED_AT = datetime(2026, 11, 29, 13, 0, tzinfo=UTC)

STATION = {
    "id": "abc",
    "name": "019 - PLAZA SAN MARTIN",
    "latitude": -34.59,
    "longitude": -58.37,
    "timestamp": "2026-11-29T12:59:28.469850+00:00Z",
    "free_bikes": 3,
    "empty_slots": 17,
}


def make_payload(**changes):
    return {"network": {"stations": [{**STATION, **changes}]}}


def test_conserva_nombres_y_valores_originales():
    df = stations_to_dataframe(make_payload(), EXTRACTED_AT)

    assert len(df) == 1
    row = df.iloc[0]
    for column, value in STATION.items():
        assert row[column] == value
    assert row["extracted_at"] == pd.Timestamp(EXTRACTED_AT)


def test_extra_se_guarda_completo():
    extra = {"slots": 20, "post_code": "C1006", "campo_nuevo": ["a", "b"]}

    df = stations_to_dataframe(make_payload(extra=extra), EXTRACTED_AT)

    assert json.loads(df.loc[0, "extra"]) == extra


def test_sin_extra_queda_un_objeto_vacio():
    df = stations_to_dataframe(make_payload(), EXTRACTED_AT)

    assert df.loc[0, "extra"] == "{}"


def test_falla_si_no_hay_estaciones():
    with pytest.raises(ValueError):
        stations_to_dataframe({"network": {"stations": []}}, EXTRACTED_AT)


def test_el_nombre_del_archivo_sale_de_la_hora_del_run(tmp_path):
    df = stations_to_dataframe(make_payload(), EXTRACTED_AT)
    run_time = datetime(2026, 12, 6, 15, 0, tzinfo=UTC)

    first = save_parquet(df, tmp_path, EXTRACTED_AT, run_time)
    second = save_parquet(df, tmp_path, EXTRACTED_AT, run_time)

    assert first == second
    assert first.name == "stations_20261206T150000Z.parquet"
