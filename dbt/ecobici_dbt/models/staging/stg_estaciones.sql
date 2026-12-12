-- Una fila por estación, con sus atributos según la última observación.
-- Es la entrada del snapshot: cada vez que cambia el nombre o la capacidad, el snapshot
-- guarda una versión nueva.
select distinct on (estacion_id)
    estacion_id,
    nombre,
    capacidad,
    latitud,
    longitud,
    observado_en_utc as ultima_observacion_utc
from {{ ref('stg_estados_estacion') }}
order by estacion_id, observado_en_utc desc
