-- Test singular: el agregado tiene que sumar lo mismo que el hecho, en las horas con clima.
with agregado as (
    select sum(obs_total) as total from {{ ref('agg_disponibilidad_estacion_hora') }}
),
hecho as (
    select sum(fct.obs_total) as total
    from {{ ref('fct_disponibilidad_hora') }} as fct
    join {{ ref('dim_clima_hora') }} as clima on clima.clima_key = fct.clima_key
)
select agregado.total as total_agregado, hecho.total as total_hecho
from agregado, hecho
where agregado.total <> hecho.total
