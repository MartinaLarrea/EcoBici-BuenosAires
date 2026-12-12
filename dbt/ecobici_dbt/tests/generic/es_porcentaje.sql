{# Test genérico propio: falla si el valor no está entre 0 y 1. #}
{% test es_porcentaje(model, column_name) %}

select *
from {{ model }}
where {{ column_name }} < 0 or {{ column_name }} > 1

{% endtest %}
