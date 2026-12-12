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
| `test_crea_las_tres_tablas_raw` | Se crean las tres tablas de la capa raw | Cargar sobre tablas inexistentes |
| `test_crear_dos_veces_no_falla` | Crear las tablas dos veces no da error | Que reiniciar Airflow rompa el DAG |
| `test_mantiene_los_nombres_originales_del_origen` | Las columnas de raw se llaman como en la fuente | Renombrar datos crudos |
| `test_sin_credenciales_da_un_error_claro` | Sin usuario o contraseña el error lo explica | Un error críptico de conexión |
| `test_cargar_dos_veces_el_mismo_archivo_no_duplica` | Recargar un archivo deja las mismas filas | Duplicar al reintentar |
| `test_guarda_de_que_archivo_vino_cada_fila` | Cada fila registra su `source_file` | Perder el origen del dato |
| `test_recargar_un_archivo_no_toca_los_otros` | Reemplazar un archivo no borra los demás | Borrar de más |
| `test_clima_con_horas_repetidas_se_queda_con_lo_nuevo` | Una hora repetida queda con la última descarga | Quedarse con datos viejos |
| `test_load_all_recorre_las_carpetas_y_es_repetible` | Cargar todo es repetible | Duplicar en una recarga completa |
| `test_archivo_con_columnas_distintas_da_un_error_claro` | Un Parquet con otra estructura falla con mensaje claro | Cargar datos mal formados |
| `test_saltea_el_archivo_que_ya_esta_cargado` | Con `skip_loaded` no se recarga lo ya cargado | Recargar millones de filas por nada |

Carga a Redshift (`tests/test_redshift.py`, sin conexión real: usan una conexión de mentira):

| Test | Qué comprueba | Qué error ataja |
| --- | --- | --- |
| `test_sin_variables_no_hay_configuracion` | Sin `REDSHIFT_*` no hay configuración | Intentar conectar sin datos |
| `test_falta_una_variable_no_hay_configuracion` | Con una variable faltante tampoco | Conexión a medio configurar |
| `test_lee_la_configuracion_del_entorno` | Lee host, puerto (5439 por defecto) y esquema | Credenciales fijas en el código |
| `test_entrecomilla_el_esquema_que_empieza_con_numero` | El esquema `2026_...` va entre comillas | Que Redshift rechace el nombre |
| `test_traduce_los_tipos_a_redshift` | Cada tipo de Postgres tiene su equivalente | Tablas con tipos equivocados |
| `test_un_tipo_desconocido_da_un_error_claro` | Un tipo sin equivalente falla con mensaje | Crear una columna con un tipo inventado |
| `test_arma_el_create_y_el_insert` | El SQL generado es el esperado | Errores de sintaxis |
| `test_parte_las_filas_en_tandas` | Las filas se mandan en tandas de 500 | Sentencias demasiado grandes |
| `test_lee_columnas_y_filas_de_la_base` | Se leen columnas y filas de la tabla origen | Perder datos al copiar |
| `test_leer_una_tabla_que_no_existe_da_un_error_claro` | Si dbt no corrió, el error lo explica | Un error críptico |
| `test_reemplazar_borra_crea_e_inserta_en_una_transaccion` | `DROP`, `CREATE` e `INSERT` van en una sola transacción | Dejar la tabla a medias |
| `test_si_el_conteo_no_coincide_falla` | Si Redshift tiene otra cantidad de filas, falla | Dar por buena una carga incompleta |

## Tests de dbt

Se corren con `docker compose run --rm dbt build` (o solo los unit tests con `dbt test --select test_type:unit`)
y, dentro de Airflow, en la tarea final del grupo `transformar_con_dbt`. Qué hay: [dbt.md](dbt.md#tests).

Los unit tests de dbt:

| Test | Qué comprueba |
| --- | --- |
| `test_stg_estados_estacion_une_pasa_a_hora_ba_y_deduplica` | Histórico y API se unen, pasan a hora de Buenos Aires y no quedan duplicados |
| `test_agg_calcula_porcentajes_como_cociente_de_sumas` | 3/8 = 0,375 y no el promedio de porcentajes (0,25) |
| `test_dim_fecha_marca_feriados_y_fin_de_semana` | Los feriados y los fines de semana se marcan bien |

## Cuándo corren

A mano con los comandos de arriba, y en el CI en cada Pull Request (formato, lint, tipos y tests de Python).
Un test que falla deja el CI en rojo.

## Qué no cubren todavía

- Las llamadas reales a las APIs.
- La escritura del Parquet de estaciones (`save_parquet`).
- Valores inválidos, como bicis negativas.
- Los tests de dbt no corren en el CI: se corren a mano y en Airflow.
- La conexión real a Redshift: se comprueba corriendo el DAG (ver [redshift.md](redshift.md)).
