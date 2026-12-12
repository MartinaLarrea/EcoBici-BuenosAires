# EcoBici Buenos Aires

¿Qué estaciones se quedan sin bicis o sin lugar para devolver, a qué hora, y cuánto influye el clima?

Pipeline de datos de punta a punta: baja el estado de las estaciones (CityBikes) y el clima (Open-Meteo),
los guarda en Postgres, los transforma con dbt en un modelo dimensional, sube el resultado a Redshift y lo orquesta con Airflow.

## Arranque rápido

Requiere Docker (o un GitHub Codespace).

```bash
cp .env.example .env     # completar las contraseñas (ver docs/guia-de-ejecucion.md)
mkdir -p data logs
docker compose up -d --build
```

Airflow queda en http://localhost:8080 (sin login). Los DAGs `ecobici_historico` y `ecobici_tiempo_real` ya están activados.

## Mapa de la documentación

| Quiero... | Voy a |
| --- | --- |
| Correr el proyecto, los tests o dbt, y resolver problemas | [docs/guia-de-ejecucion.md](docs/guia-de-ejecucion.md) |
| Entender cómo fluyen los datos, los DAGs, la idempotencia y los reintentos | [docs/arquitectura.md](docs/arquitectura.md) |
| Saber por qué se tomó cada decisión de diseño | [docs/decisiones.md](docs/decisiones.md) |
| Ver qué hace cada carpeta y cada archivo | [docs/estructura-del-repo.md](docs/estructura-del-repo.md) |
| Ver las fuentes, las columnas y la capa raw | [docs/datos.md](docs/datos.md) |
| Ver los modelos de dbt, su linaje y sus tests | [docs/dbt.md](docs/dbt.md) |
| Ver qué se sube a Redshift y cómo | [docs/redshift.md](docs/redshift.md) |
| Ver qué comprueba cada test | [docs/tests.md](docs/tests.md) |
| Saber cómo se trabaja con branches y Pull Requests | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Configuración

Todo lo configurable está en variables de entorno. [`.env.example`](.env.example) lista los nombres
sin ningún valor secreto: se copia a `.env` (que no se sube a Git) y ahí se completan las contraseñas.

## Atribución

Bike-share data by CityBikes contributors and available from https://data.citybik.es.
