# Seguimiento en RTX 3060 de 12 GB (Windows): `RustingStrata`, MTP, `Inkling-2-Mini` e inteligencia

Pruebas realizadas el 23-12-2026 (y actualización `RustingStrata v1.9.1` el 29-12-2026) en un equipo de escritorio con **12 GB de VRAM** y **32 GB DDR5 en un solo módulo (single-channel)**, usando los mismos `20` problemas de `SmallMath` y las mismas `57` preguntas de `PopQA` de [`../prueba-pensar/`](../prueba-pensar/), además de una suite verificable en español, contexto largo (`~10,3–12,7K` tokens) y llamadas reales a herramientas.

> **In English:** Follow-up benchmarks on a Windows desktop (RTX 3060 12 GB, i7-13700, 32 GB single-channel DDR5-5600, 41.6 GB commit limit). With `Qwen3.6-35B-A3B-MTP` (`UD-Q4_K_M`, 21.11 GiB), `llama.cpp b13663` jumped from 29.4 tok/s (`--moe-cache-fit`, which defaults `cpu-share=0`) to 58.1 tok/s without MTP and 65.7–70.5 tok/s with `draft-mtp n-max 2` (7.1 s load). Switching to `RustingStrata v1.8.8` (CUDA `sm_86`) reached **77.2–92.0 tok/s real decode and 1,459–1,549 tok/s prefill** on non-repetitive ~7.25K-token runs (76.7–96.5 tok/s sustained on `suite_es`/`PopQA`, 12/12 `suite_es` with `--thinking-budget 2048`, 37/57 `PopQA` no-thinking, 3/3 `long_ctx`, 6/6 `tools_es`). **Update, Dec 29:** upgrading to **`RustingStrata v1.9.1` with `--kv q8 --chunk 2048 --mtp 2` at `ctx=24576`** on non-repetitive Spanish technical prose (`--prompt-file`, 4K tokens) increased decode from **49.3 → 84.4 tok/s mean (100.1 peak, +71.2 %)** — **not a like-for-like comparison: that run stopped early, after about 56–78 of the 512 requested tokens; see the warning below** — and packed **+236 extra MoE experts into VRAM** (4,007 → 4,243 / 10,496); in live `serve` HTTP tests, shared system-prompt caching hit **99.0 %** (3,686/3,723 cached tokens, 2.91 s total, **84.2 tok/s** decode) with valid JSON tool calling (`HTTP 200`, 10.8 GiB VRAM). `Inkling-2-Mini` (15.47 GiB) ran at ~35 tok/s and was 3–5× more concise with 2.2× fewer hallucinated assertions on `PopQA`, but scored lower overall (23/57) and lost on speed and long context.

## El PC

- NVIDIA GeForce RTX 3060 **12 GB** (`sm_86`, controlador `572.16`, CUDA `12.8`)
- Intel Core i7-13700 (16 núcleos: 8P + 8E, 24 hilos)
- **32 GB DDR5-5600 en 1 solo módulo (`1×32 GB`, single-channel)**
- Windows 11 Pro (`26100`), *commit limit* `41,6 GB` (`pagefile.sys` de `10,1 GB`; `~18,4–20,4 GB` libres con aplicaciones en segundo plano)

## Motores y modelos probados

- **`RustingStrata v1.9.1`** (`rustingstrata-windows-x86_64.exe`, `40,16 MB`, SHA-256 `2c9495752fb9afd13d2b0034706c8fe5ac28a8776c359c9dffeef1dbae8821cc`) + `nvidia-cuda-nvrtc-cu12==12.9.86` aislado (**versión nativa activa en Windows**).
- **`RustingStrata v1.8.8`** (`rustingstrata-windows-x86_64.exe`, `36,8 MiB`, SHA-256 `7f9540076886255edeb8fc82a15295bb688ce1fd23b2cc4015673e353f1d4e5a`, base comparativa).
- **`llama.cpp 1.2.0-dev` (`b13663`, Windows CUDA 12.4)**.
- **`Qwen3.6-35B-A3B-MTP-UD-Q4_K_M.gguf`** (`21,11 GiB`, SHA-256 `0b21525e972670ed59e1812e170b27c26355381f0656ecc4e25617ece7dac58b`).
- **`Qwen3.6-35B-A3B-UD-Q4_K_M.gguf`** (`20,61 GiB`, SHA-256 `ac0e2c1189e055faa36eff361580e79c5bd6f8e76bffb4ce547f167d53e31a61`).
- **`Inkling-2-Mini-UD-Q4_K_M.gguf`** (`15,47 GiB`, + drafter `dspark` `480,5 MiB`).

