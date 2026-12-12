# Carga a Redshift

La última tarea de `ecobici_tiempo_real` (`cargar_a_redshift`) copia a Redshift el resultado de dbt.
Código: `src/ecobici/redshift.py`.

## Qué se sube

| Tabla | Filas aprox. | Para qué |
| --- | --- | --- |
| `agg_disponibilidad_estacion_hora` | ~20 mil | Responde la pregunta del proyecto |
| `dim_estaciones` | ~420 | Estaciones con su historia (SCD2) |
| `dim_fecha` | 366 | Calendario con feriados |
| `dim_clima_hora` | ~8.700 | Clima por hora |

`fct_disponibilidad_hora` (1,6 millones de filas) se queda en Postgres: subirlo con `INSERT` sería muy lento.
Lo correcto es un `COPY` desde S3, que queda como mejora.

## Cómo funciona

1. Espera a que terminen los modelos y los tests de dbt: si un test falla, no se carga nada.
2. Lee cada tabla de `prod_marts` en Postgres.
3. En una sola transacción por tabla: `DROP TABLE IF EXISTS`, `CREATE TABLE` e `INSERT` en tandas de 500 filas.
4. Cuenta las filas en Redshift y falla si no coinciden con las enviadas.

Se puede repetir sin miedo: cada corrida deja las tablas iguales, sin duplicar. Si algo falla, la transacción se revierte y queda la versión anterior.

## Configuración

Variables de entorno (en `.env` o como secrets del Codespace). Los nombres están en [`.env.example`](../.env.example); los valores los da la cátedra.

| Variable | Qué es |
| --- | --- |
| `REDSHIFT_HOST` | Endpoint del cluster |
| `REDSHIFT_PORT` | Puerto (5439 por defecto) |
| `REDSHIFT_DB` | Base de datos |
| `REDSHIFT_USER`, `REDSHIFT_PASSWORD` | Credenciales |
| `REDSHIFT_SCHEMA` | Esquema donde se crean las tablas (empieza con un número, por eso el código lo entrecomilla) |

Si falta alguna, la tarea queda como **skipped** y el resto del DAG sigue normal.

## Cómo verificarlo

Después de una corrida en verde, desde la terminal (sin escribir la contraseña):

```bash
docker compose exec -e PGPASSWORD="$REDSHIFT_PASSWORD" warehouse \
  psql -h "$REDSHIFT_HOST" -p "$REDSHIFT_PORT" -U "$REDSHIFT_USER" -d "$REDSHIFT_DB" \
  -c "select count(*) from \"$REDSHIFT_SCHEMA\".agg_disponibilidad_estacion_hora;"
```

(Las variables salen de tu terminal, no se escribe ninguna contraseña.)

Una segunda corrida tiene que dar el mismo número.
