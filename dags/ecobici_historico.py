"""DAG del histórico: baja y carga los archivos mensuales y el clima pasado.

Corre una vez al levantar todo y después el día 20 de cada mes, cuando
CityBikes ya publicó el mes anterior. Los meses ya cargados se saltean.
"""

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task
from airflow.timetables.interval import CronDataIntervalTimetable

from ecobici import db, historical, load, weather
from ecobici.config import load_settings

HISTORY_START = date(2026, 1, 1)


@dag(
    dag_id="ecobici_historico",
    schedule=CronDataIntervalTimetable("0 6 20 * *", timezone="UTC"),
    # Empieza un mes antes del primer intervalo completo, así al levantar Docker
    # corre enseguida (catchup=False ejecuta solo el último intervalo ya cerrado).
    start_date=pendulum.datetime(2026, 10, 20, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=2)},
    tags=["ecobici"],
)
def ecobici_historico() -> None:
    @task
    def crear_tablas() -> None:
        """Crea el esquema raw si no existe."""
        db.create_raw_tables(db.default_engine())

    @task
    def descargar_meses(data_interval_end: datetime | None = None) -> list[str]:
        """Baja los meses ya publicados. Los que ya están en disco se saltean."""
        assert data_interval_end is not None
        settings = load_settings()
        paths = historical.download_available(
            HISTORY_START, data_interval_end.date(), settings.network, settings.data_dir
        )
        return [str(path) for path in paths]

    @task
    def cargar_mes(path: str) -> int:
        """Carga un mes si todavía no está en la base.

        Es una tarea por mes (se generan con `.expand`): cada una es corta y en
        la interfaz se ve el avance mes a mes.
        """
        return load.load_historical_file(
            db.default_engine(), Path(path), skip_loaded=True
        )

    @task
    def descargar_clima() -> str:
        """Pide todo el clima desde el inicio del histórico hasta hoy menos 5 días.

        Usa la fecha de hoy y no el intervalo: la primera corrida cubre un intervalo
        pasado y así igual deja el clima al día. Repetirlo es seguro.
        """
        _, end = weather.recent_window(datetime.now(UTC))
        return str(
            weather.extract_weather(HISTORY_START, end, load_settings().data_dir)
        )

    @task
    def cargar_clima(path: str) -> int:
        """Carga el clima. Las horas repetidas se reemplazan."""
        return load.load_weather_file(db.default_engine(), Path(path))

    tablas = crear_tablas()
    tablas >> cargar_mes.expand(path=descargar_meses())
    tablas >> cargar_clima(descargar_clima())


ecobici_historico()
