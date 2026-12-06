from datetime import UTC, date, datetime

import pandas as pd
import pytest

from ecobici.weather import recent_window, save_weather, weather_to_dataframe

EXTRACTED_AT = datetime(2026, 11, 29, 13, 0, tzinfo=UTC)
PAYLOAD = {
    "hourly": {
        "time": ["2026-10-01T00:00", "2026-10-01T01:00"],
        "temperature_2m": [15.2, 14.8],
        "precipitation": [0.0, 1.3],
    }
}


def test_una_fila_por_hora_con_nombres_originales():
    df = weather_to_dataframe(PAYLOAD, EXTRACTED_AT)

    assert len(df) == 2
    assert list(df.columns) == [
        "time",
        "temperature_2m",
        "precipitation",
        "extracted_at",
    ]
    assert df.loc[1, "precipitation"] == 1.3


def test_falla_si_no_hay_horas():
    with pytest.raises(ValueError):
        weather_to_dataframe({"hourly": {"time": []}}, EXTRACTED_AT)


def test_repetir_el_rango_no_duplica(tmp_path):
    df = weather_to_dataframe(PAYLOAD, EXTRACTED_AT)
    day = date(2026, 10, 1)

    first = save_weather(df, tmp_path, day, day)
    second = save_weather(df, tmp_path, day, day)

    assert first == second
    assert len(list(first.parent.glob("*.parquet"))) == 1
    assert len(pd.read_parquet(second)) == 2


def test_ventana_termina_con_el_atraso_de_cinco_dias():
    start, end = recent_window(datetime(2026, 12, 6, 15, 0, tzinfo=UTC))

    assert end == date(2026, 12, 1)
    assert start == date(2026, 11, 29)