## Resumen de velocidad

| Equipo / Motor | Modelo | Escribe (tok/s) | Lee (tok/s) | VRAM / Carga |
|---|---|---:|---:|---|
| Notebook GTX 1650 4 GB (`llama.cpp v1.2.0`) | `Qwen3.6 UD-Q4_K_M` | `29,2` | `274` | `3.583 MiB` |
| RTX 3060 (`llama.cpp b13663`, `--moe-cache-fit`) | `Qwen3.6 UD-Q4_K_M` | `29,4` | `225` | `10.317 MiB` / `15,4 s` |
| RTX 3060 (`llama.cpp b13663`, `30+2048`, `-np 2`, `none`) | `Qwen3.6 UD-Q4_K_M` | `50,4` | `1.381` | `10.085 MiB` |
| RTX 3060 (`llama.cpp b13663`, `34+4096`, `none`) | `Qwen3.6 UD-Q4_K_M` | `58,1` | `1.171` | `10.287 MiB` |
| RTX 3060 (`llama.cpp b13663`, `32+2048`, `draft-mtp n-max 2`) | `Qwen3.6-MTP` | `65,7–70,5` *(59–63 pensando)* | `1.164–1.228` | `10.007 MiB` / `7,1 s` |
| **`RustingStrata v1.8.8` (`--mtp 0`, `bench` 4K/6,6K)** | **`Qwen3.6-MTP`** | **`78,3–78,4`** | **`1.415–1.703`** | `92,5 %` hit (`4.309/10.240` exp.) |
| **`RustingStrata v1.8.8` (`--mtp 2`, `serve` real `~7,25K` tok)** | **`Qwen3.6-MTP`** | **`77,2 / 85,7 / 92,0`** | **`1.459 / 1.507 / 1.549`** | **`10.939 MiB`** (`MTP 73,7–75,3 %`) |
| `RustingStrata v1.8.8` (`--mtp 2`, sostenido `suite_es`/`PopQA`) | `Qwen3.6-MTP` | **`76,7–96,5`** | — | `10.939 MiB` (`hit 77–90 %`) |
| `llama.cpp b13663` (`16+2048`, `-ctk/-ctv q8_0`) | `Inkling-2-Mini` | `34,8–35,2` | `~660` | `5,1–5,7 s` |
| `RustingStrata v1.8.8` (`--mtp 0`, `bench` 4K) | `Inkling-2-Mini` | `35,8` | `484` | `3.150/9.216` exp. |

*Nota honesta sobre `bench` de `RustingStrata` con MTP:* con texto sintético repetitivo (`rs_qwen36_mtp1.json` y `rs_qwen36_mtp2.json`) MTP aceptó `100 %` (`107–109,8 tok/s` con `--mtp 1` y `123,1–127,8 tok/s` con `--mtp 2`). Para uso real conviene mirar los valores de **`serve` no repetitivo (`77,2–92,0 tok/s`)**, los sostenidos (`76,7–96,5 tok/s`) y la serie con `--prompt-file` real en `v1.9.1` abajo.

## Actualización 29-12-2026: `RustingStrata v1.9.1` + `--kv q8 --chunk 2048` a `ctx=24576`

Tras los hallazgos de [`../qwen4-y-rustingstrata/`](../qwen4-y-rustingstrata/) en la GTX 1650 (`--kv q8` y `--chunk 2048`), se midió `RustingStrata v1.8.8` vs **`v1.9.1`** en esta misma RTX 3060 de 12 GB usando el contexto operativo real del agente (**`--ctx 24576`**, `--mtp 2`) y `bench --prompt-file` con prosa técnica real en español (`pp=4096`, `tg=256`, `reps=2`; sin repetir el texto sintético por defecto):

