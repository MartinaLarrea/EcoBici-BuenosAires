# dbt: modelos, linaje y tests

El proyecto está en `dbt/ecobici_dbt/`. Lee la capa `raw` de Postgres y arma el modelo dimensional.
Airflow lo corre con el target `prod` (schemas `prod_*`); a mano se usa `dev` (schemas `dev_*`). Cómo correrlo: [guia-de-ejecucion.md](guia-de-ejecucion.md#2-dbt-a-mano).

## Linaje

```
raw.station_status_historical ─┐
raw.station_status_api ────────┴─► stg_estados_estacion ─► int_disponibilidad_hora ─┐
raw.station_status_api ──────────► stg_estaciones ─► snap_estaciones ─► dim_estaciones ─┤
raw.weather_hourly ──────────────► stg_clima ───────────► dim_clima_hora ───────────────┼─► fct_disponibilidad_hora ─► agg_disponibilidad_estacion_hora
seed feriados ───────────────────► dim_fecha ──────────────────────────────────────────┘
```

## Modelos

| Capa | Modelo | Una fila es | Materialización |
| --- | --- | --- | --- |
| staging | `stg_estados_estacion` | una observación de una estación (histórico y API unidos, en hora de Buenos Aires, sin duplicados) | tabla |
| staging | `stg_clima` | una hora de clima | vista |
| staging | `stg_estaciones` | una estación, con sus atributos actuales | vista |
| intermediate | `int_disponibilidad_hora` | una estación en una hora, con conteos | ephemeral (no se guarda) |
| snapshot | `snap_estaciones` | una versión de una estación (SCD tipo 2: nombre y capacidad) | tabla con historia |
| seed | `feriados` | un feriado argentino de 2026 | tabla |
| marts | `dim_estaciones` | una versión de una estación, con `vigente_desde`, `vigente_hasta` y `es_actual` | tabla |
| marts | `dim_fecha` | un día (día de la semana, fin de semana, feriado) | tabla |
| marts | `dim_clima_hora` | una hora de clima, con `llueve` | tabla |
| marts | `fct_disponibilidad_hora` | una estación en una hora, con conteos | incremental |
| marts | `agg_disponibilidad_estacion_hora` | una estación, hora del día y lluvia sí/no, con los porcentajes | tabla |

La tabla `agg_disponibilidad_estacion_hora` responde la pregunta del proyecto: qué estaciones se quedan sin bicis
o sin lugares, a qué hora y cuánto cambia si llueve.

## Cómo se conectan

- **Hecho → dimensiones:** `fct_disponibilidad_hora` tiene `estacion_key` (la versión de la estación vigente en esa hora), `fecha_key` y `clima_key`.
- **Claves sustitutas:** `estacion_key` es un hash (md5) de `estacion_id` + `dbt_valid_from`; `clima_key` es `aaaammddhh`.
- **Incremental:** el hecho solo procesa filas con `cargado_en` posterior a lo ya guardado.
- **`fuente`** (en staging): marca si la fila vino del `historico` o de la `api`.

## Tests

| Tipo | Qué hay | Dónde |
| --- | --- | --- |
| Genéricos (en YAML) | `unique`, `not_null`, `relationships`, `accepted_values` sobre claves y columnas clave | `models/**/_*.yml` |
| Genéricos propios | `combinacion_unica`, `es_no_negativo`, `es_porcentaje` | `tests/generic/` |
| Singulares (SQL) | el hecho cubre todas las observaciones de staging; el agregado es coherente con el hecho | `tests/assert_*.sql` |
| Unit tests | deduplicación y pase a hora BA; porcentajes como cociente de sumas; feriados y fines de semana | `_staging.yml`, `_marts.yml` |
| Contrato | `agg_disponibilidad_estacion_hora` fija nombres y tipos de columnas | `_marts.yml` |
| Freshness | alerta si las tablas raw dejan de actualizarse | `_sources.yml` |

Los resultados de los tests que fallan se guardan en el schema `*_test_failures` para poder inspeccionarlos.

## Variables y macros

| Qué | Para qué |
| --- | --- |
| `fecha_desde`, `fecha_hasta` | Rango de `dim_fecha` (arranca el 2025-12-31 porque las primeras horas de enero en UTC son diciembre en Buenos Aires) |
| `umbral_lluvia_mm` | A partir de cuántos mm se considera que "llueve" |
| `a_hora_ba(col)` | Pasa un timestamp UTC a hora de Buenos Aires |
| `limpiar_texto(col)` | Mayúsculas y espacios repetidos colapsados |
