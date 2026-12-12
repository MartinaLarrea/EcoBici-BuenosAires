-- Hecho: 1 fila = 1 estación en 1 hora (snapshot periódico).
-- Guarda conteos y sumas (aditivos); los porcentajes se calculan en agg_*.
-- Incremental: en cada corrida recalcula solo las horas que recibieron observaciones nuevas.
{{
    config(
        materialized='incremental',
        unique_key='disponibilidad_key'
    )
}}

with horas as (

    select *
    from {{ ref('int_disponibilidad_hora') }}
    {% if is_incremental() %}
    where cargado_en > (select max(cargado_en) from {{ this }})
    {% endif %}

)

select
    md5(horas.estacion_id || '|' || horas.hora_inicio::text)     as disponibilidad_key,
    dim.estacion_key,
    to_char(horas.hora_inicio, 'YYYYMMDD')::int                  as fecha_key,
    extract(hour from horas.hora_inicio)::int                    as hora,
    to_char(horas.hora_inicio, 'YYYYMMDDHH24')::bigint           as clima_key,
    horas.obs_total,
    horas.obs_sin_bicis,
    horas.obs_sin_lugares,
    horas.suma_bicis,
    horas.suma_lugares_libres,
    horas.cargado_en
from horas
left join {{ ref('dim_estaciones') }} as dim
    on dim.estacion_id = horas.estacion_id
   and horas.hora_inicio >= dim.vigente_desde
   and horas.hora_inicio <  dim.vigente_hasta
