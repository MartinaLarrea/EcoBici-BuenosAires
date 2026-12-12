# Datos: fuentes, estructura y decisiones

## Decisión: histórico + tiempo real

La API de CityBikes solo muestra el estado actual. Para analizar varios meses se suma el histórico mensual que publica el mismo proyecto.

| Fuente | Para qué | Frecuencia | Forma del dato |
| --- | --- | --- | --- |
| Histórico ([data.citybik.es](https://data.citybik.es/)) | Carga inicial y backfill | Un archivo por mes | Una fila por cambio en una estación |
| API ([CityBikes](https://docs.citybik.es/api/)) | Datos nuevos | Cada 15 minutos (previsto) | Una foto de todas las estaciones |
| [Open-Meteo](https://open-meteo.com/) | Clima | Por rango de fechas | Una fila por hora |

Las dos fuentes de bicicletas se **normalizan** a una estructura común antes de cargarlas a la base.

## Histórico

Archivos `AAAAMM-ecobici-buenos-aires-stats.parquet`, en `data/historical/`.

| Columna | Tipo | Contenido |
| --- | --- | --- |
| `tag` | texto | Red (`ecobici-buenos-aires`) |
| `id` | texto | ID de la estación |
| `nuid` | texto | Número de estación |
| `name` | texto | Nombre |
| `latitude`, `longitude` | decimal | Ubicación |
| `bikes` | entero | Bicis disponibles |
| `free` | entero | Lugares libres |
| `extra` | texto (JSON) | `slots`, `renting`, `returning`, `last_updated`, `address` y otros |
| `timestamp` | fecha y hora, sin zona | Momento del registro |

Observado en enero–octubre de 2026:

- 4.838.834 filas.
- No hay dos filas seguidas de una estación con las mismas bicis y lugares.
- No hay filas repetidas por `id` + `timestamp`.
- La mediana entre filas de una estación va de 10 a 14 minutos según el mes.
- `timestamp` se interpreta como UTC. Es una inferencia por el patrón de uso (mínimo cerca de las 4 de la mañana de Argentina).

## API (tiempo real)

Archivos `stations_AAAAMMDDTHHMMSSZ.parquet`, en `data/raw/citybikes/date=AAAA-MM-DD/`. Los genera `ecobici.extract`. Una fila por estación, con los nombres y valores originales de la API.

| Columna | Contenido |
| --- | --- |
| `id` | ID de la estación |
| `name` | Nombre |
| `latitude`, `longitude` | Ubicación |
| `timestamp` | Momento registrado por CityBikes, como texto (`...+00:00Z`) |
| `free_bikes` | Bicis disponibles |
| `empty_slots` | Lugares libres |
| `extra` | Texto JSON completo: `uid`, `slots`, `renting`, `returning`, `last_updated`, `address` y demás |
| `extracted_at` | Momento de la extracción (UTC). Es la única columna agregada |

Si la API suma un campo nuevo a una estación, se guarda como otra columna. Los datos generales de la red (nombre, ciudad, empresa) no se guardan.

De las 390 estaciones de la foto del 29/11/2026, 389 aparecen en el histórico de octubre.

## Decisión: guardar los datos crudos

La extracción no limpia, no renombra ni descarta campos de las estaciones. La transformación se hace después, en dbt (ELT).

- **Por qué:** la API no permite pedir datos pasados, así que un campo que no se guarda no se recupera.
- **Ventaja:** si cambia o falla una transformación, se reprocesa desde lo crudo.
- **Costo:** archivos algo más grandes, y el JSON de `extra` hay que interpretarlo en SQL.
- **Antes:** la primera versión elegía columnas y convertía fechas. Los archivos generados con ella tienen otra estructura y no se usan.

## Clima (Open-Meteo)

Archivos `weather_AAAAMMDD_AAAAMMDD.parquet`, en `data/raw/open-meteo/`. Los genera `ecobici.weather`.

| Columna | Contenido |
| --- | --- |
| `time` | Hora (UTC) |
| `temperature_2m` | Temperatura en °C |
| `precipitation` | Precipitación en mm |
| `wind_speed_10m` | Viento en km/h |
| `extracted_at` | Momento de la extracción (UTC) |

Se usa un único punto, el centro de la red (-34.630665, -58.41156), y la API de archivo (`archive-api.open-meteo.com`), que permite pedir fechas pasadas. Los días más recientes pueden llegar con demora o vacíos. Repetir un rango reemplaza su archivo.

## Estructura normalizada

La unión de las dos fuentes se hace en dbt (`stg_estados_estacion`, ver [dbt.md](dbt.md)). Esta tabla muestra la equivalencia entre columnas; el modelo usa nombres en español (`bicis`, `lugares_libres`, `capacidad`, `observado_en_utc`, `fuente`...).

| Columna normalizada | Histórico | API |
| --- | --- | --- |
| `station_id` | `id` | `id` |
| `station_uid` | `nuid` | `extra.uid` |
| `name` | `name` | `name` |
| `address` | `extra.address` | `extra.address` |
| `latitude`, `longitude` | igual | igual |
| `capacity` | `extra.slots` | `extra.slots` |
| `free_bikes` | `bikes` | `free_bikes` |
| `empty_slots` | `free` | `empty_slots` |
| `is_renting` | `extra.renting` | `extra.renting` |
| `is_returning` | `extra.returning` | `extra.returning` |
| `measured_at` (UTC) | `timestamp` | `timestamp`, quitando la `Z` sobrante |
| `last_updated` (UTC) | `extra.last_updated` | `extra.last_updated` |
| `source` | `historical` | `api` |

## Capa raw en Postgres

Los archivos se cargan sin tocar el contenido, con los mismos nombres de columna.
Cada tabla suma dos columnas de control: `source_file` (de qué archivo vino la fila)
y `loaded_at` (cuándo se cargó).

| Tabla (`raw.`) | Origen | Se reemplaza por |
| --- | --- | --- |
| `station_status_historical` | Parquet mensual del histórico | `source_file` |
| `station_status_api` | Foto de la API | `source_file` |
| `weather_hourly` | Clima por hora | `time` (si se repiten horas, queda la última descarga) |

Cómo no duplica: antes de insertar se borran las filas de la misma partición y se
insertan las nuevas, en una sola transacción. Si algo falla, no queda nada a medias.

La clave de una medición (estación + momento) no se fuerza en raw. La deduplicación
entre histórico y API se resuelve en dbt.

## Decisión: fotos de la API

Se guarda cada foto completa (una fila por estación), no solo los cambios. Es lo más simple y no pierde información.

## Cuidados al analizar

En el histórico hay una fila por cambio. Para medir cuánto tiempo estuvo vacía una estación hay que ponderar por duración, no contar filas.

## Archivos de datos y Git

La carpeta `data/` no se sube al repositorio. El histórico se descarga con `ecobici.historical`, que saltea los meses ya descargados.

El mes en curso no está en el histórico: se publica después de que termina.

## Atribución

Bike-share data by CityBikes contributors and available from https://data.citybik.es. Licencia [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
