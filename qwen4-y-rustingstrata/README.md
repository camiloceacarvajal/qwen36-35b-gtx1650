# RustingStrata y Qwen4 en la GTX 1650 de 4 GB

Mediciones del 25 de diciembre de 2026 al 2 de enero de 2027 en el mismo notebook del [README principal](../README.md): GTX 1650 de 4 GB, Ryzen 5 4600H y 32 GB de RAM. Motor: [RustingStrata](https://github.com/RustingStudio/RustingStrata) (`1.8.8` → `1.9.1` → **`1.9.7`**). Uses RustingStrata by Vasyl Trefilov.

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
- **Corrección (prueba del 30-12):** el indicio inicial de que Qwen3.6 perdía ~6 % con la 1.9.1 **no se repitió** al subir a 6 vueltas alternadas (ver abajo).
- Un resultado parecido con otra tarjeta está en el reporte [656](https://github.com/RustingStudio/RustingStrata/issues/656).

## Resistencia sostenida y 6 vueltas `1.8.8` vs. `1.9.1` (30-12-2026)

- **Resistencia (3 h 54 min continuos, 36 ciclos con Qwen4 en `1.9.1`, 1.224 pedidos):** **`755/755`** comprobables correctos (107 lecturas hasta 15,1K tok, 432 herramientas, 36 charlas de 5 turnos, 36 cortes a mitad de respuesta, 108 pedidos concurrentes y 36 llamadas `/v1/messages`), `144/144` pedidos mal formados rechazados con HTTP 400 sin caer, VRAM clavada en `3.669 MiB` y RAM estable (`5,4–5,6 GB`, sin fugas ni errores de kernel; CPU máx. `87 °C`, GPU `63 °C`).
- **Comparación `1.8.8` vs. `1.9.1` (6 vueltas alternadas, 24 encendidos, segunda tanda caliente, `168/168` aciertos):** empate técnico — **Qwen4:** `33,4` vs. `34,9 tok/s` (ganó `1.9.1` en 5 de 6, `p = 0,22`; lectura `281` vs. `277`), **Qwen3.6:** `38,0` vs. `37,8 tok/s` (2 de 6; lectura `344` vs. `346`).

## Actualización 01–02-01-2027: RustingStrata `1.9.7` (`--kv q4` en VRAM y `--prefill-cpu`)

En `v1.9.7` (binario oficial `rustingstrata-linux-x86_64`, sha256 `69a2836f…bd185`), la reutilización de buffers de prefill de Qwen4 (`c9ff53b4`, desde `v1.9.2`) bajó el *scratch* de prefill de `347` a **`250 MB` (`−97 MB`)** y activó `ctx-checkpoints 8` por defecto. En esta GTX 1650 de 4 GB eso permite **dos mejoras importantes**:

1. Con las mismas opciones (`--kv q8 --kv-host all`), Qwen4 pasa de **`187` a `297` expertos en VRAM (`+59 %`)**.
2. Mejor aún: ahora **la caché KV `--kv q4` completa (24K, `148 MiB`) cabe directo en VRAM** sin `--kv-host all`, dejando todavía **`215` expertos** en la tarjeta (más que los `187` que tenía `1.9.1`) y eliminando el cuello de botella PCIe al responder con herramientas o contexto largo.

### Validación pareada en caliente en Qwen4 (`1.9.7`, 3 vueltas alternadas, misma semilla por vuelta)

| Métrica (mediana de 3 vueltas) | `q8 --kv-host all --prefill-cpu` (297 exp.) | **`q4` en VRAM + `--prefill-cpu` (215 exp.)** | Diferencia |
|---|---:|---:|---|
| Herramientas decode (6 turnos) | 25,8 tok/s (`15,02 s`) | **34,2 tok/s (`12,33 s`)** | **+32,6 %** (`−18 %` tiempo, 3 de 3) |
| Decode tras texto de ~5,3K tokens | 29,0 tok/s | **31,8 tok/s** | **+9,7 %** (3 de 3) |
| Lectura texto de ~5,3K tokens | 297,7 tok/s | 296,7 tok/s | Empate (`+8,6 %` sobre `273,7` sin `--prefill-cpu`) |
| Respuestas cortas (anclas) | 35,5 / 34,6 tok/s | 35,1 / 35,1 tok/s | Empate |
| Tiempo total de la suite | 86,6 s | **84,8 s** | **3 de 3** |
| RAM libre al final / aciertos | 24.404 MiB · `21/21` | **24.756 MiB** (`+352 MiB`) · `21/21` | Caché de prefijos intacto (`1.245–1.310` tok) |

### Barrido en `1.9.7`: qué sirvió y qué se descartó (1 corrida por ajuste, `7/7` aciertos en todas)

- **Qwen3.6 (`--kv q4 --chunk 2048 --vram-margin 256 --mtp 0 --prefill-cpu`):** sube de `360` a **`429` expertos en VRAM (`+69`)**, lleva la lectura larga de `338,6` a **`370,0 tok/s` (`+9,3 %`)** y mantiene `36,5 tok/s` en decode y el caché de prefijos intacto.
- **`--kv-stream --kv-resident-mib 64` (descartado para uso con herramientas):** acelera el decode puro (`35,5 tok/s` en Qwen4 y `37,4` en Qwen3.6, `449` expertos con `q8`), **pero desactiva el caché de prefijos entre conversaciones distintas** (`cache=0` al cambiar de turno raíz), alargando los 6 turnos de herramientas de `12,3` a `20,9 s`.
- **`--ple-rows disk` (`O_DIRECT`, `STRATA_PLE_CACHE_MB=0 / 32 / 128`):** baja la lectura `−7` a `−12 %` (`241,6–255,4 tok/s`). Solo conviene si quieres evitar que Qwen4 ocupe el *page cache* de Linux, no para velocidad.
- **`--chunk 512` (Qwen4) y `--chunk 1024` (Qwen3.6):** meten más expertos (`376` y `499`), pero la lectura cae `−24` a `−26 %`.
- **`--mtp 2 --spec-type suffix,ngram-cache` (Qwen4):** quita `109` expertos en 4 GB (`297 → 188`) y empeora a `32,1 tok/s`.

Las 29 mediciones `serve` de `1.9.1` y `1.9.7` del 01–02-01 están en [`velocidad_197.csv`](velocidad_197.csv).

### Benchmarks oficiales `strata.bench.v1` (`--pp 512,4096,12288 --tg 128 --reps 3`) y prueba de `64K` en 4 GB

| Modelo y configuración (`ctx 24576`, `--vram-margin 256`) | Exp. GPU (hit %) | `pp512` (pp / tg) | `pp4096` (pp / tg) | `pp12288` (pp / tg) |
|---|---:|---:|---:|---:|
| Qwen4 `1.9.1` `--kv q8 --kv-host all` | 187 (28,6 %) | 257,3 / 35,5 | 355,0 / 35,6 | 313,3 / 35,7 |
| Qwen4 `1.9.7` `--kv q8 --kv-host all` | 297 (39,5 %) | 260,0 / 36,2 | 358,3 / 37,9 | 316,7 / 37,1 |
| **Qwen4 `1.9.7` `--kv q4` en VRAM + `--prefill-cpu`** | **215** (32,2 %) | **310,2 / 39,7** | **357,7 / 41,0** | **308,9 / 40,0** |
| Qwen4 `1.9.7` `--kv q4 --prefill-cpu --ple-rows disk` (`PLE_CACHE=32`) | 215 (32,5 %) | 307,6 / 39,6 | 356,3 / 40,8 | 309,0 / 39,8 |
| Qwen4 `1.9.7` `--kv q8 --kv-stream --kv-resident-mib 64` | 230 (33,8 %) | 263,1 / 39,0 | 343,6 / 38,9 | 298,4 / **31,6** |
| Qwen3.6 `1.9.1` `--kv q8` | 369 (29,0 %) | 145,6 / 33,2 | 426,0 / 33,8 | 382,0 / 32,4 |
| **Qwen3.6 `1.9.7` `--kv q4 --prefill-cpu`** | **429** (31,5 %) | **286,3 / 35,1** | **471,8 / 33,9** | **400,0 / 32,2** |
| Qwen3.6 `1.9.7` `--kv q8 --kv-stream --kv-resident-mib 64` | 449 (33,4 %) | 198,3 / **37,0** | 437,0 / **35,2** | 379,9 / **23,9** |

- **Contexto `64K` en 4 GB VRAM (`--ctx 65536 --kv q4`, `35.451` tokens reales, 3 agujas):** Qwen4 `1.9.7` contiguo (`0` expertos GPU, `3.544 MiB` pico) acertó **`3/3`**, leyó a `231,7 tok/s`, respondió a **`28,4 tok/s`** y el seguimiento tardó **`0,83 s`** (`99,9 %` caché KV), superando a `--kv-stream --kv-resident-mib 64` (`164` expertos, `213,6 pp/s` y `23,9 tg/s`).
- **`POST /v1/vram` en `v1.9.7`:** al despertar tras reposo (`reserve_mib: 1024 → {}`), `#720` (`68dd51a5`) borra los prefijos en caché (`cached_tokens: 0`) incluso si no se generó ningún token en reposo, y recuperó `171` de `215` expertos.
- Reporte técnico en inglés listo para `RustingStudio/RustingStrata` y los 15 JSON crudos saneados en [`BORRADOR_REPORTE_GTX1650_197.md`](BORRADOR_REPORTE_GTX1650_197.md) y [`datos-197/`](datos-197/).

## ¿Cuál programa mejor?

22 encargos de Python con pruebas ocultas, cada uno hecho dos veces por modelo. Si el programa falla, el modelo ve el error y tiene una sola oportunidad de corregir.

| | Qwen3.6 (`llama.cpp`) | Qwen4 (`1.8.8`, `--kv q8`) | **Qwen4 (`1.9.7`, `--kv q4` VRAM + `--prefill-cpu`)** |
|---|---|---|---:|
| Resueltos al primer intento | 17/44 | 26/44 | **28/44** (14 + 14) |
| Resueltos con la corrección | 24/44 | **33/44** | 31/44 (16 + 15) |
| Tiempo total | 43 min | 27,2 min | **22,2 min (−18 %, mediana 36,8 tok/s)** |

Por encargo contra Qwen3.6, Qwen4 (`q8`) fue mejor en 7, Qwen3.6 en 1 y empataron en 14 (`p = 0,07`; ventaja probable, no demostrada). Entre Qwen4 `1.9.7 --kv q4` y `1.8.8 --kv q8` hubo **empate estadístico exacto por encargo** (`4` a favor de `q4`, `4` a favor de `q8`, `14` iguales; McNemar `p = 1,000`; al primer intento `6` vs. `4`, `p = 0,754`), sin señal de pérdida de calidad por usar `--kv q4`, y `1.9.7` resolvió por primera vez `gms` y `eventos` (resultados saneados en [`programacion/res/qwen4-197-kvq4.jsonl`](programacion/res/qwen4-197-kvq4.jsonl)).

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

- **Versión:** la 1.8.9 no parte en esta tarjeta ([636](https://github.com/RustingStudio/RustingStrata/issues/636)). La `1.9.1` y la **`1.9.7`** (recomendada) sí parten.
- **NVRTC:** 1.8.8 necesita la 12.9; `1.9.1` y `1.9.7` las probamos solo con esa. Si el sistema trae una anterior, indica la carpeta con `NVRTC=`.
- **Primera partida:** compila kernels CUDA durante unos 5–6 minutos (y otros ~5,5 min la primera vez que se usa `--kv q4`). Después parte en ~5 s. Al partir también consulta GitHub si no corre sin red.
- **`--auto-unload`:** en `1.8.8` dejaba ~3.370 MiB ocupados; **en `1.9.7` ya está corregido** en Linux CUDA (baja de `3.496` a `4 MiB` y recarga en `4,6 s` al siguiente pedido).

## Límites

- Un solo PC y pocas repeticiones (`n = 3` en la validación pareada de `1.9.7`; `n = 1` en el barrido exploratorio). En las comparaciones entre modelos cambian el modelo y el formato a la vez.
- Los encargos de programación los escribimos nosotros: sirven para comparar estos dos modelos y ajustes, no contra pruebas publicadas.
- [`velocidad.csv`](velocidad.csv) trae las 135 mediciones iniciales (`1.8.8` y `llama.cpp`) y [`velocidad_197.csv`](velocidad_197.csv) las 29 corridas de `1.9.1` y `1.9.7` del 01–02-01-2027. Se publican sin el texto usado.
