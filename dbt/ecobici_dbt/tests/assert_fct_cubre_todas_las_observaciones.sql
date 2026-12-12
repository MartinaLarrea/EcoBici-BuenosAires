-- Test singular: cada observación de staging tiene que estar contada en el hecho.
-- Si la consulta devuelve filas, el test falla.
with hecho as (
    select sum(obs_total) as total from {{ ref('fct_disponibilidad_hora') }}
),
staging as (
    select count(*) as total from {{ ref('stg_estados_estacion') }}
)
select hecho.total as total_hecho, staging.total as total_staging
from hecho, staging
where hecho.total <> staging.total
