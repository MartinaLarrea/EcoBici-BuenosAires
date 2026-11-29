# Datos: fuentes, estructura y decisiones

## Decisión: histórico + tiempo real

La API de CityBikes solo muestra el estado actual. Para analizar varios meses se suma el histórico mensual que publica el mismo proyecto.

| Fuente | Para qué | Frecuencia | Forma del dato |
| --- | --- | --- | --- |
| Histórico ([data.citybik.es](https://data.citybik.es/)) | Carga inicial y backfill | Un archivo por mes | Una fila por cambio en una estación |
| API ([CityBikes](https://docs.citybik.es/api/)) | Datos nuevos | Cada 15 minutos (previsto) | Una foto de todas las estaciones |
| [Open-Meteo](https://open-meteo.com/) | Clima | Por hora (previsto) | Pendiente |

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

Archivos `stations_AAAAMMDDTHHMMSSZ.parquet`, en `data/raw/citybikes/date=AAAA-MM-DD/`. Los genera `ecobici.extract`.

**No es la respuesta cruda.** Al guardar:

- Se deja una fila por estación y solo las columnas de la tabla.
- Se renombran campos (`id` a `station_id`, `slots` a `capacity`, entre otros).
- Las fechas se convierten a fecha y hora en UTC.
- Se agrega `extracted_at`.
- Se descartan `payment`, `payment-terminal`, `post_code`, `altitude`, `rental_uris`, `virtual`, `normal_bikes` y los datos generales de la red.

El JSON original no se guarda.

| Columna | Contenido |
| --- | --- |
| `station_id` | ID de la estación |
| `station_uid` | Número de estación |
| `name`, `address` | Nombre y dirección |
| `latitude`, `longitude` | Ubicación |
| `capacity` | Anclajes totales |
| `free_bikes` | Bicis disponibles |
| `empty_slots` | Lugares libres |
| `is_renting`, `is_returning` | Si permite retirar y devolver |
| `api_timestamp` | Momento registrado por CityBikes (UTC) |
| `last_updated` | Último reporte de la estación (UTC, asumido) |
| `extracted_at` | Momento de la extracción (UTC) |

De las 390 estaciones de la foto del 29/11/2026, 389 aparecen en el histórico de octubre.

## Estructura normalizada (propuesta, todavía sin implementar)

| Columna normalizada | Histórico | API |
| --- | --- | --- |
| `station_id` | `id` | `station_id` |
| `station_uid` | `nuid` | `station_uid` |
| `name` | `name` | `name` |
| `address` | `extra.address` | `address` |
| `latitude`, `longitude` | igual | igual |
| `capacity` | `extra.slots` | `capacity` |
| `free_bikes` | `bikes` | `free_bikes` |
| `empty_slots` | `free` | `empty_slots` |
| `is_renting` | `extra.renting` | `is_renting` |
| `is_returning` | `extra.returning` | `is_returning` |
| `measured_at` (UTC) | `timestamp` | `api_timestamp` |
| `last_updated` (UTC) | `extra.last_updated` | `last_updated` |
| `source` | `historical` | `api` |

## Pendiente de definir

- Clave única de una medición.
- Si de la API se guardan todas las fotos o solo los cambios.
- Tablas finales del modelo.

## Cuidados al analizar

En el histórico hay una fila por cambio. Para medir cuánto tiempo estuvo vacía una estación hay que ponderar por duración, no contar filas.

## Archivos de datos y Git

La carpeta `data/` no se sube al repositorio. El histórico se descarga a mano desde data.citybik.es (`by-network/AAAA/`); automatizar la descarga está pendiente.

El mes en curso no está en el histórico: se publica después de que termina.

## Atribución

Bike-share data by CityBikes contributors and available from https://data.citybik.es. Licencia [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
