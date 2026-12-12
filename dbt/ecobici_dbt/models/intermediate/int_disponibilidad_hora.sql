-- Agrupa las observaciones (cada ~15 min) a una fila por estación y hora de Buenos Aires.
-- Guarda los componentes (conteos y sumas), no los porcentajes: los porcentajes no se pueden
-- sumar, se calculan al final como cociente de sumas.
-- Es ephemeral: dbt no crea tabla ni vista, pega este SQL como un WITH en quien lo usa.
select
    estacion_id,
    date_trunc('hour', observado_en)                  as hora_inicio,
    count(*)                                          as obs_total,
    count(*) filter (where bicis = 0)                 as obs_sin_bicis,
    count(*) filter (where lugares_libres = 0)        as obs_sin_lugares,
    sum(bicis)                                        as suma_bicis,
    sum(lugares_libres)                               as suma_lugares_libres,
    max(cargado_en)                                   as cargado_en
from {{ ref('stg_estados_estacion') }}
group by estacion_id, date_trunc('hour', observado_en)
