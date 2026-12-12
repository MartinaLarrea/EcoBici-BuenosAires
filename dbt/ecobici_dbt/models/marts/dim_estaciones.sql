-- Dimensión de estaciones con historia (SCD tipo 2), a partir del snapshot.
-- La primera versión de cada estación se considera vigente desde siempre, para que los hechos
-- anteriores a la primera corrida del snapshot también encuentren su estación.
with versiones as (

    select
        *,
        row_number() over (partition by estacion_id order by dbt_valid_from) as n_version
    from {{ ref('snap_estaciones') }}

)

select
    md5(estacion_id || '|' || dbt_valid_from::text)             as estacion_key,
    estacion_id,
    nombre,
    capacidad,
    latitud,
    longitud,
    case when n_version = 1 then timestamp '1900-01-01'
         else dbt_valid_from end                                as vigente_desde,
    coalesce(dbt_valid_to, timestamp '9999-12-31')              as vigente_hasta,
    dbt_valid_to is null                                        as es_actual
from versiones
