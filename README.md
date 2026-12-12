# EcoBici Buenos Aires

¿Qué estaciones se quedan sin bicis o sin lugar para devolver, a qué hora, y cuánto influye el clima?

## Fuentes

- [CityBikes](https://docs.citybik.es/api/): estado actual de las estaciones (sin API key) e [histórico mensual](https://data.citybik.es/).
- [Open-Meteo](https://open-meteo.com/): clima por hora.

## Cómo correrlo

Requiere [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

Para guardar una foto del estado actual en `data/raw/`:

```bash
uv run python -m ecobici.extract
```

Para descargar meses del histórico y el clima de un rango de fechas:

```bash
uv run python -m ecobici.historical 2026-09 2026-10
uv run python -m ecobici.weather 2026-10-01 2026-10-31
```

Para cargar los archivos de `data/` a Postgres (la capa raw), primero completá
`POSTGRES_USER` y `POSTGRES_PASSWORD` en tu `.env` (copiá `.env.example`):

```bash
uv run python -m ecobici.load
```

Se puede repetir sin miedo: recargar un archivo reemplaza sus filas y no las duplica.

## Con Docker (Airflow)

Levanta Airflow y las dos bases (metadatos de Airflow y datos del proyecto).
Requiere Docker. Si no lo tenés, funciona igual en un GitHub Codespace.

```bash
cp .env.example .env
# Completar en .env: POSTGRES_USER, POSTGRES_PASSWORD, AIRFLOW_DB_PASSWORD y AIRFLOW_JWT_SECRET.
# En Linux y Codespaces, además: AIRFLOW_UID=$(id -u)
mkdir -p data logs
docker compose up -d --build
```

La interfaz queda en http://localhost:8080 (sin login) y los datos en el puerto 5433.
Hay dos DAGs, ya activados:

| DAG | Cuándo corre | Qué hace |
| --- | --- | --- |
| `ecobici_historico` | Al levantar y el día 20 de cada mes | Baja los meses ya publicados y el clima pasado, y los carga |
| `ecobici_tiempo_real` | Cada hora | ELT completo: guarda una foto de las estaciones y el clima reciente, los carga a `raw` y corre dbt (una tarea por modelo, con Cosmos) |

Para apagar sin perder datos: `docker compose down`. Para borrar todo: `docker compose down -v`.

## Transformación con dbt

El proyecto está en `dbt/ecobici_dbt/` y arma, sobre la capa `raw`, un modelo dimensional.
Airflow lo corre solo (target `prod`, schemas `prod_*`). Para correrlo a mano (target `dev`, schemas `dev_*`):

```bash
docker compose run --rm dbt build            # seed + snapshot + modelos + tests, en orden
docker compose run --rm dbt build -s +agg_disponibilidad_estacion_hora
docker compose run --rm dbt test --select test_type:unit
docker compose run --rm dbt docs generate
```

```
raw.station_status_historical ─┐
raw.station_status_api ────────┴─► stg_estados_estacion ─► int_disponibilidad_hora ─┐
raw.station_status_api ──────────► stg_estaciones ─► snap_estaciones ─► dim_estaciones ─┤
raw.weather_hourly ──────────────► stg_clima ───────────► dim_clima_hora ───────────────┼─► fct_disponibilidad_hora ─► agg_disponibilidad_estacion_hora
seed feriados ───────────────────► dim_fecha ──────────────────────────────────────────┘
```

| Capa | Modelo | Una fila es |
| --- | --- | --- |
| staging | `stg_estados_estacion` | una observación de una estación (histórico y API unidos, en hora de Buenos Aires) |
| staging | `stg_clima` | una hora de clima |
| staging | `stg_estaciones` | una estación, con sus atributos actuales |
| intermediate | `int_disponibilidad_hora` | una estación en una hora (ephemeral: no se guarda) |
| snapshot | `snap_estaciones` | una versión de una estación (SCD tipo 2: nombre y capacidad) |
| marts | `dim_estaciones`, `dim_fecha`, `dim_clima_hora` | dimensiones del modelo estrella |
| marts | `fct_disponibilidad_hora` | una estación en una hora, con conteos (incremental) |
| marts | `agg_disponibilidad_estacion_hora` | una estación, hora del día y lluvia sí/no, con los porcentajes |

La tabla `agg_disponibilidad_estacion_hora` responde la pregunta del proyecto: qué estaciones se
quedan sin bicis o sin lugares, a qué hora y cuánto cambia si llueve.

## Estructura

| Ruta | Qué hace |
| --- | --- |
| `src/ecobici/` | Código del pipeline |
| `src/ecobici/config.py` | Configuración desde `.env` y variables de entorno |
| `src/ecobici/db.py` | Conexión a Postgres y tablas de la capa raw |
| `src/ecobici/load.py` | Carga los Parquet a Postgres sin duplicar |
| `src/ecobici/extract.py` | Pide los datos a CityBikes y los guarda en Parquet |
| `src/ecobici/historical.py` | Descarga el histórico mensual |
| `src/ecobici/weather.py` | Pide el clima por hora a Open-Meteo |
| `src/ecobici/http.py` | Pedidos con reintentos |
| `tests/` | Tests unitarios |
| `CONTRIBUTING.md` | Branches y flujo de trabajo |
| `docs/tests.md` | Qué comprueba cada test |
| `docs/datos.md` | Estructura de los datos y decisiones sobre las fuentes |
| `dags/` | DAGs de Airflow |
| `dbt/ecobici_dbt/` | Proyecto de dbt: modelos, seed, snapshot, macros y tests |
| `Dockerfile` | Imagen de Airflow con las librerías del proyecto, dbt (en un entorno aparte) y Cosmos |
| `docker-compose.yaml` | Airflow, base de metadatos, base de datos del proyecto y la CLI de dbt |
| `.github/workflows/ci.yml` | Formato, lint, tipos y tests en cada Pull Request |

## Decisiones de diseño

- Se combina el histórico mensual con la API en tiempo real, normalizados a una estructura común. Detalle en [docs/datos.md](docs/datos.md).
- La extracción guarda los datos crudos; la limpieza se hace después en dbt (ELT).
- Los datos no se versionan en Git.
- Cada corrida de Airflow procesa un intervalo (`data_interval`) y es repetible: el archivo
  lleva el nombre de la hora del intervalo y la carga reemplaza sus filas, así reintentar no duplica.
- La API de estaciones solo muestra el estado actual, así que no se puede recuperar el pasado:
  si Airflow está apagado, esas horas quedan sin foto. El histórico mensual cubre los meses anteriores.
- El clima se pide con 5 días de atraso (cuando Open-Meteo ya tiene datos definitivos) y cada
  corrida vuelve a pedir los últimos 3 días para completar huecos.
- Las horas se calculan en hora de Buenos Aires: las fuentes vienen en UTC y la pregunta es "a qué hora del día".
- El clima solo existe por hora y las estaciones se miden cada ~15 minutos: cada observación se une
  con el clima de la hora en que cayó. El hecho está a nivel estación y hora.
- En el hecho se guardan conteos y sumas (aditivos); los porcentajes se calculan en la tabla agregada
  como cociente de sumas, porque promediar porcentajes da un resultado distinto.
- `snap_estaciones` guarda la historia de nombre y capacidad (SCD tipo 2). Registra los cambios
  desde su primera corrida; el hecho une cada hora con la versión vigente, y la primera versión
  de cada estación se considera vigente desde siempre.
- `stg_estados_estacion` es una tabla y no una vista: la deduplicación recorre millones de filas y la leen varios modelos.
- Cosmos arma una tarea de Airflow por modelo y, al final, una que corre todos los tests.
- Se usa LocalExecutor (sin Redis ni Celery) porque alcanza para este volumen y simplifica la instalación.

Bike-share data by CityBikes contributors and available from https://data.citybik.es.
