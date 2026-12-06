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

| `test_reintenta_un_error_pasajero` | Tras un 503 vuelve a pedir | Fallar por un problema momentáneo |
| `test_se_rinde_despues_de_tres_intentos` | Con errores seguidos, falla al tercero | Reintentar sin fin |
| `test_no_reintenta_un_404` | Un 404 falla enseguida | Insistir en algo que no se va a arreglar |
| `test_una_fila_por_hora_con_nombres_originales` | El clima queda como llega | Modificar la capa cruda |
| `test_falla_si_no_hay_horas` | Una respuesta vacía da error | Guardar un archivo vacío |
| `test_repetir_el_rango_no_duplica` | Dos corridas dejan un archivo | Duplicar al re-ejecutar |
| `test_baja_el_mes_una_sola_vez` | La segunda corrida no descarga | Bajar de nuevo lo que ya está |
| `test_si_la_descarga_falla_no_queda_archivo` | Un error no deja un Parquet | Dar por descargado un mes que falló |

## Cuándo corren

A mano con el comando de arriba, y en el CI en cada Pull Request. Un test que falla deja el CI en rojo.

## Qué no cubren todavía

- Las llamadas reales a las APIs.
- La escritura del Parquet de estaciones (`save_parquet`).
- Valores inválidos, como bicis negativas.
- La carga sin duplicados, que todavía no existe.
