# Decisiones de diseño

## Datos y fuentes

- **Histórico + API en tiempo real.** La API de CityBikes solo muestra el estado actual, así que se suma el histórico mensual del mismo proyecto. Se normalizan a una estructura común (ver [datos.md](datos.md)).
- **Datos crudos primero (ELT).** La extracción no limpia ni descarta campos. La API no permite pedir el pasado: un campo que no se guarda no se recupera. Si falla una transformación, se reprocesa desde lo crudo.
- **Los datos no se versionan en Git.** `data/` está ignorado; el histórico se vuelve a bajar con `ecobici.historical`.
- **Hueco inevitable.** Si Airflow está apagado, las horas sin foto de la API no se pueden recuperar. El histórico mensual cubre los meses anteriores.
- **Clima con 5 días de atraso.** Se pide cuando Open-Meteo ya tiene datos definitivos, y cada corrida vuelve a pedir los últimos 3 días para completar huecos.

## Tiempo y granularidad

- **Horas en hora de Buenos Aires.** Las fuentes vienen en UTC y la pregunta es "a qué hora del día"; la conversión se hace una sola vez, en staging.
- **Una fila = estación × hora.** El clima solo existe por hora y las estaciones se miden cada ~15 minutos. Cada observación se une con el clima de la hora en que cayó.
- **Cada corrida procesa un intervalo (`data_interval`)** y es repetible: el archivo lleva el nombre de la hora del intervalo y la carga reemplaza sus filas.

## Modelo dimensional

- **Esquema estrella.** Hecho `fct_disponibilidad_hora` con las dimensiones `dim_estaciones`, `dim_fecha` y `dim_clima_hora`.
- **Medidas aditivas en el hecho.** Se guardan conteos y sumas; los porcentajes se calculan en la tabla agregada como cociente de sumas, porque promediar porcentajes da un resultado distinto (hay un unit test que lo comprueba).
- **SCD tipo 2 en estaciones.** `snap_estaciones` guarda la historia de nombre y capacidad (202 estaciones cambiaron su capacidad). Registra cambios desde su primera corrida; la primera versión de cada estación se considera vigente desde siempre.
- **Feriados como seed.** Los feriados de Argentina 2026 son un CSV chico y estable, versionado y revisable.
- **Llueve = precipitación ≥ 0,1 mm.** El umbral es una variable de dbt (`umbral_lluvia_mm`).
- **Nombres normalizados** a mayúsculas sin espacios repetidos: `initcap` rompía casos como "Pacífico II".

## dbt y Airflow

- **`stg_estados_estacion` es tabla, no vista.** La deduplicación recorre ~4,8 millones de filas y la leen varios modelos y tests: como vista, cada uno la recalculaba (la corrida bajó de ~150 s a ~50 s).
- **Cosmos con los tests al final (`AFTER_ALL`).** Con un test por modelo, los tests que cruzan varios modelos corrían antes de que existieran las tablas y fallaban. Además, así un test fallido frena la carga posterior.
- **dbt en un entorno virtual aparte** dentro de la imagen, para no mezclar dependencias con Airflow.
- **LocalExecutor.** Alcanza para este volumen y evita Redis y Celery.

## Redshift

- **Se sube la capa de consulta, no el hecho.** Van la tabla agregada y las dimensiones (~20 mil filas). El hecho (1,6 millones) se queda en Postgres: con `INSERT` sería muy lento y lo correcto es un `COPY` desde S3.
- **Se reemplaza la tabla completa** en una transacción en vez de hacer upserts: son pocas filas, es idempotente y se adapta solo si cambia el esquema.
- **La carga va después de los tests de dbt**, así un dato que no pasa los tests no llega al destino.
- **Sin variables `REDSHIFT_*` la tarea se saltea**, para que el proyecto funcione igual en una máquina sin acceso a Redshift.

## Seguridad

- Ninguna contraseña está en el repo: todo va por variables de entorno (`.env`, o secrets de Codespaces) y `.env.example` solo tiene los nombres.
