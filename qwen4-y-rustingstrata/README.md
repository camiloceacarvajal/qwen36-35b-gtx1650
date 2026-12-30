# RustingStrata y Qwen4 en la GTX 1650 de 4 GB

Mediciones del 25 al 28 de diciembre de 2026 en el mismo notebook del [README principal](../README.md): GTX 1650 de 4 GB, Ryzen 5 4600H y 32 GB de RAM. Motor: [RustingStrata](https://github.com/RustingStudio/RustingStrata) 1.8.8, salvo en la [actualización a la 1.9.1](#actualización-29-12-rustingstrata-191). Uses RustingStrata by Vasyl Trefilov.

## Qwen3.6: el mismo archivo, otro motor

Texto de unos 7.400 tokens, 256 de respuesta, temperatura 0, sin pensar. Medianas:

| Motor y opciones | Escribe (tok/s) | Lee (tok/s) | Mediciones |
|---|---|---|---|
| llama.cpp v1.2.0, opciones de `arrancar.sh` | 27,4 | 284 | 9 |
| llama.cpp b13712, mismas opciones | 27,4 | 282 | 6 |
| RustingStrata, `--chunk 2048` | 29,5 | 331 | 3 |
| + `--vram-margin 256` | 32,6 | 336 | 3 |
| **+ `--kv q8`** | **34,4** | **340** | 3 |

En seis tareas distintas de 400 tokens salió igual: 34,5 contra 28,5. En 120 preguntas de datos acertó 80 con cada motor (dos cambiaron a favor y dos en contra).

Lo que empeoró, siempre con `--vram-margin 256`: `--kv-host all` bajó a 18,1; `--pin`, a 23,1; `--chunk dynamic` leyó a 436, pero escribió a 30,8. Con un margen de 128 bajó a 30,5.

## Qwen4: 38,4 GB en un PC con 32 GB de RAM

Archivo Q3_K de [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF). Mediana de seis tareas de 400 tokens:

| Opciones | Escribe (tok/s) | Lee (tok/s) |
|---|---|---|
| Las mismas de Qwen3.6 | 26,4 | 340 |
| `--kv-host all --chunk 1024` | 27,9 | 284 |
| **+ `--mtp 1`** | **32,3** | 282 |
| Qwen3.6 el mismo día, para comparar | 33,0 | 296 |

- MTP predice un token por adelantado; se aceptó el 75,8 % a temperatura 0.
- Aquí `--kv-host all` ayuda, al revés que en Qwen3.6, porque libera memoria de video para el resto. `--chunk 1024` sin esa opción no cargó.
- La tabla usa `--vram-margin 256`. **Con la 1.8.8 conviene quitarlo en uso normal:** con esa opción y herramientas dio error 500 dos veces; sin ella, ninguna falla en 146 preguntas. La 1.9.1 no falló.

## Actualización 29-12: RustingStrata 1.9.1

Mismas opciones en las dos versiones y mensajes cortos, salvo en la fila de seis tareas. Medianas:

| Prueba | 1.8.8 (tok/s) | 1.9.1 (tok/s) |
|---|---|---|
| Qwen4 sin `--vram-margin`, 3 textos de 256 tokens | 32,6 (93 expertos en la tarjeta) | 29,7 y 30,3 (11 expertos) |
| Qwen4 con `--vram-margin 384` | — | 31,1 (82) |
| Qwen4 con `--vram-margin 256` | — | 32,6 (187) |
| Qwen4, seis tareas de 400 tokens (1.8.8 sin margen, 1.9.1 con 256) | 30,8 | 31,3 |
| Qwen3.6 con `--kv q8 --chunk 2048 --vram-margin 256`, dos corridas | 36,4 y 36,9 (400) | 33,4 y 35,6 (369) |

- **Con Qwen4, agrega `--vram-margin 256`.** Sin esa opción la 1.9.1 deja menos expertos en la tarjeta y escribe más lento.
- **Error 500:** con margen 256 y herramientas, la 1.8.8 falló en la quinta pregunta por falta de memoria de video. La 1.9.1 respondió 48 preguntas sin fallas.
- **Qwen3.6 escribe cerca de 6 % menos** con la 1.9.1. Son dos corridas por versión: es un indicio.
- Un resultado parecido con otra tarjeta está en el reporte [656](https://github.com/RustingStudio/RustingStrata/issues/656).

## ¿Cuál programa mejor?

22 encargos de Python con pruebas ocultas, cada uno hecho dos veces por modelo. Si el programa falla, el modelo ve el error y tiene una sola oportunidad de corregir.

| | Qwen3.6 | Qwen4 |
|---|---|---|
| Resueltos al primer intento | 17/44 | 26/44 |
| Resueltos con la corrección | 24/44 | **33/44** |
| Tiempo total | 43 min | 27 min |

Por encargo, Qwen4 fue mejor en 7, Qwen3.6 en 1 y empataron en 14 (p = 0,07). **La ventaja es probable, no demostrada.** Ninguno resolvió `gms` ni `eventos`.

```bash
cd programacion
python3 examen.py ref                                      # comprueba las 22 soluciones de referencia, sin modelo
python3 examen.py mimodelo http://127.0.0.1:8110 1 2       # nombre, servidor y semillas
python3 analizar.py                                        # resume los resultados publicados
```

Los programas del modelo corren aislados con el [ejecutor de `prueba-pensar/`](../prueba-pensar/ejecutar_python.py), que necesita Linux. En `res/` están el resultado, el tiempo y los tokens de cada intento, sin el texto de las respuestas. En el encargo `sql_ultimo` cambiamos los códigos del ejemplo por letras después de medir; el problema es el mismo.

## Preguntas de cálculo y herramientas

40 preguntas propias de respuesta exacta, sin pensar. No están publicadas.

| | Aciertos |
|---|---|
| Qwen3.6 / Qwen4, sin herramientas | 23/40 / 25/40 (empate, p = 0,79) |
| Qwen4 con Python | 35/40 (p = 0,006 contra no tenerlo) |
| Otra tanda, los dos con Python | 35/40 y 35/40 |

**Darle Python ayudó mucho más que cambiar de modelo.** Un detalle de Qwen4: escribe mal los nombres de herramienta que empiezan por «buscar» (primera llamada válida en 8 de 24). Con `search_reports` o `informes_buscar`, 24 de 24.

## Arrancar

```bash
STRATA=/ruta/rustingstrata MODELO=/ruta/modelo.gguf ../scripts/arrancar-rustingstrata.sh qwen4   # o qwen36
```

- **Versión:** la 1.8.9 no parte en esta tarjeta ([636](https://github.com/RustingStudio/RustingStrata/issues/636)). La 1.9.1 sí parte.
- **NVRTC:** 1.8.8 necesita la 12.9; la 1.9.1 la probamos solo con esa. Si el sistema trae una anterior, indica la carpeta con `NVRTC=`.
- **Primera partida:** compila durante unos 5 minutos y medio. Al partir también consulta GitHub.
- **`--auto-unload`:** avisa que descargó el modelo, pero dejó unos 3.370 MiB ocupados. Para liberar la tarjeta hay que cerrar el proceso.

## Límites

- Un solo PC y pocas repeticiones. En las comparaciones entre modelos cambian el modelo y el formato a la vez.
- Los encargos de programación los escribimos nosotros: sirven para comparar estos dos modelos, no contra pruebas publicadas.
- [`velocidad.csv`](velocidad.csv) trae las 135 mediciones de las tablas de velocidad. Se publican sin el texto usado; la columna de lectura queda vacía cuando el mensaje era corto o ya estaba leído.
