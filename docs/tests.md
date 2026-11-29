# Tests

```bash
uv run pytest -v
```

Son tests unitarios: usan datos inventados, sin internet ni archivos.

| Test | Qué comprueba | Qué error ataja |
| --- | --- | --- |
| `test_usa_valores_por_defecto` | Sin variable de entorno se usa `ecobici-buenos-aires` | Cambiar sin querer la red por defecto |
| `test_lee_variables_de_entorno` | `CITYBIKES_NETWORK` reemplaza el valor por defecto | Dejar la red fija en el código |
| `test_una_fila_por_estacion_con_fechas_en_utc` | Una estación da una fila, con ID, capacidad, bicis y fechas en UTC | Mapear mal una columna o romper la lectura de `+00:00Z` |
| `test_campos_extra_faltantes_quedan_vacios` | Si faltan datos opcionales, quedan vacíos | Que el pipeline se caiga por un campo ausente |
| `test_falla_si_no_hay_estaciones` | Una respuesta sin estaciones lanza error | Guardar una foto vacía como válida |

## Cuándo corren

A mano con el comando de arriba, y en el CI en cada Pull Request. Un test que falla deja el CI en rojo.

## Qué no cubren todavía

- La llamada a la API (`fetch_network`).
- La escritura del Parquet (`save_parquet`).
- Valores inválidos, como bicis negativas.
- La carga sin duplicados, que todavía no existe.
