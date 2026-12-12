-- Una fila por día, con sus atributos ya calculados. Se genera una sola vez.
with dias as (

    select generate_series(
        date '{{ var("fecha_desde") }}',
        date '{{ var("fecha_hasta") }}',
        interval '1 day'
    )::date as fecha

)

select
    to_char(dias.fecha, 'YYYYMMDD')::int                         as fecha_key,
    dias.fecha,
    extract(isodow from dias.fecha)::int                         as dia_semana,
    (array['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'])
        [extract(isodow from dias.fecha)::int]                   as nombre_dia,
    extract(isodow from dias.fecha) >= 6                         as es_fin_de_semana,
    extract(month from dias.fecha)::int                          as mes,
    extract(quarter from dias.fecha)::int                        as trimestre,
    extract(year from dias.fecha)::int                           as anio,
    feriados.fecha is not null                                   as es_feriado,
    feriados.descripcion                                         as nombre_feriado
from dias
left join {{ ref('feriados') }} as feriados
    on feriados.fecha = dias.fecha
