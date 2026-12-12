{# Saca espacios de más y pasa a mayúsculas: " 142 - armenia  " -> "142 - ARMENIA".
   Así un cambio de mayúsculas o de espacios no cuenta como un cambio de nombre. #}
{% macro limpiar_texto(col) %}upper(regexp_replace(trim({{ col }}), '\s+', ' ', 'g')){% endmacro %}
