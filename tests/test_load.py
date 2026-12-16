from datetime import date

import pandas as pd
import pytest
from sqlalchemy import func, select

from ecobici import db, load


def _historical(path, bikes):
    df = pd.DataFrame(
        {
            "tag": ["red", "red"],
            "id": ["a", "b"],
            "nuid": ["1", "2"],
            "name": ["uno", "dos"],
            "latitude": [-34.6, -34.7],
            "longitude": [-58.4, -58.5],
            "bikes": [bikes, bikes],
            "free": [5, 6],
            "extra": ["{}", "{}"],
            "timestamp": pd.to_datetime(["2026-10-01 00:10:23", "2026-10-01 00:12:00"]),
        }
    )
    df.to_parquet(path, index=False)


def _weather(path, times, temperature):
    df = pd.DataFrame(
        {
            "time": times,
            "temperature_2m": temperature,
            "precipitation": [0.0] * len(times),
            "wind_speed_10m": [5.0] * len(times),
            "extracted_at": pd.Timestamp("2026-11-29 20:00", tz="UTC"),
        }
    )
    df.to_parquet(path, index=False)


def _count(engine, table):
    with engine.connect() as conn:
        return conn.execute(select(func.count()).select_from(table)).scalar()


def test_cargar_dos_veces_el_mismo_archivo_no_duplica(engine, tmp_path):
    path = tmp_path / "202610-red.parquet"
    _historical(path, bikes=3)
    load.load_historical_file(engine, path)
    load.load_historical_file(engine, path)
    assert _count(engine, db.station_status_historical) == 2


def test_guarda_de_que_archivo_vino_cada_fila(engine, tmp_path):
    path = tmp_path / "202610-red.parquet"
    _historical(path, bikes=3)
    load.load_historical_file(engine, path)
    with engine.connect() as conn:
        files = conn.execute(
            select(db.station_status_historical.c.source_file)
        ).scalars()
        assert set(files) == {"202610-red.parquet"}


def test_recargar_un_archivo_no_toca_los_otros(engine, tmp_path):
    octubre, noviembre = (
        tmp_path / "202610-red.parquet",
        tmp_path / "202611-red.parquet",
    )
    _historical(octubre, bikes=3)
    _historical(noviembre, bikes=3)
    load.load_historical_file(engine, octubre)
    load.load_historical_file(engine, noviembre)
    _historical(octubre, bikes=9)
    load.load_historical_file(engine, octubre)

    table = db.station_status_historical
    with engine.connect() as conn:
        bikes = conn.execute(
            select(table.c.source_file, func.max(table.c.bikes)).group_by(
                table.c.source_file
            )
        ).all()
    assert dict(bikes) == {"202610-red.parquet": 9, "202611-red.parquet": 3}


def test_clima_con_horas_repetidas_se_queda_con_lo_nuevo(engine, tmp_path):
    primero, segundo = tmp_path / "w1.parquet", tmp_path / "w2.parquet"
    _weather(primero, ["2026-10-01T00:00", "2026-10-01T01:00"], [10.0, 11.0])
    _weather(segundo, ["2026-10-01T01:00", "2026-10-01T02:00"], [20.0, 21.0])
    load.load_weather_file(engine, primero)
    load.load_weather_file(engine, segundo)

    table = db.weather_hourly
    with engine.connect() as conn:
        rows = conn.execute(select(table.c.time, table.c.temperature_2m)).all()
    assert dict(rows) == {
        "2026-10-01T00:00": 10.0,
        "2026-10-01T01:00": 20.0,
        "2026-10-01T02:00": 21.0,
    }


def test_load_all_recorre_las_carpetas_y_es_repetible(engine, tmp_path):
    (tmp_path / "historical").mkdir()
    (tmp_path / "raw" / "open-meteo").mkdir(parents=True)
    _historical(tmp_path / "historical" / "202610-red.parquet", bikes=3)
    _weather(
        tmp_path / "raw" / "open-meteo" / "w.parquet", ["2026-10-01T00:00"], [10.0]
    )

    assert load.load_all(engine, tmp_path) == 3
    assert load.load_all(engine, tmp_path) == 3
    assert _count(engine, db.station_status_historical) == 2
    assert _count(engine, db.weather_hourly) == 1


def test_archivo_con_columnas_distintas_da_un_error_claro(engine, tmp_path):
    path = tmp_path / "viejo.parquet"
    pd.DataFrame({"station_id": ["a"], "free_bikes": [1]}).to_parquet(path, index=False)
    with pytest.raises(ValueError, match="viejo.parquet"):
        load.load_api_snapshot(engine, path)
    assert _count(engine, db.station_status_api) == 0


def test_saltea_el_archivo_que_ya_esta_cargado(engine, tmp_path):
    path = tmp_path / "202610-red.parquet"
    _historical(path, bikes=3)

    assert load.load_historical_file(engine, path, skip_loaded=True) == 2
    assert load.load_historical_file(engine, path, skip_loaded=True) == 0
    assert _count(engine, db.station_status_historical) == 2


def _listo_para_esperar(tmp_path):
    (tmp_path / "historical").mkdir()
    archivo = tmp_path / "historical" / "202601-red.parquet"
    _historical(archivo, bikes=3)
    return archivo


def test_historico_pendiente_si_no_hay_archivos(engine, tmp_path):
    (tmp_path / "historical").mkdir()
    pendiente = load.historical_pending(engine, tmp_path, date(2026, 1, 1))
    assert any("ningún archivo" in motivo for motivo in pendiente)


def test_historico_pendiente_si_un_archivo_no_esta_cargado(engine, tmp_path):
    _listo_para_esperar(tmp_path)
    pendiente = load.historical_pending(engine, tmp_path, date(2026, 1, 1))
    assert "202601-red.parquet sin cargar" in pendiente


def test_historico_pendiente_si_falta_el_clima(engine, tmp_path):
    archivo = _listo_para_esperar(tmp_path)
    load.load_historical_file(engine, archivo)
    pendiente = load.historical_pending(engine, tmp_path, date(2026, 1, 1))
    assert pendiente == ["falta el clima desde 2026-01-01"]


def test_historico_completo_no_tiene_pendientes(engine, tmp_path):
    archivo = _listo_para_esperar(tmp_path)
    clima = tmp_path / "w.parquet"
    _weather(clima, ["2026-01-01T00:00", "2026-01-01T01:00"], [10.0, 11.0])
    load.load_historical_file(engine, archivo)
    load.load_weather_file(engine, clima)
    assert load.historical_pending(engine, tmp_path, date(2026, 1, 1)) == []


def test_clima_que_empieza_tarde_sigue_pendiente(engine, tmp_path):
    archivo = _listo_para_esperar(tmp_path)
    clima = tmp_path / "w.parquet"
    _weather(clima, ["2026-12-10T00:00"], [10.0])
    load.load_historical_file(engine, archivo)
    load.load_weather_file(engine, clima)
    assert load.historical_pending(engine, tmp_path, date(2026, 1, 1)) == [
        "falta el clima desde 2026-01-01"
    ]