| Motor y opciones (`ctx=24576`, `--mtp 2`) | Decode media (pico) | Prefill | Expertos en GPU (de `10.496`) | Mejora vs `v1.8.8` |
|---|---:|---:|---:|---:|
| `v1.8.8` base (`kv=f16`, `chunk=4096`) | `49,3` (`63,1`) tok/s | `813,6` tok/s | `4.007` | base |
| `v1.9.1` base (`kv=f16`, `chunk=4096`) | `59,4` (`68,3`) tok/s | `1.400,8` tok/s | `3.977` | `+20,5 %` decode / `+72 %` prefill |
| `v1.9.1` + `--kv q8` (`chunk=4096`) | `75,2` (`79,3`) tok/s | **`1.652,3`** tok/s | `4.110` (`+103`) | `+52,5 %` decode / `+103 %` prefill |
| **`v1.9.1` + `--kv q8 --chunk 2048` (Ganador)** | **`84,4` (`100,1`) tok/s** | **`1.211,0`** tok/s | **`4.243` (`+236`)** | **`+71,2 %` decode / `+49 %` prefill** |
| `v1.9.1` + `--kv q8 --chunk 1024` | `81,8` (`85,6`) tok/s | `793,1` tok/s | `4.305` (`+298`) | menor decode y `-35 %` prefill |

> **Advertencia (29-12-2026): el `+71,2 %` y el «Ganador» no están demostrados.** `bench` termina cuando el modelo escribe el fin de texto, aunque falten tokens, y no lo avisa. Según los borradores MTP guardados en cada JSON, la corrida de `84,4` tok/s (`rs191_ctx24576_kvq8_c2048.json`, 34 de 44 aceptados) escribió solo unos 56–78 de los 512 tokens pedidos. Las otras escribieron bastante más, y cada una un largo distinto (entre unos 220 y 500). Las columnas de prefill y de expertos no dependen de esto. Falta repetir las cinco con el mismo largo de respuesta.

- **Por qué `--kv q8 --chunk 2048` rindió tanto a `ctx=24576`:** cuantizar la caché KV a `q8` y bajar el *chunk* de prefill de `4096` a `2048` reduce el *scratch* de VRAM y permite alojar **`+236` expertos MoE adicionales** directamente en los 12 GB de la RTX 3060 (`4.007 → 4.243`). Bajar más a `1024` sacrifica prefill (`-35 %`) sin mejorar el decode.
- **Sin `--vram-margin`:** siguiendo la lección de `qwen4-y-rustingstrata/` (donde `--vram-margin 256` dio HTTP 500 con herramientas), se mantiene desactivado.
- **Validación en `serve` HTTP real (`--ctx 24576 --kv q8 --chunk 2048 --mtp 2 --jinja`, sin pensar, `temp=0`):**
  - **1.ª consulta (fría, `3.724` tokens de *system prompt*):** `HTTP 200`, **`74,6 tok/s`** reales (`MTP 115/149 = 77,2 %`).
  - **2.ª consulta (caché compartida de *system prompt* en `v1.9.1`):** `HTTP 200`, **`3.686 / 3.723` tokens cacheados (`99,0 %` hit)**, **`2,91 s`** de punta a punta y **`84,2 tok/s`** reales (`MTP 96/124 = 77,4 %`).
  - **Llamada real a herramientas (`tools` JSON):** `HTTP 200` en `5,60 s`, argumentos JSON válidos, cero errores 500.
  - **VRAM medida con `nvidia-smi` bajo carga (`ctx=24576`):** `10.815 MiB / 12.288 MiB` (`1.301 MiB` libres).

## Lo que NO funcionó o trampas encontradas en Windows

