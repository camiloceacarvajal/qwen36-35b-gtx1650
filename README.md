# Qwen3.6-35B-A3B en un notebook con GTX 1650 de 4 GB

Un modelo de 35 mil millones de parámetros corriendo en un notebook con 4 GB de memoria de video: **escribe a 29 tokens por segundo y lee a 274** con llama.cpp, y a unos 34 con RustingStrata. Partimos en unos 16. Aquí están las opciones exactas, las mediciones, lo que no sirvió y los scripts para repetirlo en otro PC.

> **In English:** Qwen3.6-35B-A3B (UD-Q4_K_M, 22 GB) on a laptop with a 4 GB GTX 1650, a Ryzen 5 4600H and 32 GB of DDR4-3200: 29.2 tok/s generation and 274 tok/s prompt processing on a 6,597-token prompt, up from about 16 tok/s. What made the difference: Q4_K instead of IQ4_XS for experts computed on the CPU, llama.cpp v1.2.0, and `--moe-cache-mib 256 --moe-cache-cpu-share 0.97`. With the default CPU share (0), the same cache made it slower (about 15 tok/s). Exact flags, raw numbers and benchmark scripts are below. A small follow-up test on whether thinking makes it more accurate is in [`prueba-pensar/`](prueba-pensar/), and Windows follow-up benchmarks on an RTX 3060 12 GB (`llama.cpp b13663`, `RustingStrata v1.8.8` → `v1.9.1`, `Qwen4-35B-A3B` Dynamic v3.5 `UD-IQ4_XS` vs `UD-Q4_K_XL` at `128K --kv q4`, plus Windows 11 `EmptyWorkingSet` / `POST /v1/vram` RAM & Commit optimizations) are in [`rtx3060-12gb/`](rtx3060-12gb/). Update, Dec 25–Jan 2: on the same GTX 1650, RustingStrata `1.9.7` with `--kv q4 --prefill-cpu` reaches **36.5 tok/s** decode and **370 tok/s** prefill on Qwen3.6 (429 GPU experts), and on Qwen4-35B-A3B GSQ-RCO Q3_K (38.4 GB, larger than RAM) fits the full 24K Q4 KV cache in 4 GB VRAM alongside 215 GPU experts, hitting **34.2 tok/s** on tool calls (+32.6% vs `--kv-host all`), **36.8 tok/s** median on real Python coding (`28/44` first try, `31/44` final, McNemar `p = 1.00` vs `q8`, −18% total time) and 4 h 42 min continuous stability (`755/755` checks); see [`qwen4-y-rustingstrata/`](qwen4-y-rustingstrata/).

## Resultado

| Paso | Escribe (tok/s) | Lee (tok/s) | VRAM máxima |
|---|---|---|---|
| Modelo en formato UD-IQ4_XS, llama.cpp `e8f19cc` | ~16 | ~266 | 3.195 MiB |
| Mismo modelo en UD-Q4_K_M | 23,3 | 248 | 3.217 MiB |
| + llama.cpp v1.2.0 (`7b923e6`) | 25,1 | 273 | 3.333 MiB |
| **+ caché de expertos de 256 MiB con reparto 0,97** | **29,2** | **274** | 3.583 MiB |

Las tres últimas filas usan el mismo mensaje de 6.597 tokens y 256 tokens de respuesta, con 4, 2 y 4 mediciones; dentro de cada fila variaron menos de 0,6 tok/s. La primera es del día anterior, con un solo turno (`-np 1`) y un mensaje de unos 6.600 tokens: dio entre 14,9 y 17,6.

