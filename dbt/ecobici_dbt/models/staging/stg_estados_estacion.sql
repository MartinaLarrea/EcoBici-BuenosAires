-- Staging: une el histórico y la API en una sola forma, tipa, pasa a hora de Buenos Aires
-- y deduplica. Una fila por estación y momento observado. Sin lógica de negocio.
-- Es una tabla y no una vista (el default de staging) porque la deduplicación recorre
-- millones de filas y la leen varios modelos y tests: así se calcula una sola vez por corrida.
{{ config(materialized='table') }}

with historico as (

    select
        id                                   as estacion_id,
        {{ limpiar_texto('name') }}          as nombre,
        latitude                             as latitud,
        longitude                            as longitud,
        bikes                                as bicis,
        free                                 as lugares_libres,
        (extra::json ->> 'slots')::int       as capacidad,
        "timestamp"                          as observado_en_utc,
        'historico'                          as fuente,
        loaded_at                            as cargado_en
    from {{ source('raw', 'station_status_historical') }}

),

api as (

    select
        id                                   as estacion_id,
        {{ limpiar_texto('name') }}          as nombre,
        latitude                             as latitud,
        longitude                            as longitud,
        free_bikes                           as bicis,
        empty_slots                          as lugares_libres,
        (extra::json ->> 'slots')::int       as capacidad,
        -- el texto trae una Z de más: "...+00:00Z"
        (replace("timestamp", 'Z', '')::timestamptz at time zone 'UTC') as observado_en_utc,
        'api'                                as fuente,
        loaded_at                            as cargado_en
    from {{ source('raw', 'station_status_api') }}

),

unidas as (

    select * from historico
    union all
    select * from api

),

deduplicado as (

    select
        *,
        row_number() over (
            partition by estacion_id, observado_en_utc
            order by cargado_en desc
        ) as n_fila
    from unidas

)

select
    estacion_id,
    nombre,
    latitud,
    longitud,
    bicis,
    lugares_libres,
    capacidad,
    observado_en_utc,
    {{ a_hora_ba('observado_en_utc') }} as observado_en,
    fuente,
    cargado_en
from deduplicado
where n_fila = 1
  and bicis is not null
  and lugares_libres is not null