1. **`--moe-cache-fit` en `llama.cpp b13663`** deja `--moe-cache-cpu-share` en `0.00` y se queda en **`29,4 / 225 tok/s`**. Fijar `--n-cpu-moe` + `--moe-cache-mib` + `--moe-cache-cpu-share 0.97` prácticamente **duplicó** el rendimiento sin MTP (`50,4–58,1 tok/s`).
2. **`--no-host` desactiva la caché MoE:** mostró `MoE cache is disabled` y cayó a `16,9 tok/s` (`3,1 tok/s` prefill). No combinar con `--moe-cache-mib`.
3. **`-ctk q8_0 -ctv q8_0`** en `Qwen3.6` (Gated DeltaNet) solo ahorró **`218 MiB`** de VRAM y bajó **`2,2 tok/s`** (`48,8 → 46,6`).
4. **`--spec-type ngram-mod`** empeoró también aquí (`48,8 → 45,3 tok/s`), igual que en la GTX 1650.
5. **Límite de *commit* en Windows (`41,6 GB`):** con `--load-mode none` + `34+3840` o `MTP 31+1536` puede fallar con `unable to allocate CUDA_Host buffer` si quedan `<20 GB` libres. En `llama.cpp`, `mmap` + `32+2048` pasó `7/7`; en **`RustingStrata v1.8.8`** no hubo ningún fallo de `CUDA_Host`.
6. **Drafter de `Inkling-2-Mini`:** `dspark` (`480,5 MiB`) empeoró a `12–25 tok/s` en híbrido (`40,5 %` aceptación); el drafter ATX falló por vocabulario (`201024` vs `200058`).
7. **`RustingStrata v1.8.8` ignora `reasoning_budget_tokens`:** requiere la bandera CLI **`--thinking-budget 2048`** (o `thinking_budget` en JSON). Sin ella, `suite_es` bajó de `12/12` a `8/12` por cortes dentro de `<think>`.
8. **Hilos (`-t`):** en el i7-13700 (8P+8E), `-t 6`–`8` rindió mejor que usar 12–16 hilos con E-cores.
9. **`--ctx-checkpoints 32`:** bajó la 2.ª pregunta sobre `6.624` tokens de `6,2 s` a **`0,5 s`**.

## Pruebas de inteligencia y duelo (`Qwen3.6-MTP` vs `Inkling-2-Mini`)

### `suite_es` (`12` casos verificables en español: 4 premisas falsas, 6 cuantitativos/GIS, 2 JSON estrictos)

| Motor / Modelo | Config | Aciertos | Tokens medios | Tiempo |
|---|---|---|---:|---:|
| `llama.cpp` `Qwen3.6-MTP` | sin pensar, `temp=0.7, pp=0.0` | `10/12 (83 %)` | `485` | `95,7 s` |
| `llama.cpp` `Qwen3.6-MTP` | sin pensar, `temp=0.7, pp=1.5` | `10/12 (83 %)` | `517` | `100,5 s` |
| `llama.cpp` `Qwen3.6-MTP` | pensar, `temp=0.6, pp=0.0` | **`12/12 (100 %)`** | `1.721` | `328,1 s` |
| `llama.cpp` `Qwen3.6-MTP` | pensar, `temp=1.0, pp=1.5` | **`12/12 (100 %)`** | `1.746` | `351,0 s` |
| `llama.cpp` `Qwen3.6-MTP` | pensar + system prompt | `11/12 (92 %)` *(fence en JSON)* | `1.642` | `332,7 s` |
| `RustingStrata` `Qwen3.6-MTP` | pensar sin `--thinking-budget` CLI | `8/12 (67 %)` | `1.855` | `266,2 s` |
| **`RustingStrata` `Qwen3.6-MTP`** | **`--thinking-budget 2048, temp=0.6`** | **`12/12 (100 %)`** | `1.791` | `266,9 s` |
| `RustingStrata` `Qwen3.6-MTP` | `--thinking-budget 2048, temp=1.0` | `11/12 (92 %)` | `1.817` | `259,7 s` |
| `llama.cpp` `Inkling-2-Mini` | `reasoning_effort="low"` | **`12/12 (100 %)`** | **`339`** | **`126,5 s`** |

### `PopQA` (mismos `57` IDs exactos de `prueba-pensar/res/hechos.jsonl`)