La velocidad viene del trabajo de los autores de [llama.cpp](https://github.com/ggml-org/llama.cpp), sobre todo de los cambios [29887](https://github.com/ggml-org/llama.cpp/pull/29887) y [33473](https://github.com/ggml-org/llama.cpp/pull/33473) (caché de expertos) y [30966](https://github.com/ggml-org/llama.cpp/pull/30966) (reparto con la CPU). Lo nuestro fue elegir, ajustar y medir la combinación para este PC.

## El PC

- NVIDIA GTX 1650 Mobile, 4 GB (Turing, sin núcleos tensoriales)
- AMD Ryzen 5 4600H, 6 núcleos
- 32 GB de RAM DDR4-3200 en dos módulos
- SSD NVMe, Pop!_OS 24.04, CUDA 12.0, controlador 595

## Cómo repetirlo

**1. Compilar llama.cpp.** La GTX 1650 no tiene núcleos tensoriales, por eso se compila para la arquitectura 61 y se fuerzan las rutinas MMQ:

```bash
git clone --depth 1 --branch v1.2.0 https://github.com/ggml-org/llama.cpp
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON \
  -DGGML_CUDA_FORCE_MMQ=ON -DCMAKE_CUDA_ARCHITECTURES=61-virtual
cmake --build build -j 6 --target llama-server
```

**2. Bajar el modelo:** `Qwen3.6-35B-A3B-UD-Q4_K_M.gguf` (22,1 GB) de [unsloth/Qwen3.6-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF). El archivo medido tiene SHA-256 `ac0e2c1189e055faa36eff361580e79c5bd6f8e76bffb4ce547f167d53e31a61`.

**3. Arrancar** con [`scripts/arrancar.sh`](scripts/arrancar.sh):

```bash
LLAMA_SERVER=/ruta/llama-server MODELO=/ruta/Qwen3.6-35B-A3B-UD-Q4_K_M.gguf scripts/arrancar.sh
```

Queda en `http://127.0.0.1:8090/v1`, compatible con programas que usan la API de OpenAI.

## Por qué cada opción

| Opción | Para qué | Lo medido |
|---|---|---|
| `-ngl 99 --cpu-moe` | Todo en la tarjeta, menos los expertos, que quedan en la RAM | Es lo que permite usar 4 GB |
| `--moe-cache-mib 256` | Guarda en la tarjeta los expertos más usados | Entre 200 y 400 da lo mismo. Con 460 se cayó y con 500 no partió |
| `--moe-cache-cpu-share 0.97` | Lo que no está en la caché lo calcula la CPU, en vez de copiarlo a la tarjeta | **Con el valor de fábrica (0), la caché baja la velocidad a 14,8** |
| `-ub 2048` | Lee el mensaje en bloques grandes | Con 1024 lee a 202, contra 256 |
| `--ctx-checkpoints 32` | Permite cambiar la pregunta sin releer las instrucciones | Con 0, la segunda pregunta tardó 26,7 s; con 32, 2,8 s |
| `--load-mode mmap+mlock` | Fija el modelo en la RAM | Sin fijarlo (motor antiguo, IQ4_XS), la primera respuesta salía a 12,8 en vez de 18,3 |
| `--jinja` | Usa la plantilla propia del modelo | Sin ella, 7 de 8 llamadas a herramientas correctas; con ella, 8 de 8 |
| `-t 6` | Un hilo por núcleo físico | 5 hilos, o 12 para leer (`-tb 12`), no mejoran |

Efecto del reparto con la CPU, con caché de 300 MiB y un mensaje corto de 2.406 tokens (una medición por valor; dos en 0,97):

| Reparto | 0 | 0,8 | 0,9 | 0,95 | 0,97 | 1 |
|---|---|---|---|---|---|---|
| Escribe (tok/s) | 14,8 | 27,0 | 29,2 | 30,9 | 30,3 y 31,1 | 27,1 |

`mlock` intenta fijar unos 20 GB. Si el límite del sistema es menor (`ulimit -l`), el modelo parte igual, con solo una parte fijada. Así fue en nuestras mediciones: la consola dejaba fijar 4 GB y el resto se mantuvo en la RAM porque el PC no tenía otra carga. Con systemd se resuelve con `LimitMEMLOCK=infinity` en el servicio.

## ¿Pierde calidad?

No encontramos diferencia medible entre el motor antiguo y el nuevo, con el mismo archivo del modelo:

| Prueba propia | Antes | Después |
|---|---|---|
| Llamadas a herramientas | 35/36 | 36/36 |
| Preguntas de decisión simples | 11/11 | 11/11 |
| Preguntas difíciles sin razonar (8, repetidas 3 veces) | 16/24 | 17/24 |
| Preguntas difíciles razonando | 8/8 | 8/8 |

Son pocas preguntas y salen de un uso privado, así que no están en este repositorio. Alcanzan para detectar un daño grande, no uno chico. El tiempo total de ese examen bajó cerca de 16 %, menos que lo que subió la velocidad de escritura.

## ¿Acierta más si piensa?

Prueba chica del 22-12-2026, con una respuesta por forma:

| Prueba | Sin pensar | Pensando |
|---|---|---|
| 20 problemas de matemática, con Python en los dos casos | 15/20 | 13/20 (15/20 si se acepta el número sin el formato pedido), con 2,3 veces los tokens |
| 57 preguntas de datos | 30/57 | 38/57 (p = 0,039; 0,065 si se cambia una nota dudosa) |

En matemática no se vio ventaja y en datos hay un indicio a favor. Son muestras chicas. El plan escrito antes de medir, los programas, los resultados por pregunta y los papers revisados están en [`prueba-pensar/`](prueba-pensar/).

## RustingStrata y Qwen4 en este mismo PC

Mediciones del 25-12-2026 al 02-01-2027 en la GTX 1650 de 4 GB:

| Modelo y motor | Escribe (tok/s) | Lee (tok/s) |
|---|---|---|
| Qwen3.6 UD-Q4_K_M, llama.cpp v1.2.0 (repetido esos días) | 27–28 | 279–284 |
| Qwen3.6 UD-Q4_K_M, [RustingStrata](https://github.com/RustingStudio/RustingStrata) 1.8.8 / 1.9.1 (`--kv q8`) | 34,4–36,2 | 325–340 |
| **Qwen3.6 UD-Q4_K_M, RustingStrata `1.9.7` (`--kv q4 --prefill-cpu`, 429 exp.)** | **36,5** | **370,0** |
| Qwen4 GSQ-RCO Q3_K (38,4 GB, no cabe en la RAM), RustingStrata 1.8.8 (`--kv q8 --kv-host all`) | 32,3 | 282 |
| **Qwen4 GSQ-RCO Q3_K, RustingStrata `1.9.7` (`--kv q4` en VRAM + `--prefill-cpu`, 215 exp.)** | **34,2–36,8** | **297–302** |

- **Con el mismo modelo, RustingStrata escribe cerca de 20 % más rápido** que `llama.cpp` sin pérdida de aciertos: 80 de 120 preguntas de datos con cada motor.
- **Resistencia (30-12, `1.9.1` con Qwen4):** 4 h 42 min continuos, 1.224 pedidos (`755/755` comprobables OK), `0` caídas ni fugas; en 6 vueltas alternadas `1.9.1` empató con `1.8.8` en Qwen3.6 (`37,8` vs. `38,0 tok/s`), corrigiendo el indicio previo de −6 %.
- **Salto con `1.9.7` (01–02-01):** el *scratch* de prefill de Qwen4 bajó `97 MB`, permitiendo meter la caché `--kv q4` de 24K completa en los 4 GB de VRAM junto a `215` expertos (`+32,6 %` en herramientas: `34,2` vs. `25,8 tok/s`, y `+9,7 %` en decode largo manteniendo el caché de prefijos).
- **Programación, 22 encargos hechos dos veces:** Qwen4 (`1.9.7 --kv q4`) logró `28/44` al primer intento y `31/44` final en `22,2 min` (mediana `36,8 tok/s`), empate exacto por encargo (`McNemar p = 1,000`) frente al `33/44` (`27,2 min`) en `1.8.8 --kv q8`, y resolvió por primera vez `gms` y `eventos`.

Opciones, trampas, encargos y resultados en [`qwen4-y-rustingstrata/`](qwen4-y-rustingstrata/). Arrancador: [`scripts/arrancar-rustingstrata.sh`](scripts/arrancar-rustingstrata.sh).

## Seguimiento en RTX 3060 de 12 GB (Windows)

Mediciones del 23 al 30-12-2026 en un escritorio Windows 11 con RTX 3060 12 GB, i7-13700 y 32 GB DDR5 single-channel (`1×32 GB`):

- **`Qwen3.6-MTP` (`llama.cpp b13663` vs `RustingStrata v1.8.8 → v1.9.1`):** pasó de `65,7–70,5 tok/s` en `llama.cpp` a **`77,2–92,0 tok/s` reales** en `RustingStrata` (`84,2 tok/s` con `99,0 %` de caché en `serve` HTTP con `v1.9.1`), `12/12` en `suite_es` y `37/57` en `PopQA`.
- **`Qwen4-35B-A3B` Dynamic v3.5 a `128K` (`RustingStrata v1.9.1`, duelo de 2 h / `190` pruebas pareadas):** empate estadístico en calidad general (`114/190` vs `110/190`, `p = 0,424`; `UD-IQ4_XS` ganó `9/12` vs `6/12` en Python ejecutable y `UD-Q4_K_XL` ganó `66` vs `64` en `PopQA-120` estricto; `100 %` recuerdo hasta `104K` tok), pero **`UD-IQ4_XS` (`29,84 GiB`)** alojó **`+946` expertos más en VRAM** (`4.038` vs `3.092`) y corrió **`+24–43 %` más rápido** en `bench` (`pp8K 1.377/113,9`, `pp64K 980,5/100,6`; `~654 pp/s` y `~70–77 tg/s` reales en `serve`).
- **Optimización de RAM, Commit y VRAM en Windows 11:** combinando `--kv q4 --chunk 1024 --vram-margin 1024 --cache-ram 128 --prefill-cpu --spec-type suffix,ngram-cache --spec-draft-n-max 8`, `EmptyWorkingSet` (`35,7 MB` escritos al `pagefile.sys` en 10 turnos vs `1.143,6 MB` sin recorte) y auto-reposo `POST /v1/vram` (`5 min`), la RAM del sistema entre turnos bajó de **`97,3 %` (`0,9 GB` libre) a `43,1–49,9 %` (`15,9–18,0 GB` libres)**, despertando del reposo VRAM en `2,84 s` con **`98,0 %` de caché KV intacta**.

Tablas completas, trampas de Windows, reporte técnico para `RustingStrata`, CSV de `79` configuraciones, resultados JSONL y scripts en [`rtx3060-12gb/`](rtx3060-12gb/).

## Estabilidad

- Sin caídas en 79 respuestas seguidas (1 h 15 min), con un mensaje de 18.348 tokens ni con dos pedidos a la vez.
- **Una caída del motor antiguo:** `e8f19cc` con `--ctx-checkpoints 32` se cae en el primer mensaje después de partir si las instrucciones miden 448 tokens (4 de 4 intentos, error de CUDA «illegal memory access», Xid 31). Otros 7 largos funcionaron. v1.2.0 pasó ese caso y otros 40 largos entre 40 y 1.000 tokens. No probamos todos los largos.

## Lo que no sirvió

- **[ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp) `cd09dca`:** escribe a 23,5 y lee a 212 con el mensaje largo. En el corto llegó a 27,6, contra unos 31. Para compilarlo con CUDA 12.0 en una GTX 16xx hizo falta [este parche](parches/ik_llama-cuda12.0-gtx16xx.patch).
- **`--spec-type ngram-mod`:** 24,1 contra unos 31.
- **Caché de 600 MiB con `-ub 1024`:** escribe igual y lee más lento.
- **Recuantizar el modelo a medida (19,8 GB):** 27,8 tok/s con el motor antiguo, pero 23 de 43 respuestas correctas contra 31 de 43. Puede ser azar (Fisher, p = 0,12), pero no valía el riesgo y se descartó.
- **[Qwen4-35B-A3B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) UD-Q4_K_M:** funciona a 21 tok/s, sin la caché ajustada. Sin razonar acertó 36 de 43 contra 31 de 43 (puede ser azar, p = 0,30), y tardó el doble por respuesta porque escribe el doble. Razonando empataron en 8 de 8. Otras versiones de Qwen4 sí resultaron prácticas: [`qwen4-y-rustingstrata/`](qwen4-y-rustingstrata/) (GTX 1650) y [`rtx3060-12gb/`](rtx3060-12gb/) (`UD-IQ4_XS` a `128K` en RTX 3060 12 GB).
- **llama.cpp b13712, más nuevo que v1.2.0:** igual de rápido (27,4 y 282, contra 27,4 y 284).
- **Fijar los hilos a los núcleos (`-C 0x555 --cpu-strict 1`) o `OMP_WAIT_POLICY=active`:** 27,8 a 28,7, contra 28,0 a 28,6 sin tocar nada.
- **`presence_penalty` 1,5 en preguntas de datos:** 72 aciertos con él y 72 sin él (cambiaron 7 a favor y 7 en contra).

## Comparado con otros casos publicados

| Caso | Modelo | Escribe (tok/s) |
|---|---|---|
| **Este PC** | Qwen3.6 UD-Q4_K_M | **29,2** |
| [GTX 1650 Max-Q, i7-10750H, 62 GB, Ollama](https://dev.to/nabil_doghri_f8ac169835d5/faire-tourner-un-moe-de-35b-sur-une-gtx-1650-4-go-le-test-reel-441j) | Qwen3.6 Q4_K_M | 21,7 |
| [GTX 1650, i7-8086K, 62 GB, llama.cpp v1.1.1](https://insiderllm.com/guides/qwen-4-35b-4gb-gpu-cpu-only/) | Qwen3.6 Q4 | 20,6 |
| [GTX 1650 Ti, Ryzen 5 4600HS, 22 GB](https://github.com/ns-vikas/big-moe-small-laptop) | Qwen4 de 2 bits / 4 bits | 28,7 / 22,1 |

No es una carrera pareja: cambian el procesador, la RAM, la versión del motor, el largo del mensaje y la forma de medir. El último caso usa otro modelo.

## Medir en tu PC

Los scripts solo necesitan Python 3, sin instalar nada. Usan un texto inventado, no los mensajes reales de las tablas de arriba.

```bash
export LLAMA_SERVER=/ruta/llama-server MODELO=/ruta/modelo.gguf
cd scripts
python3 velocidad.py -n 2 "" "--moe-cache-mib 256 --moe-cache-cpu-share 0.97"
python3 barrido_caidas.py --extra "--moe-cache-mib 256 --moe-cache-cpu-share 0.97" 448 40-1000:24
python3 estres_vram.py
python3 releer.py
```

Así salieron en este PC antes de publicarlos, con el texto inventado de unos 6.600 tokens:

| Script | Resultado |
|---|---|
| `velocidad.py`, 2 mediciones por configuración | Con caché: escribe a 28,0 y lee a 278. Sin caché: 25,0 y 278 |
| `barrido_caidas.py`, 4 largos (300, 448, 500 y 700) | Ninguna caída |
| `releer.py`, segunda y tercera pregunta | Con 32 puntos de control: 1,9 s cada una. Con 0: 25,2 s |
| `estres_vram.py` | 18.022 tokens: lee a 245 y escribe a 25,4. Dos pedidos a la vez: escriben a 9,0 y 18,7. Pico de 3.589 MiB, sin caídas |

Con este texto la caché aporta 12 %; con el mensaje real de las tablas, 16 %. La ganancia depende de lo que se le pida al modelo.

[`datos/velocidad.csv`](datos/velocidad.csv) tiene las 44 configuraciones del 21 de diciembre de 2026, incluidas las que fallaron. Todas parten de `-ngl 99 --cpu-moe -t 6 -c 24576 -fa 1 -np 1 -ub 2048 --ctx-checkpoints 0 --jinja --reasoning off`, más `--kv-unified` en llama.cpp; las opciones de la tabla se agregan a esas. Las configuraciones con mensaje corto (2.406 tokens) sirven para comparar entre ellas, no con las del largo.

## Límites

- Es un solo PC y cada tabla se midió en uno o dos días, con el equipo enchufado y en reposo.
- Con otra RAM, otro procesador o el escritorio usando más memoria de video, los números cambian. Con 256 MiB de caché quedan unos 500 MiB libres.
- De las versiones de llama.cpp posteriores a v1.2.0 solo probamos b13712 en este PC, con las mismas opciones. El ajuste automático de la caché ([34318](https://github.com/ggml-org/llama.cpp/pull/34318)) no lo probamos aquí.

Hecho con ayuda de Claude Code (GTX 1650, `prueba-pensar/` y `qwen4-y-rustingstrata/`) y Google Antigravity (RTX 3060 12 GB en `rtx3060-12gb/`). Licencia [MIT](LICENSE); el modelo y los motores tienen las suyas.
