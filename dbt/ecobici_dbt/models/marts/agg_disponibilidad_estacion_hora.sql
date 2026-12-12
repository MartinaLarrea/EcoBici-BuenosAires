-- Tabla que consume el tablero (y la que sube a Redshift): por estación, hora del día y
-- si llovía. Responde: ¿qué estaciones se quedan sin bicis o sin lugares, a qué hora y
-- cuánto cambia con lluvia? Solo incluye horas que tienen dato de clima.
-- Los porcentajes son cociente de sumas (no promedio de porcentajes).
with base as (

    select
        dim.estacion_id,
        fct.hora,
        clima.llueve,
        fct.fecha_key,
        fct.obs_total,
        fct.obs_sin_bicis,
        fct.obs_sin_lugares,
        fct.suma_bicis
    from {{ ref('fct_disponibilidad_hora') }} as fct
    join {{ ref('dim_estaciones') }}  as dim   on dim.estacion_key = fct.estacion_key
    join {{ ref('dim_clima_hora') }}  as clima on clima.clima_key  = fct.clima_key

),

actual as (

    select estacion_id, nombre
    from {{ ref('dim_estaciones') }}
    where es_actual

)

select
    base.estacion_id,
    actual.nombre,
    base.hora,
    base.llueve,
    count(distinct base.fecha_key)                                          as dias_observados,
    sum(base.obs_total)::bigint                                             as obs_total,
    sum(base.obs_sin_bicis)::bigint                                         as obs_sin_bicis,
    sum(base.obs_sin_lugares)::bigint                                       as obs_sin_lugares,
    (sum(base.obs_sin_bicis)::double precision   / sum(base.obs_total))     as pct_sin_bicis,
    (sum(base.obs_sin_lugares)::double precision / sum(base.obs_total))     as pct_sin_lugares,
    (sum(base.suma_bicis)::double precision      / sum(base.obs_total))     as bicis_promedio
from base
join actual using (estacion_id)
group by base.estacion_id, actual.nombre, base.hora, base.llueve
