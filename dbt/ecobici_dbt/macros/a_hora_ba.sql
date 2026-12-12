{# Pasa un timestamp sin zona que está en UTC a hora de Buenos Aires (también sin zona). #}
{% macro a_hora_ba(col) %}(({{ col }} at time zone 'UTC') at time zone 'America/Argentina/Buenos_Aires'){% endmacro %}
