-- Staging: una fila por hora de clima, en hora de Buenos Aires.
with fuente as (

    select
        *,
        row_number() over (partition by "time" order by extracted_at desc) as n_fila
    from {{ source('raw', 'weather_hourly') }}

),

con_hora as (

    select
        {{ a_hora_ba('"time"::timestamp') }} as hora_ba,
        temperature_2m                      as temperatura,
        precipitation                       as precipitacion_mm,
        wind_speed_10m                      as viento_kmh
    from fuente
    where n_fila = 1

)

select
    hora_ba,
    hora_ba::date                           as fecha,
    extract(hour from hora_ba)::int         as hora,
    temperatura,
    precipitacion_mm,
    viento_kmh
from con_hora
