-- Una fila por hora de clima (hora de Buenos Aires). "llueve" usa el umbral de dbt_project.yml.
select
    to_char(hora_ba, 'YYYYMMDDHH24')::bigint                     as clima_key,
    fecha,
    hora,
    temperatura,
    precipitacion_mm,
    viento_kmh,
    precipitacion_mm >= {{ var('umbral_lluvia_mm') }}            as llueve
from {{ ref('stg_clima') }}
