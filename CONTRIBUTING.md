# Cómo se trabaja en este repo

## Branches

| Branch | Para qué | Cómo entran los cambios |
| --- | --- | --- |
| `main` | Producción: versión estable y entregable | Solo por Pull Request desde `dev` |
| `dev` | Integración de lo terminado | Solo por Pull Request desde una branch de trabajo |
| `feat/<nombre>` | Funcionalidad nueva | Commits propios; sale de `dev` |
| `fix/<nombre>` | Corrección de un error | Commits propios; sale de `dev` |
| `docs/<nombre>` | Solo documentación | Commits propios; sale de `dev` |

No se hacen commits directos en `main` ni en `dev`.

```
feat/xxx ──PR──> dev ──PR──> main
```

## Paso a paso

1. Partir de `dev` actualizado:

   ```bash
   git checkout dev
   git pull
   git checkout -b feat/nombre
   ```

2. Hacer los cambios y probarlos:

   ```bash
   uv run ruff check .
   uv run pytest
   ```

3. Confirmar la branch y subir:

   ```bash
   git branch --show-current
   git status
   git add <archivos>
   git commit -m "Qué cambia"
   git push -u origin feat/nombre
   ```

4. Abrir el Pull Request en GitHub con base `dev`.
5. Esperar el CI en verde y hacer el merge.

## Pasar de dev a producción

Cuando `dev` tiene una versión que funciona de punta a punta, se abre un Pull Request con base `main` y compare `dev`.

## CI

`.github/workflows/ci.yml` se ejecuta en los Pull Requests y en los push a `main` y `dev`:

1. `uv sync --locked`: instala las versiones de `uv.lock`.
2. `uv run ruff check .`: revisa errores de código.
3. `uv run ruff format --check .`: revisa el formato.
4. `uv run mypy`: revisa los tipos.
5. `uv run pytest`: corre los tests ([detalle](docs/tests.md)).

## Reglas

- No subir `.env` ni la carpeta `data/`.
- Si cambian las dependencias, subir `pyproject.toml` y `uv.lock` juntos.

## Historial

| Branch | Qué se hizo |
| --- | --- |
| `feat/setup` | Estructura inicial, configuración, primeros tests y CI |
| `feat/extract` | Extracción de CityBikes a Parquet, tests y documentación de datos |
| `docs/flujo` | Documentación de tests y flujo de trabajo |
| `feat/datos-crudos` | La extracción guarda todos los campos sin transformar |
| `feat/fuentes` | Descarga del histórico, clima por rango de fechas y reintentos |
| `feat/dbt` | Proyecto de dbt: staging, snapshot, seed y marts, con tests |
| `feat/cosmos` | dbt dentro del DAG de tiempo real con Cosmos |
| `docs/readme-mapa` | README como mapa y documentación separada en `docs/` |
| `feat/redshift` | Carga final de la tabla agregada y las dimensiones a Redshift |
