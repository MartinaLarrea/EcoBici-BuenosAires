# Estructura del repositorio

Qué hace cada carpeta y cada archivo.

## Raíz

| Archivo | Qué hace |
| --- | --- |
| `README.md` | Mapa del proyecto y de la documentación |
| `CONTRIBUTING.md` | Branches, Pull Requests y flujo de trabajo |
| `.env.example` | Lista de variables de entorno, sin valores secretos. Se copia a `.env` |
| `pyproject.toml`, `uv.lock` | Dependencias y configuración de ruff, mypy y pytest |
| `Dockerfile` | Imagen de Airflow con las librerías del proyecto, Cosmos y dbt (en un entorno aparte) |
| `docker-compose.yaml` | Airflow, base de metadatos, base de datos del proyecto y la CLI de dbt |
| `.github/workflows/ci.yml` | En cada Pull Request: formato, lint, tipos y tests |

## `src/ecobici/` — código del pipeline

| Archivo | Qué hace |
| --- | --- |
| `config.py` | Lee la configuración desde `.env` y variables de entorno |
| `http.py` | Pedidos HTTP con reintentos |
| `extract.py` | Pide el estado de las estaciones a CityBikes y lo guarda en Parquet sin modificar |
| `historical.py` | Descarga el histórico mensual (saltea los meses ya descargados) |
| `weather.py` | Pide el clima por hora a Open-Meteo |
| `db.py` | Conexión a Postgres y creación de las tablas de la capa raw |
| `load.py` | Carga los Parquet a Postgres sin duplicar |
| `redshift.py` | Sube a Redshift la tabla agregada y las dimensiones de dbt |

## `dags/` — Airflow

| Archivo | Qué hace |
| --- | --- |
| `ecobici_historico.py` | Baja y carga los meses del histórico y el clima pasado |
| `ecobici_tiempo_real.py` | Cada hora: extrae, carga a raw, corre dbt con Cosmos y sube a Redshift |

## `dbt/ecobici_dbt/` — transformación

| Ruta | Qué hace |
| --- | --- |
| `dbt_project.yml`, `profiles.yml` | Configuración del proyecto y conexión (por variables de entorno) |
| `models/staging/` | Limpieza de cada fuente, y `_sources.yml` con la definición de las tablas raw |
| `models/intermediate/` | `int_disponibilidad_hora`: cálculo intermedio (no se guarda) |
| `models/marts/` | Dimensiones, hecho y tabla agregada final |
| `snapshots/` | `snap_estaciones`: historia de nombre y capacidad (SCD2) |
| `seeds/` | `feriados.csv`: feriados de Argentina 2026 |
| `macros/` | Funciones SQL reutilizables (`a_hora_ba`, `limpiar_texto`) |
| `tests/` | Tests genéricos propios y tests singulares |

Detalle de los modelos: [dbt.md](dbt.md).

## `tests/` — tests unitarios de Python

Un archivo por módulo de `src/ecobici/` (`test_config.py`, `test_extract.py`, `test_historical.py`, `test_http.py`,
`test_weather.py`, `test_db.py`, `test_load.py`, `test_redshift.py`) y `conftest.py` con lo compartido. Qué comprueba cada uno: [tests.md](tests.md).

## `docs/` — documentación

| Archivo | Contenido |
| --- | --- |
| `guia-de-ejecucion.md` | Cómo correr todo y resolver problemas |
| `arquitectura.md` | Flujo, DAGs, idempotencia, reintentos e infraestructura |
| `decisiones.md` | Decisiones de diseño y por qué |
| `datos.md` | Fuentes, columnas y capa raw |
| `dbt.md` | Modelos, linaje y tests de dbt |
| `redshift.md` | Qué se sube a Redshift, configuración y cómo verificarlo |
| `tests.md` | Qué comprueba cada test |

## Carpetas que no se suben a Git

| Carpeta | Qué hay |
| --- | --- |
| `data/` | Parquet descargados (histórico, fotos de la API, clima) |
| `logs/` | Logs de Airflow |
| `.env` | Contraseñas locales |
