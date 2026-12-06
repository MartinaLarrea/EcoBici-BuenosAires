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
| `ecobici_tiempo_real` | Cada hora | Guarda una foto de las estaciones y el clima reciente, y los carga |

Para apagar sin perder datos: `docker compose down`. Para borrar todo: `docker compose down -v`.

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
| `Dockerfile` | Imagen de Airflow con las librerías del proyecto |
| `docker-compose.yaml` | Airflow, base de metadatos y base de datos del proyecto |
| `.github/workflows/ci.yml` | Formato, lint, tipos y tests en cada Pull Request |

## Decisiones de diseño

- Se combina el histórico mensual con la API en tiempo real, normalizados a una estructura común. Detalle en [docs/datos.md](docs/datos.md).
- La extracción guarda los datos crudos; la limpieza se hace después en dbt (todavía sin implementar).
- Los datos no se versionan en Git.
- Cada corrida de Airflow procesa un intervalo (`data_interval`) y es repetible: el archivo
  lleva el nombre de la hora del intervalo y la carga reemplaza sus filas, así reintentar no duplica.
- La API de estaciones solo muestra el estado actual, así que no se puede recuperar el pasado:
  si Airflow está apagado, esas horas quedan sin foto. El histórico mensual cubre los meses anteriores.
- El clima se pide con 5 días de atraso (cuando Open-Meteo ya tiene datos definitivos) y cada
  corrida vuelve a pedir los últimos 3 días para completar huecos.
- Se usa LocalExecutor (sin Redis ni Celery) porque alcanza para este volumen y simplifica la instalación.

Bike-share data by CityBikes contributors and available from https://data.citybik.es.