| Motor / Modelo | Config | `nota_repo` | `nota_estricta` | Mal / "no sé" (`repo`) | Mediana tok | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| *Ref. GTX 1650* | *`rapido`* | `30/57 (53 %)` | — | `25 / —` | `64` | — |
| *Ref. GTX 1650* | *`piensa`* | `38/57 (67 %)` | — | `19 / —` | `714` | — |
| `llama.cpp` `Qwen3.6-MTP` | `rapido`, `pp=0.0` | `32/57 (56 %)` | `29/57 (51 %)` | `25 / 0` | `47` | `100,8 s` |
| `llama.cpp` `Qwen3.6-MTP` | `rapido`, **`pp=1.5`** | **`35/57 (61 %)`** | **`32/57 (56 %)`** | `22 / 0` | `54` | `83,4 s` |
| `llama.cpp` `Qwen3.6-MTP` | `lista`, `pp=1.5` (`n=55`*) | `32/55 (58 %)` | `29/55 (53 %)` | `21 / 1` | `95` | `172,6 s` |
| **`RustingStrata` `Qwen3.6-MTP`** | `rapido`, `temp=0.7` | **`37/57 (65 %)`** | **`33/57 (58 %)`** | `20 / 0` | **`43`** | **`72,7 s`** |
| `llama.cpp` `Inkling-2-Mini` | `reasoning_effort="low"` | `23/57 (40 %)` | `23/57 (40 %)` | **`9 / 25`** *(72 % prec. al responder)* | `208` | `463,1 s` |

*\*`lista_pp15` se detuvo limpiamente en `55/57`.*

- **`presence_penalty=1.5` (guía oficial Qwen3.6):** en `PopQA` subió `32/57 → 35/57` (`3–0`, McNemar `p = 0,25`, también más rápido: `83,4 s` vs `100,8 s`).
- **MTP no perdió calidad:** `MTP rapido_pp0` (`32/57`) vs `rapido` del repo (`30/57`), `p = 0,6875`.
- **Calibración vs aciertos totales:** `Qwen3.6` acertó más en total (`37/57` vs `23/57`, nunca dijo *"no sé"*), mientras `Inkling-2-Mini` cometió `2,2×` menos errores afirmados (`9` vs `20`). Por eso, al usar `Qwen3.6` como agente, conviene instruirle explícitamente que responda *"No consta / No estoy seguro"* cuando falte evidencia.

### Duelo ampliado (`eval_duelo.py`)

| Suite | `Qwen3.6-MTP` (`RustingStrata v1.8.8`) | `Inkling-2-Mini` (`llama.cpp b13663`) | Lectura |
|---|---|---|---|
| **`SmallMath`** (`20` exactos del repo, **sin Python**, `max=4.500`) | **`11/20 (55 %)`** · `n2:5/5 n3:3/5 n4:2/5 n5:1/5` · `7` cortes · `80,1 tok/s` · `1.034,6 s` | `10/20 (50 %)` · `n2:5/5 n3:3/5 n4:2/5 n5:0/5` · `10` cortes · `34,5 tok/s` · `1.649,0 s` | Empate (`McNemar 2–1`); `Qwen3.6` `1,6×` más rápido, `Inkling` más conciso (`2.846` vs `4.142` tok medios). Comparado contra el `15/20` del repo **con Python**, dar herramientas sigue pesando más que cambiar de modelo. |
| **`long_ctx`** (`~10,3–12,7K` tok en español) | **`3/3 (100 %)`** · `~1.311 tok/s` prefill · **`57,5 s`** | `2/3 (67 %)` · `~626 tok/s` · `93,7 s` | Gana `Qwen3.6-MTP` (`RustingStrata`). |
| **`tools_es`** (`6` casos, calculadora AST segura) | **`6/6 (100 %)`** · `3.487` tok · `49,7 s` | **`6/6 (100 %)`** · **`809` tok · `30,1 s`** | Empate en precisión; `Inkling` `4,3×` más conciso. |

## Hallazgos útiles para el resto del repositorio (`prueba-pensar/` y `scripts/`)

1. **`presence_penalty` ausente en `prueba-pensar/examen.py` y `hechos.py`:** la guía oficial de `Qwen3.6-35B-A3B` sugiere `presence_penalty=1.5` para razonamiento general y chat sin pensar (`0.0` solo para código preciso). Vale la pena probarlo en `SmallMath`, donde `14/20` llegaron al tope de `8.000` tokens.
2. **Falsos positivos de `nota()` en `hechos.py`:** exactamente `3` IDs (`5906802`, `2181201`, `1012322`) pasaron con `nota_repo` y fallaron con `nota_estricta` en todas las corridas (`"Brit Marling and Zal Batmanglij"`, `"Darren Aronofsky and Ari Handel"`, y `"Charles Cornwallis, 2nd Baron Cornwallis"` cuando se pedía `"1st Earl Cornwallis"`). Dos son respuestas multi-autor aceptables y una (`1012322`) es un título distinto aceptado por `\b...\b`.
3. **Portabilidad a Windows:** `prueba-pensar/hechos.py` falla al importar `fcntl` a nivel de módulo vía `ejecutar_python.py`; `scripts/comun.py` conviene usar `urllib.request.build_opener(urllib.request.ProxyHandler({}))` para evitar proxys del sistema al llamar a `127.0.0.1`.

