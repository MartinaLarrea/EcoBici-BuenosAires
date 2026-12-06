"""DAG de tiempo real: una foto de las estaciones y el clima reciente, cada hora.

Cada corrida procesa un intervalo (`data_interval`). Repetir una corrida no
duplica datos: el archivo se llama igual y la carga reemplaza sus filas.
"""

from datetime import datetime, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task
from airflow.timetables.interval import CronDataIntervalTimetable

from ecobici import db, extract, load, weather
from ecobici.config import load_settings


@dag(
    dag_id="ecobici_tiempo_real",
    schedule=CronDataIntervalTimetable("0 * * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 12, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=1)},
    tags=["ecobici"],
)
def ecobici_tiempo_real() -> None:
    @task
    def crear_tablas() -> None:
        """Crea el esquema raw si no existe."""
        db.create_raw_tables(db.default_engine())

    @task
    def extraer_estaciones(data_interval_end: datetime | None = None) -> str:
        """Guarda una foto del estado actual, nombrada con la hora del intervalo."""
        assert data_interval_end is not None
        settings = load_settings()
        path = extract.extract_snapshot(
            settings.network, settings.data_dir, run_time=data_interval_end
        )
        return str(path)

    @task
    def cargar_estaciones(path: str) -> int:
        """Carga la foto a Postgres reemplazando las filas de ese archivo."""
        return load.load_api_snapshot(db.default_engine(), Path(path))

    @task
    def extraer_clima(data_interval_end: datetime | None = None) -> str:
        """Pide los últimos días de clima disponibles (con 5 días de atraso)."""
        assert data_interval_end is not None
        start, end = weather.recent_window(data_interval_end)
        return str(weather.extract_weather(start, end, load_settings().data_dir))

    @task
    def cargar_clima(path: str) -> int:
        """Carga el clima. Si las horas ya existían, quedan las más nuevas."""
        return load.load_weather_file(db.default_engine(), Path(path))

    tablas = crear_tablas()
    tablas >> cargar_estaciones(extraer_estaciones())
    tablas >> cargar_clima(extraer_clima())


ecobici_tiempo_real()
