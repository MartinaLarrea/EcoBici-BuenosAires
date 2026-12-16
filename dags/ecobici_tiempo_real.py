"""ELT de tiempo real, cada hora: extraer, cargar a raw, transformar con dbt y subir a Redshift.

    crear_tablas >> [extraer/cargar estaciones, extraer/cargar clima]
        >> transformar_con_dbt >> cargar_a_redshift
    crear_tablas >> esperar_historico >> transformar_con_dbt

Cada corrida procesa un intervalo (`data_interval`). Repetir una corrida no
duplica datos: el archivo se llama igual y la carga reemplaza sus filas.
dbt (vía Cosmos) arma una tarea por modelo del proyecto y, al final, una que corre todos los tests.
La carga a Redshift va después de esos tests: si alguno falla, no llega dato malo al destino.
dbt espera a que el histórico esté cargado (`esperar_historico`): al levantar todo por primera
vez los dos DAGs arrancan juntos y, sin esa espera, las tablas finales quedarían casi vacías.
"""

from datetime import datetime, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException
from airflow.timetables.interval import CronDataIntervalTimetable
from cosmos import (
    DbtTaskGroup,
    ExecutionConfig,
    ProfileConfig,
    ProjectConfig,
    RenderConfig,
    TestBehavior,
)

from ecobici import db, extract, load, redshift, weather
from ecobici.config import load_settings
from ecobici.historical import HISTORY_START

PROYECTO_DBT = Path("/opt/airflow/dbt/ecobici_dbt")

perfil = ProfileConfig(
    profile_name="ecobici_dbt",
    target_name="prod",
    profiles_yml_filepath=PROYECTO_DBT / "profiles.yml",
)
# dbt vive en un entorno virtual aparte (ver Dockerfile).
ejecucion = ExecutionConfig(dbt_executable_path="/opt/dbt_venv/bin/dbt")


@dag(
    dag_id="ecobici_tiempo_real",
    schedule=CronDataIntervalTimetable("0 * * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 12, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=1)},
    tags=["ecobici", "dbt", "elt"],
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

    @task.sensor(poke_interval=60, timeout=2 * 60 * 60, mode="reschedule")
    def esperar_historico() -> bool:
        """Espera a que los meses y el clima del histórico estén cargados en raw.

        Revisa los datos y no el otro DAG: así funciona igual si el histórico se
        corrió a mano o ya estaba cargado de antes (en ese caso pasa enseguida).
        """
        pendiente = load.historical_pending(
            db.default_engine(), load_settings().data_dir, HISTORY_START
        )
        if pendiente:
            print("Esperando al histórico:", "; ".join(pendiente))
        return not pendiente

    # La T: seed, snapshot, modelos y tests de dbt, una tarea por nodo.
    transformar = DbtTaskGroup(
        group_id="transformar_con_dbt",
        project_config=ProjectConfig(PROYECTO_DBT),
        profile_config=perfil,
        execution_config=ejecucion,
        render_config=RenderConfig(
            dbt_deps=False,  # el proyecto no usa paquetes
            # Todos los tests juntos, al final: algunos tests cruzan varios modelos y
            # tienen que correr cuando todos ya existen.
            test_behavior=TestBehavior.AFTER_ALL,
        ),
        operator_args={"install_deps": False},
    )

    @task
    def cargar_a_redshift() -> dict[str, int]:
        """Reemplaza en Redshift la tabla agregada y las dimensiones. Repetirlo es seguro."""
        settings = redshift.load_redshift_settings()
        if settings is None:
            raise AirflowSkipException(
                "Redshift no está configurado: faltan variables REDSHIFT_* en el entorno."
            )
        return redshift.load_marts(db.default_engine(), settings)

    tablas = crear_tablas()
    estaciones = cargar_estaciones(extraer_estaciones())
    clima = cargar_clima(extraer_clima())
    historico = esperar_historico()
    tablas >> [estaciones, clima, historico]
    [estaciones, clima, historico] >> transformar >> cargar_a_redshift()


ecobici_tiempo_real()
