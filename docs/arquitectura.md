# Arquitectura

## Flujo completo

```
CityBikes (API)  ──┐                                         ┌─► dim_estaciones
CityBikes (histórico mensual) ──┤                            ├─► dim_fecha
Open-Meteo (clima) ─┘                                        ├─► dim_clima_hora
        │                                                    │
        ▼                                                    ▼
   Parquet (data/)  ──►  Postgres: raw  ──►  dbt: staging ─► intermediate ─► marts
   extracción            carga               limpieza        agregación       fct_disponibilidad_hora
   (Python)              (Python)            (dbt)           (dbt)            agg_disponibilidad_estacion_hora
```

Todo corre dentro de Airflow, en Docker. Al final, una tarea sube a Redshift la tabla agregada y las dimensiones ([redshift.md](redshift.md)).

| Etapa | Qué pasa | Dónde |
| --- | --- | --- |
| Extracción | Se piden los datos y se guardan **sin modificar** en Parquet | `src/ecobici/extract.py`, `historical.py`, `weather.py` |
| Carga (raw) | Los Parquet entran a Postgres tal cual, con dos columnas de control | `src/ecobici/load.py`, `db.py` |
| Transformación | dbt limpia, une las fuentes y arma el modelo dimensional | `dbt/ecobici_dbt/` |
| Carga final | Se reemplazan en Redshift la tabla agregada y las dimensiones | `src/ecobici/redshift.py` |
| Orquestación | Airflow ejecuta todo en orden y reintenta lo que falla | `dags/` |

Es ELT: primero se guarda lo crudo y la limpieza se hace después, en SQL. Por qué: [decisiones.md](decisiones.md).

## Los DAGs

| DAG | Cuándo corre | Qué hace |
| --- | --- | --- |
| `ecobici_historico` | Al levantar y el día 20 de cada mes | Baja los meses ya publicados y el clima pasado, y los carga a `raw`. Una tarea de carga por mes |
| `ecobici_tiempo_real` | Cada hora | `crear_tablas` → (cargar estaciones, cargar clima) → grupo `transformar_con_dbt` → `cargar_a_redshift` |

Dentro de `transformar_con_dbt`, [Cosmos](https://astronomer.github.io/astronomer-cosmos/) convierte el proyecto de dbt en
tareas de Airflow: una por modelo, seed y snapshot, y **una al final que corre todos los tests**.
Si un test falla, esa tarea falla y `cargar_a_redshift` no corre: el dato malo no llega al destino.

## Idempotencia: repetir una corrida no duplica nada

- **Archivos:** el nombre incluye la hora del intervalo (`data_interval`), así que repetir una corrida pisa el mismo archivo.
- **Carga a raw:** antes de insertar se borran las filas de la misma partición (`source_file`, o `time` en el clima) y se insertan las nuevas, en una sola transacción. Si algo falla no queda nada a medias.
- **Meses del histórico:** si un mes ya está cargado, se saltea.
- **dbt:** el snapshot y el hecho incremental solo agregan lo nuevo; si no hay datos nuevos, una segunda corrida inserta 0 filas.
- **Redshift:** cada tabla se reemplaza completa dentro de una transacción (`DROP` + `CREATE` + `INSERT`), así que repetir la carga deja lo mismo.

## Reintentos y errores

| Nivel | Qué pasa si falla |
| --- | --- |
| Pedidos HTTP (`src/ecobici/http.py`) | 3 intentos ante errores pasajeros (por ejemplo un 503); un 404 falla enseguida |
| Tareas de Airflow | `retries=3` en los dos DAGs (1 minuto de espera en tiempo real, 2 en histórico) |
| Descargas | Si una descarga falla no queda un archivo a medias, así que el mes no se da por descargado |
| Tests de dbt | Fallan la tarea final y frenan lo que sigue |
| Carga a Redshift | Si falla, la transacción se revierte y queda la tabla anterior; Airflow reintenta |

## Capas de dbt

Ver el detalle de cada modelo en [dbt.md](dbt.md). Resumen:

| Capa | Materialización | Para qué |
| --- | --- | --- |
| staging | vista (`stg_estados_estacion` es tabla) | Limpiar y unificar cada fuente |
| intermediate | ephemeral (no se guarda) | Pasos de cálculo intermedios |
| snapshot | tabla con historia (SCD2) | Guardar cambios de nombre y capacidad de las estaciones |
| marts | tabla / incremental | Modelo estrella y tabla final que responde la pregunta |

## Infraestructura (Docker Compose)

| Servicio | Qué es |
| --- | --- |
| `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor` | Airflow 3 con LocalExecutor (sin Redis ni Celery) |
| `airflow-init` | Prepara la base de metadatos al levantar |
| `postgres` | Base de metadatos de Airflow |
| `warehouse` | Base de datos del proyecto (capa raw y marts), puerto 5433 |
| `dbt` | Servicio opcional para correr comandos de dbt a mano (`docker compose run --rm dbt ...`) |

La imagen (`Dockerfile`) instala las librerías del proyecto, Cosmos y dbt en un entorno virtual aparte
(para que sus dependencias no choquen con las de Airflow).
