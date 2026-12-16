# Guía de ejecución

Cómo correr cada parte del proyecto. Para entender qué hace cada una, mirá [arquitectura.md](arquitectura.md).

## 1. Con Docker (la forma principal)

Levanta Airflow, la base de metadatos de Airflow y la base de datos del proyecto (Postgres).
Requiere Docker. Si no lo tenés, funciona igual en un GitHub Codespace.

```bash
cp .env.example .env
mkdir -p data logs
docker compose up -d --build
```

Antes de levantar, completá en `.env`:

| Variable | Qué poner |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD` | Los que quieras: se usan para crear la base del proyecto |
| `AIRFLOW_DB_PASSWORD` | Una contraseña a elección para la base de metadatos |
| `AIRFLOW_JWT_SECRET` | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `AIRFLOW_UID` | En Linux y Codespaces: `$(id -u)`. En Windows y Mac se deja `50000` |
| `REDSHIFT_*` | Opcionales: sin ellas, la tarea `cargar_a_redshift` se saltea. Ver [redshift.md](redshift.md) |

Si la contraseña de Redshift (o cualquier valor) tiene caracteres especiales como `#`, `$` o `!`, ponela entre comillas simples en el `.env`: `REDSHIFT_PASSWORD='...'`.

La primera vez tarda varios minutos porque construye la imagen (instala Airflow, dbt y Cosmos). Se puede construir aparte con `docker compose build` y después levantar con `docker compose up -d`.

### Cargar el `.env` en la terminal

Docker Compose lee el `.env` solo, pero tu terminal no. Los comandos de esta guía que usan variables (`$REDSHIFT_HOST`, `$REDSHIFT_PASSWORD`...) necesitan que las cargues antes, una vez por terminal:

```bash
set -a; source .env; set +a
```

Para comprobar que cargó sin mostrar contraseñas: `echo $REDSHIFT_HOST`. Si sale vacío, las variables no están cargadas.

Qué queda andando:

| Servicio | Dónde |
| --- | --- |
| Interfaz de Airflow | http://localhost:8080 (sin login) |
| Postgres del proyecto | `localhost:5433` |

Los dos DAGs ya vienen activados (detalle en [arquitectura.md](arquitectura.md#los-dags)):
`ecobici_historico` corre al levantar y `ecobici_tiempo_real` cada hora.
Para probar `ecobici_tiempo_real` sin esperar: botón **Trigger** en la interfaz.

Apagar sin perder datos: `docker compose down`. Borrar todo (incluidos los datos): `docker compose down -v`.

## 2. dbt a mano

El proyecto está en `dbt/ecobici_dbt/`. Airflow lo corre solo; para correrlo a mano (target `dev`, schemas `dev_*`):

```bash
docker compose run --rm dbt build                                   # seed + snapshot + modelos + tests, en orden
docker compose run --rm dbt build -s +agg_disponibilidad_estacion_hora
docker compose run --rm dbt test --select test_type:unit            # solo unit tests
docker compose run --rm dbt docs generate
```

## 3. Local con uv (sin Docker)

Requiere [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

Para correr los pasos del pipeline uno por uno:

```bash
uv run python -m ecobici.extract                          # foto de las estaciones en data/raw/
uv run python -m ecobici.historical 2026-09 2026-10       # meses del histórico
uv run python -m ecobici.weather 2026-10-01 2026-10-31    # clima de un rango
uv run python -m ecobici.load                             # carga data/ a Postgres (capa raw)
```

Para `ecobici.load` hay que completar `POSTGRES_USER` y `POSTGRES_PASSWORD` en `.env`.
Se puede repetir sin miedo: recargar un archivo reemplaza sus filas y no las duplica.

## Problemas comunes

| Síntoma | Qué hacer |
| --- | --- |
| El puerto 8080 no aparece en el panel de Ports de Codespaces | Probar `curl localhost:8080`. Si responde 200, el servicio está bien: recargar la ventana (Reload Window) o reenviar el puerto a mano |
| `docker compose up` falla por una variable vacía | Revisar que `.env` tenga completos `POSTGRES_PASSWORD`, `AIRFLOW_DB_PASSWORD` y `AIRFLOW_JWT_SECRET` |
| Cambió el `Dockerfile` o `pyproject.toml` | `docker compose up -d --build` |
| El DAG `ecobici_tiempo_real` muestra "DagBag import timeout" | Cosmos tarda en leer dbt la primera vez, sobre todo justo después de reiniciar. El compose ya sube el límite a 120 s; esperá un par de minutos y recargá la página |
| Avisos de `scarf.sh` o `sinter-collect` en los logs | Son telemetría bloqueada por el proxy: no afectan |
| Aviso de Cosmos "Unavailable conversion function for UNIT_TEST" | Esperado: los unit tests no son tareas de Airflow, se corren con `dbt build` y en el CI |