## Notas sobre otros tamaños y modelos evaluados

- **`Qwen4-35B-A3B` (`UD-Q4_K_M`, `32,77 GiB`):** no cabe hoy cómodamente con `32 GB` RAM (`1×32 GB`) y `41,6 GB` de *commit limit* sin ampliar `pagefile.sys` o sumar un 2.º módulo DDR5-5600.
- **`Qwen3.6-35B-A3B-MTP` `UD-IQ4_XS` (`16,96 GiB`) vs `UD-Q4_K_M` (`21,11 GiB`):** *no medido localmente todavía*. Como referencia externa, `RustingStrata` (`docs/MODELS.md`) reporta en RTX 3060 12 GB que `UD-IQ4_XS` aloja `57 %` de expertos en VRAM (`94–96 tok/s` sin MTP en Ryzen 5 7600X), frente al `42,1 %` (`4.309/10.240`, `78,4 tok/s` sin MTP) medido aquí con `UD-Q4_K_M`. `UD-Q4_K_M` conserva mayor fidelidad de pesos a costa de `4,15 GiB` más de *commit* y más fallos de caché en RAM single-channel.
- **Uso práctico con herramientas locales:** combinar `Qwen3.6-35B-A3B-MTP` en `RustingStrata` con lectura local de documentos en CPU (`PP-OCRv5 Latin` offline + `PyMuPDF`/`python-docx`/`openpyxl`) y calculadora AST segura resuelve bien los límites de aritmética mental y alucinación detectados arriba.

## Contenido y reproducción

- [`datos/velocidad_rtx3060.csv`](datos/velocidad_rtx3060.csv) — `79` filas consolidadas desde las mediciones en `llama.cpp b13663` y `RustingStrata v1.8.8` (incluidas fallidas).
- [`datos/`](datos/) — JSON crudos de `RustingStrata` (`rs_*.json`, `rs188_ctx24576_*.json`, `rs191_ctx24576_*.json`) y resultados por pregunta (`eval_mtp_resultados.jsonl`, `eval_inkling_resultados.jsonl`, `eval_rs_q36.jsonl`, `eval_rs_tb.jsonl`, `duelo_resultados.jsonl`).
- [`scripts/arrancar_strata.ps1`](scripts/arrancar_strata.ps1) — lanzador nativo recomendado (`RustingStrata v1.9.1`, `--ctx 24576 --kv q8 --chunk 2048 --mtp 2 --thinking-budget 2048 --jinja`).
- [`scripts/arrancar.ps1`](scripts/arrancar.ps1) — alternativa `llama.cpp b13663` (`-Modo mtp | estable | rapido | cpu-moe | auto`).
- [`scripts/eval_inteligencia.py`](scripts/eval_inteligencia.py) y [`scripts/eval_duelo.py`](scripts/eval_duelo.py) — suites ejecutadas (requieren bajar `muestra.json` / `hechos.json` aparte y apuntar `--repo-res` a `../prueba-pensar/res`).

## Límites

- Un solo equipo, medido en un solo día, con DDR5 en **un módulo** (`1×32 GB`): con *dual-channel* los fallos de caché MoE en CPU deberían ser menores.
- `SmallMath` aquí corrió **sin Python** y con `max=4.500` tokens, por lo que no es una comparación directa contra los `15/20` con Python de `../prueba-pensar/`.
- `popqa_lista_pp15` quedó en `55/57` y no se llegó a correr `popqa_piensa_pp15` en `llama.cpp` ni `SmallMath` con `presence_penalty=1.5`.
- Las tablas de `RustingStrata` no incluyen `vram_mib` en los JSON nativos (`10.939 MiB` se midió aparte con `nvidia-smi` durante `serve`).

Hecho con ayuda de Google Antigravity.
