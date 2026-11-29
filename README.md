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
uv run pytest
```

Para guardar una foto del estado actual en `data/raw/`:

```bash
uv run python -m ecobici.extract
```

## Estructura

| Ruta | Qué hace |
| --- | --- |
| `src/ecobici/` | Código del pipeline |
| `src/ecobici/config.py` | Configuración desde variables de entorno |
| `src/ecobici/extract.py` | Pide los datos a CityBikes y los guarda en Parquet |
| `tests/` | Tests unitarios |
| `CONTRIBUTING.md` | Branches y flujo de trabajo |
| `docs/tests.md` | Qué comprueba cada test |
| `docs/datos.md` | Estructura de los datos y decisiones sobre las fuentes |
| `dags/` | DAGs de Airflow |
| `.github/workflows/ci.yml` | Lint y tests en cada Pull Request |

## Decisiones de diseño

- Se combina el histórico mensual con la API en tiempo real, normalizados a una estructura común. Detalle en [docs/datos.md](docs/datos.md).
- La extracción guarda los datos crudos; la limpieza se hace después en dbt (todavía sin implementar).
- Los datos no se versionan en Git.

Bike-share data by CityBikes contributors and available from https://data.citybik.es.
