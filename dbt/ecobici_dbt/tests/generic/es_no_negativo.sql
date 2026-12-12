{# Test genérico propio: falla si hay valores negativos. #}
{% test es_no_negativo(model, column_name) %}

select *
from {{ model }}
where {{ column_name }} < 0

{% endtest %}
