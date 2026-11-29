# EcoBici Buenos Aires

¿Qué estaciones se quedan sin bicis o sin lugar para devolver, a qué hora, y cuánto influye el clima?

## Fuentes

- [CityBikes](https://docs.citybik.es/api/): estado actual de las estaciones (sin API key).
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
| `dags/` | DAGs de Airflow |
| `.github/workflows/ci.yml` | Lint y tests en cada Pull Request |

## Decisiones de diseño

Pendiente.
