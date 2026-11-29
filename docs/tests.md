# Tests

```bash
uv run pytest -v
```

Son tests unitarios: usan datos inventados, sin internet ni archivos.

| Test | Qué comprueba | Qué error ataja |
| --- | --- | --- |
| `test_usa_valores_por_defecto` | Sin variable de entorno se usa `ecobici-buenos-aires` | Cambiar sin querer la red por defecto |
| `test_lee_variables_de_entorno` | `CITYBIKES_NETWORK` reemplaza el valor por defecto | Dejar la red fija en el código |
| `test_conserva_nombres_y_valores_originales` | La fila mantiene los campos tal como llegan y suma `extracted_at` | Renombrar o modificar datos en la capa cruda |
| `test_extra_se_guarda_completo` | El JSON de `extra` conserva todas las claves, también las nuevas | Perder campos |
| `test_sin_extra_queda_un_objeto_vacio` | Sin `extra`, se guarda `{}` | Que el pipeline se caiga por un campo ausente |
| `test_falla_si_no_hay_estaciones` | Una respuesta sin estaciones lanza error | Guardar una foto vacía como válida |

## Cuándo corren

A mano con el comando de arriba, y en el CI en cada Pull Request. Un test que falla deja el CI en rojo.

## Qué no cubren todavía

- La llamada a la API (`fetch_network`).
- La escritura del Parquet (`save_parquet`).
- Valores inválidos, como bicis negativas.
- La carga sin duplicados, que todavía no existe.
