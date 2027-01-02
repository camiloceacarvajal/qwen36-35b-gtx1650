# Seguimiento en RTX 3060 de 12 GB (Windows): `RustingStrata`, `Qwen4-35B-A3B` a `128K`, MTP y optimización de RAM/VRAM

Pruebas realizadas entre el 23 y el 30-12-2026 en un equipo de escritorio Windows 11 con **12 GB de VRAM** y **32 GB DDR5 en un solo módulo (single-channel)**, usando los mismos problemas de `SmallMath` y `PopQA` de [`../prueba-pensar/`](../prueba-pensar/), además de suites verificables en español, contexto largo (`12K` hasta `103K` tokens), código Python ejecutable, llamadas reales a herramientas y perfilado de RAM/*Commit*/VRAM en Windows.

> **In English:** Follow-up benchmarks on a Windows 11 desktop (RTX 3060 12 GB `sm_86`, i7-13700, 32 GB single-channel DDR5-5600, 41.6–43.2 GB commit limit).
> - **Dec 23–29 (`Qwen3.6-35B-A3B-MTP` vs `Inkling-2-Mini`):** `RustingStrata v1.8.8` reached **77.2–92.0 tok/s real decode** on ~7.25K-token runs (`12/12` `suite_es`, `37/57` `PopQA`). Upgrading to **`v1.9.1`** (`--kv q8 --chunk 2048 --mtp 2`, `ctx=24576`) packed **+236 extra MoE experts** into VRAM (`4,007 → 4,243`) and hit **99.0 %** system-prompt caching in live `serve` HTTP (`2.91 s`, **84.2 tok/s** decode; note that the `bench` `84.4 tok/s` run stopped early at ~56–78 of 512 tokens, see warning below).
> - **Dec 30–31 (`Qwen4-35B-A3B` Dynamic v3.5 at `128K` + Windows 11 resource optimization):** Across a **2-hour paired duel (`190` tests per model, `380` runs)** at `ctx=131072 --kv q4`, **`UD-IQ4_XS` (`29.84 GiB`)** tied **`UD-Q4_K_XL` (`34.10 GiB`)** statistically on overall accuracy (`114/190` vs `110/190`, `9–5` solo wins, McNemar `p = 0.424`; `9/12` vs `6/12` on executable Python, `24/40` vs `21/40` on `SmallMath-40`, `64/120` vs `66/120` on strict `PopQA-120`, `6/6` `100 %` 5-needle recall up to `103K` tokens), while packing **`+946` more GPU experts** (`4,038` vs `3,092`) and running **`+24–43 %` faster** in `bench` (`pp8K 1,377/113.9` vs `967/86.0`, `pp64K 980/100.6` vs `790/75.1`; `UD-Q4_K_XL` is `19–30 %` slower). With the final **`RustingStrata v1.9.1`** server flags (`--chunk 1024 --vram-margin 1024 --cache-ram 128 --prefill-cpu --spec-type suffix,ngram-cache --spec-draft-n-max 8 --ram-margin 8192 --auto-unload 1800`), live HTTP `serve` runs reached **~654 tok/s prefill** (16.5K prompt) and **~70–77 tok/s real decode** (verified at `104,498` tokens `5/5` exact with `4.30 s` / `99.9 %` cached follow-up), and pairing with post-turn `EmptyWorkingSet` (which reduced Windows `pagefile.sys` writes **32×**: `35.7 MB` vs `1,143.6 MB` without trim over 10 turns) + 3-tier `POST /v1/vram` auto-idle dropped idle/inter-turn system RAM from **`97.3 %` (`0.9 GB` free) to `43.1–49.9 %` (`15.9–18.0 GB` free)** with `2.84 s` VRAM wake-up preserving **`98.0 %` KV-cache**.

## El PC

- NVIDIA GeForce RTX 3060 **12 GB** (`sm_86`, controlador `572.16`, CUDA `12.8`, NVRTC `12.9.86`)
- Intel Core i7-13700 (16 núcleos: 8P + 8E, 24 hilos)
- **32 GB DDR5-5600 en 1 solo módulo (`1×32 GB`, single-channel)** (`31,71 GiB` utilizables)
- NVMe Samsung `MZVL81T0HELB-00BH1` (PCIe 4.0)
- Windows 11 Pro (`26100`), *commit limit* `41,6–43,2 GB` (`pagefile.sys` ~`10–11,5 GB`)

## Motores y modelos probados

- **`RustingStrata v1.9.1`** (`rustingstrata-windows-x86_64.exe`, `40,16 MB`, SHA-256 `2c9495752fb9afd13d2b0034706c8fe5ac28a8776c359c9dffeef1dbae8821cc`) + `nvidia-cuda-nvrtc-cu12==12.9.86` aislado (**versión nativa activa en Windows**).
- **`RustingStrata v1.8.8`** (`rustingstrata-windows-x86_64.exe`, `36,8 MiB`, base comparativa).
- **`llama.cpp 1.2.0-dev` (`b13663`, Windows CUDA 12.4)**.
- **`Qwen4-35B-A3B-UD-IQ4_XS` (`unsloth/Qwen4-35B-A3B-GGUF`, Dynamic v3.5, `29,84 GiB` en 2 shards — ganador activo a `128K`):**
  - Shard 1: `19,107 GiB` (SHA-256 `9ac1d6d207656af457571f7acd06896f0af1a71c40cd14ea1c99d2c1d2bd1832`)
  - Shard 2 (PLE/engram): `10,729 GiB` (SHA-256 `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`)
- **`Qwen4-35B-A3B-UD-Q4_K_XL` (Dynamic v3.5, `34,10 GiB` en 2 shards, comparte Shard 2 vía *hardlink* NTFS):**
  - Shard 1: `23,373 GiB` (SHA-256 `a890a0e126b81d9718d67d35f848c6e92d63d25e34984d4d2d663cedb40fd9ce`)
- **`Qwen3.6-35B-A3B-MTP-UD-Q4_K_M.gguf`** (`21,11 GiB`, SHA-256 `0b21525e972670ed59e1812e170b27c26355381f0656ecc4e25617ece7dac58b`).
- **`Qwen3.6-35B-A3B-UD-Q4_K_M.gguf`** (`20,61 GiB`, SHA-256 `ac0e2c1189e055faa36eff361580e79c5bd6f8e76bffb4ce547f167d53e31a61`).
- **`Inkling-2-Mini-UD-Q4_K_M.gguf`** (`15,47 GiB`, + drafter `dspark` `480,5 MiB`).

---

## Actualización 30-12-2026: `Qwen4-35B-A3B` (`UD-IQ4_XS` vs `UD-Q4_K_XL`), contexto `128K` y optimización de recursos en Windows 11

### 1. Velocidad real en `serve`, barrido de contexto (`24K → 64K → 128K`) y caché KV (`RustingStrata v1.9.1`)

En carga real de servidor HTTP (`/v1/chat/completions`, sin texto repetitivo artificial) con `UD-IQ4_XS` a `128K`:
- Con el ajuste final recomendado (`--chunk 1024 --vram-margin 1024 --prefill-cpu --spec-type suffix,ngram-cache --spec-draft-n-max 8 --cache-ram 128`): **`654,0 tok/s` leyendo** en un prompt de `16,5K` tokens y **`~70–77 tok/s` escribiendo** en sesiones limpias (`72,2 tok/s` media en `suite_es 12/12`; `77,1 tok/s` en seguimiento `22K` en `2,16 s` con `99,1 %` caché; en la repetición a `104.498` tokens bajo escritorio cargado al `52 %` de CPU, obtuvo `5/5` exacto a `448 pp/s` y `40,2 tg/s`, con seguimiento de `4,30 s` / `99,9 %` caché).
- En la serie previa con `--chunk 2048 --cache-ram 512`: `UD-IQ4_XS` promedió `72,9 tok/s` (`91,1 %` expert hit) frente a `62,8 tok/s` en `UD-Q4_K_XL` (`85,3 %` expert hit), y en la prueba de 5 agujas dispersas (`42,6K`, `87,6K`, `103,3K`) acertó **`100 %`** (`4,60 s` a `83,2 tok/s` en seguimiento `103K` con `99,2 %` caché).

Para dimensionar la caché KV (`24K → 64K → 128K`), se corrió además `strata bench` (texto repetitivo con MTP `100 %`) usando `--chunk 2048 --mtp 2 --cache-ram 512`:

| Modelo + Contexto + KV | VRAM KV | Expertos GPU (`hit %`) | `pp 8192` (`pp` / `tg`) | `pp 32768` (`pp` / `tg`) | `pp 65536` (`pp` / `tg`) | Observación (`bench` repetitivo) |
|---|---:|---:|---:|---:|---:|---|
| `UD-IQ4_XS` · `24K q8` | `258 MB` | `4.438` (`97,3 %`) | `1.393` / `111,7` | — | — | Base 24K |
| `UD-IQ4_XS` · `64K q8` | `681 MB` | `4.120` (`96,8 %`) | `1.411` / `109,8` | `1.217` / `105,2` | — | Sólido en 64K |
| `UD-IQ4_XS` · `64K k=q8/v=q4` | `521 MB` | `4.223` (`97,1 %`) | `1.389` / `115,5` | `1.236` / `105,2` | — | Óptimo en 64K |
| `UD-IQ4_XS` · `64K turbo4` | `361 MB` | `4.335` (`97,1 %`) | `1.178` / `106,2` | **`752,6`** / `97,1` | — | **−38 % prefill 32K en `sm_86`** |
| `UD-IQ4_XS` · `128K q8` | `1.361 MB` | `3.608` (`95,6 %`) | `1.349` / `111,1` | `1.185` / `101,5` | — | `-430` expertos vs `q4` |
| `UD-IQ4_XS` · `128K k=q8/v=q4` | `1.041 MB` | `3.823` (`96,3 %`) | `1.306` / `110,9` | `1.217` / `106,0` | — | `-215` expertos vs `q4` |
| `UD-IQ4_XS` · `128K turbo4` | `721 MB` | `4.038` (`96,7 %`) | `1.137` / `104,8` | **`734,3`** / `97,3` | — | **−38 % prefill 32K** (misma VRAM que `q4`) |
| **`UD-IQ4_XS` · `128K q4` (Ganador)** | **`721 MB`** | **`4.038` (`96,5 %`)** | **`1.377` / `113,9`** | **`1.202` / `109,1`** | **`980,5` / `100,6`** | **5,3× contexto y 100 % recuerdo hasta `104K` tok** |
| `UD-Q4_K_XL` · `128K q4` | `721 MB` | `3.092` (`92,6 %`) | `966,9` / `86,0` | `950,6` / `76,2` | `789,7` / `75,1` | `-946` expertos, **`19–30 %` más lento** *(el `+24–43 %` es ganancia de `IQ4_XS`)* |

### 2. Duelo pareado de 2 horas (`190` pruebas por modelo = `380` corridas, `112,45 min`)

Ambos modelos `Qwen4-35B-A3B` corrieron en idénticas condiciones (`RustingStrata v1.9.1`, `ctx=131072`, `--kv q4`, `--chunk 2048`, `--mtp 2`, `--cache-ram 512`):

| Suite (`n` pareados) | `UD-IQ4_XS` (`29,84 GiB`) | `UD-Q4_K_XL` (`34,10 GiB`) | Victorias únicas (`IQ4` vs `XL`, McNemar) | Velocidad / Eficiencia |
|---|---:|---:|---|---|
| **`SmallMath-40`** (`10×` niveles 2–5, sin Python) | **`24/40 (60 %)`** `[45; 74]` | `21/40 (52 %)` `[37; 67]` | `4–1` (`p = 0,375`) | **`75,8`** vs `61,2 tok/s` (`21,8` vs `27,2 min`) |
| **`PopQA-120`** (120 completas; estricto / *repo*) | `64/120 (53 %)` / `73/120` (`27` IDK) | **`66/120 (55 %)`** / `76/120` (`25` IDK) | `2–4` (`p = 0,6875`) | **`9,0`** vs `11,1 min` (`29` errores estrictos ambos) |
| **`Code-12`** (Python ejecutable con *unit tests*) | **`9/12 (75 %)`** `[47; 91]` | `6/12 (50 %)` `[25; 75]` | **`3–0`** (`p = 0,25`) | **`6,5`** vs `8,0 min` |
| **`Long-128K`** (`42K`, `87K`, `103K` tok) | **`6/6 (100 %)`** `[61; 100]` | **`6/6 (100 %)`** `[61; 100]` | `0–0` (`p = 1,0`) | Seguimiento `103K`: **`4,60 s @ 83,2`** vs `5,77 s @ 64,8 tok/s` |
| **`Agent-12`** (*tool-calling* multi-paso y rechazo) | **`11/12 (92 %)`** `[65; 99]` | **`11/12 (92 %)`** `[65; 99]` | `0–0` (`p = 1,0`) | **`196 s`** vs `260 s` (`−25 %` tiempo, `−20 %` tokens) |
| **GLOBAL (`190` pruebas pareadas)** | **`114/190 (60 %)` `[53; 67]`** | `110/190 (58 %)` `[51; 65]` | **`9–5`** (`p = 0,424`, empate estadístico) | **`50,1 min`** vs `62,3 min` · RAM libre mín. **`1,21`** vs **`0,48 GiB`** (`98 %`) |

**Conclusión del duelo:** **empate estadístico en calidad general** (`114/190` vs `110/190`, McNemar `p = 0,424`; en `PopQA-120` estricto ganó levemente `UD-Q4_K_XL` `66` vs `64`, mientras `UD-IQ4_XS` ganó `9/12` vs `6/12` en Python ejecutable y `24/40` vs `21/40` en `SmallMath-40`), **con clara ventaja operativa de `UD-IQ4_XS` en velocidad y memoria**: ahorra `4,26 GiB` en disco y RAM, aloja **`+946` expertos extra en GPU**, corre **`+24–43 %` más rápido** (`UD-Q4_K_XL` es `19–30 %` más lento) y evita el estrangulamiento del `98 %` de RAM (`0,48 GiB` libre) de `UD-Q4_K_XL`.

### 3. Optimización profunda de RAM, Commit y VRAM en Windows 11 (`32 GB` single-channel)

Tras estabilizar `UD-IQ4_XS` a `128K`, se detectó que aunque el cliente/servidor web Python consumía apenas `40–61 MB` (`0,1 %`), la RAM del sistema llegaba al **`97,3 %` (`30,8 / 31,7 GB`)** tras unos pocos turnos. Al perfilar con APIs nativas Win32 (`GetProcessMemoryInfo` / `GlobalMemoryStatusEx`), se comprobó que el responsable era Windows reteniendo páginas frías `mmap` del GGUF de `30 GiB` dentro del *Active Working Set* de `rustingstrata`.

Se ejecutaron **2 horas de experimentos controlados** (matriz de motor, ablación a `16–32K` tokens, manejo de memoria Windows y telemetría) llegando al óptimo final:

#### A. Ajuste fino de flags de `RustingStrata v1.9.1` (`UD-IQ4_XS`, `ctx=131072`, `--kv q4`)

| Parámetro | Valor óptimo | Impacto medido en `serve` real |
|---|---|---|
| `--chunk 1024` | `1024` *(vs `2048` / `dynamic`)* | *Prefill scratch* `629 → 364 MB`, **`+185` expertos GPU** (`3.720 → 3.905` con margen `1024`; con margen `512` sube `+174`: `4.038 → 4.212`), baja pico RAM `84,0 % → 81,4 %` y evita disparos del *watchdog*. *(Nota: los tiempos `2,16–3,10 s` vs `6,52–7,15 s` anotados antes correspondían a respuestas de distinto largo de tokens.)* |
| `--vram-margin 1024` | `1024` MiB *(vs `512` / `1536` / `2560`)* | En Windows WDDM el *Commit privado* baja **1:1 con la VRAM reservada** (`11,42 → 10,78 GB`): deja **`1,78 GB` VRAM libre permanente**, `3.905` expertos GPU y `2,6–3,5 GB` Commit libre. |
| `--cache-ram 128` | `128` MiB *(vs `0` / `256` / `1024`)* | Preserva **`97,6 %` de caché KV tras compactar** el historial ahorrando `896 MB` vs `1024`. Con `0` el reuso cayó a **`0,0 %`**. |
| `--prefill-cpu` | Activado *(adaptativo, sin `--cpu-frac`)* | Prompt `16,5K`: **`+13,3 %` prefill** (`577,4 → 654,0 tok/s`), **`+3,0 %` decode** (`70,3 → 72,4 tok/s`), **`−3,3 pp` pico RAM** (`89,6 % → 86,3 %`), `12/12` `suite_es`. |
| `--spec-type suffix,ngram-cache --spec-draft-n-max 8` | Combinado con `--mtp 2` | Mejor velocidad mixta: **`79,1 tok/s`** en extracción literal (`+15 %` vs `68,8` solo MTP) y **`61,4 tok/s`** en prosa libre. |
| `--ram-margin 8192` + `--auto-unload 1800` + `STRATA_PRELOAD_PLE=0` | Activados | `--ram-margin 8192` limita la memoria propia del motor (no cuenta el archivo `mmap`), `--auto-unload 1800` descarga GPU/RAM tras 30 min sin chat, y `STRATA_PRELOAD_PLE=0` explicita el valor que `v1.9.1` ya trae apagado por defecto. |

#### B. Liberación de RAM `mmap` en Windows sin permisos de administrador (`EmptyWorkingSet`)

En Windows 11, un proceso sin elevación **no puede** contener el crecimiento de páginas `mmap` de solo lectura mediante `SetProcessWorkingSetSizeEx` (en nuestras pruebas `C4_hard_ws_cap_4GiB` y `C5_hard_ws_cap_6GiB` crecieron igual hasta `13,2–14,3 GiB`). Sin embargo, **`psapi.EmptyWorkingSet` funciona sin privilegios de administrador** y mueve instantáneamente las páginas frías al *Standby Cache* de Windows (siguen en RAM disponibles para *soft page faults* si el modelo vuelve a usarlas, pero Windows las entrega de inmediato a cualquier otra aplicación que necesite memoria):

```python
import ctypes

def trim_working_set(pid: int) -> bool:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    # PROCESS_SET_QUOTA (0x0100) | PROCESS_QUERY_LIMITED_INFORMATION (0x1000)
    h = k32.OpenProcess(0x1100, False, pid)
    if not h:
        return False
    try:
        return bool(psapi.EmptyWorkingSet(h))
    finally:
        k32.CloseHandle(h)
```

- **Cuándo llamarlo:** 1) tras completar el *warm-up* de arranque (`WS 8,47 → 0,02–0,11 GB`, RAM `82,2 % → 49,7–55,8 %`), 2) al finalizar cada turno de chat, 3) justo antes de lanzar subprocesos pesados y 4) mediante un *watchdog* solo de emergencia en **`>= 84 %`** de RAM (con `10 s` de *cooldown*).
- **Resultado verificado:** la RAM en reposo y entre turnos pasó de **`97,3 %` (`0,9 GB` libre)** a **`43,1–49,9 %` (`15,9–18,0 GB` libres)** con `rustingstrata WS = 0,00–0,11 GB`, manteniendo `suite_es 12/12` (`72,2 tok/s`) y seguimiento en contexto de `22K` en **`2,16 s` (`99,1 %` caché KV)**.
- **Auditoría de escrituras al SSD (`pagefile.sys`, 31-12-2026):** midiendo `Win32_PerfRawData_PerfOS_Memory.PagesOutputPersec` y `Win32_PageFileUsage` en 10 turnos reales idénticos, **con `EmptyWorkingSet`** Windows escribió **`35,74 MB`** (`9.150` páginas; `pagefile` `2.043 → 1.855 MB`, RAM `46,7 → 47,0 %`), frente a **`1.143,64 MB`** (`292.772` páginas; **`32×` más**) **sin `EmptyWorkingSet`** (`pagefile` `1.084 → 2.093 MB`, RAM `83,0 → 96,5 %`, pico `98,2 %`). Como casi todo el *Working Set* recortado son vistas limpias `mmap` del GGUF, devolverlas a *Standby Cache* **evita** que Windows pagine memoria privada modificada por presión de RAM. (Ver [`scripts/vram_idle_y_memoria.py`](scripts/vram_idle_y_memoria.py).)

#### C. Auto-reposo VRAM en 3 niveles (`POST /v1/vram`) y telemetría de cero subprocesos

1. **Auto-reposo de VRAM (`5 min` inactivo → `POST /v1/vram {"reserve_mib": 4096}` + trim):** libera `~3,1 GB` de VRAM (`1.746 → 4.818–4.847 MiB` libres) y **`+3,15 GB` de Windows Commit** (`2,59 → 5,74–6,0 GB` libres). Al llegar el siguiente mensaje, `POST /v1/vram {}` despierta el servidor en **`2,84 s`** y **preserva el `98,0 %` de la caché KV** (`4.638 / 4.735` tokens; respuesta exacta en `3,05 s` a `69,5 tok/s`). A los `30 min` inactivo actúa `--auto-unload 1800` (descarga total).
2. **Telemetría nativa (`nvml.dll` + `OpenProcess` cacheado) vs subprocesos:** reemplazar el muestreo con `nvidia-smi.exe` + `tasklist.exe` (`394,7 ms` por consulta, ~`1.800` procesos/hora) por llamadas `ctypes` directas a `nvml.dll` (`0,008 ms`) y `OpenProcess`/`GetProcessMemoryInfo` cacheado por PID (`0,0039 ms`, **`1.821×` más rápido** que `CreateToolhelp32Snapshot`) bajó el costo a **`0` subprocesos/hora** y `/api/metrics` a `6,4–14,3 ms`.
3. **Lanzador sin *wrappers* + compresión HTTP `gzip`:** lanzar directamente `rustingstrata` oculto + `pythonw.exe` (sin consolas PowerShell residentes) redujo el arranque total a **`4,8 s`** con `0` procesos PowerShell, y habilitar `gzip` en el servidor local redujo respuestas HTML/JSON en **`73,5–83,1 %`**.

### 4. Lo que NO funcionó en esta ronda (30-12-2026)

1. **`--kv turbo4` en `RTX 3060` (`sm_86`):** usa la misma VRAM que `--kv q4` (`721 MB` a `128K`), pero el prefill a `32K` cae **`−38 %`** (`734–753` vs `1.179–1.202 tok/s`).
2. **`--chunk dynamic` en Windows (`32 GB` RAM):** reservó `9,5 GB` de estado (`3.556` exp.), disparó la RAM al **`98,0 %`** y dejó solo **`0,36 GB`** de *Commit* libre.
3. **`--chunk 4096 --mtp 1`** (recomendado por `calibrate` en prompts cortos): perdió **`−15 %` en decode** (`92,9` vs `109,8 tok/s`) por perder expertos en VRAM.
4. **`--cache-ram 0`:** rompió el reuso de prefijo tras compactación (**`97,6 % → 0,0 %`** cache hit). Usar `128` como piso seguro.
5. **`--prefill-cpu --cpu-frac 0.5`:** empeoró prefill (`410,9` vs `654,0 tok/s` adaptativo) e introdujo un error de extracción exacta en el test de `16,5K` tokens. Usar `--prefill-cpu` sin fijar fracción manual.
6. **`--prompt-cache` entre reinicios (`v1.9.1`):** generó `373 MB` en disco, pero devolvió `cached_tokens = 0` al reiniciar con una pregunta distinta compartiendo el mismo *system prompt*.
7. **`reasoning_effort="low"` por defecto:** bajó `suite_es` de `12/12` a `11/12` y alternar `reasoning_effort` a mitad de una sesión invalida el prefijo KV (mejor mantener niveles con `thinking_budget` cuando se desea conservar `100 %` de caché entre turnos).
8. **Watchdog `EmptyWorkingSet` agresivo durante el prefill (`74 %` cada `3–6 s`):** disparó `12–25` trims en medio del cálculo y costó **`−11 %` a `−18 %` de velocidad** (`72,8 → 60,0–64,9 tok/s`). Mantenerlo únicamente como red de emergencia en `>= 84 %` + trim limpio al terminar cada turno.

---

## Resumen de velocidad histórico (`Qwen3.6-35B-A3B` e `Inkling-2-Mini`, 23–29 dic)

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

*Nota honesta sobre `bench` de `RustingStrata` con MTP:* con texto sintético repetitivo (`rs_qwen36_mtp1.json` y `rs_qwen36_mtp2.json`) MTP aceptó `100 %` (`107–109,8 tok/s` con `--mtp 1` y `123,1–127,8 tok/s` con `--mtp 2`). Para uso real conviene mirar los valores de **`serve` no repetitivo (`77,2–92,0 tok/s` en Qwen3.6; `69–83 tok/s` en Qwen4 a `128K`)**, los sostenidos (`76,7–96,5 tok/s`) y la serie con `--prompt-file` real en `v1.9.1` abajo.

## Actualización 29-12-2026: `RustingStrata v1.9.1` + `--kv q8 --chunk 2048` a `ctx=24576` (`Qwen3.6-MTP`)

Tras los hallazgos de [`../qwen4-y-rustingstrata/`](../qwen4-y-rustingstrata/) en la GTX 1650 (`--kv q8` y `--chunk 2048`), se midió `RustingStrata v1.8.8` vs **`v1.9.1`** en esta misma RTX 3060 de 12 GB usando `ctx=24576`, `--mtp 2` y `bench --prompt-file` con prosa técnica real en español (`pp=4096`, `tg=256`, `reps=2`):

| Motor y opciones (`ctx=24576`, `--mtp 2`) | Decode media (pico) | Prefill | Expertos en GPU (de `10.496`) | Mejora vs `v1.8.8` |
|---|---:|---:|---:|---:|
| `v1.8.8` base (`kv=f16`, `chunk=4096`) | `49,3` (`63,1`) tok/s | `813,6` tok/s | `4.007` | base |
| `v1.9.1` base (`kv=f16`, `chunk=4096`) | `59,4` (`68,3`) tok/s | `1.400,8` tok/s | `3.977` | `+20,5 %` decode / `+72 %` prefill |
| `v1.9.1` + `--kv q8` (`chunk=4096`) | `75,2` (`79,3`) tok/s | **`1.652,3`** tok/s | `4.110` (`+103`) | `+52,5 %` decode / `+103 %` prefill |
| **`v1.9.1` + `--kv q8 --chunk 2048`** | `84,4` (`100,1`) tok/s *(ver aviso)* | **`1.211,0`** tok/s | **`4.243` (`+236`)** | `+49 %` prefill *(decode no comparable)* |
| `v1.9.1` + `--kv q8 --chunk 1024` | `81,8` (`85,6`) tok/s | `793,1` tok/s | `4.305` (`+298`) | menor decode y `-35 %` prefill en 24K |

> **Advertencia (29-12-2026): el `+71,2 %` de decode en `bench` no está demostrado.** `bench` termina cuando el modelo escribe el fin de texto, aunque falten tokens, y no lo avisa. Según los borradores MTP guardados en cada JSON, la corrida de `84,4` tok/s (`rs191_ctx24576_kvq8_c2048.json`, 34 de 44 aceptados) escribió solo unos 56–78 de los 512 tokens pedidos. Las otras escribieron bastante más, y cada una un largo distinto (entre unos 220 y 500). Las columnas de prefill y de expertos no dependen de esto. Falta repetir las cinco con el mismo largo de respuesta.

- **Validación en `serve` HTTP real (`--ctx 24576 --kv q8 --chunk 2048 --mtp 2 --jinja`, sin pensar, `temp=0`):**
  - **1.ª consulta (fría, `3.724` tokens de *system prompt*):** `HTTP 200`, **`74,6 tok/s`** reales (`MTP 115/149 = 77,2 %`).
  - **2.ª consulta (caché compartida de *system prompt* en `v1.9.1`):** `HTTP 200`, **`3.686 / 3.723` tokens cacheados (`99,0 %` hit)**, **`2,91 s`** de punta a punta y **`84,2 tok/s`** reales (`MTP 96/124 = 77,4 %`).
  - **Llamada real a herramientas (`tools` JSON):** `HTTP 200` en `5,60 s`, argumentos JSON válidos, cero errores 500.
  - **VRAM medida con `nvidia-smi` bajo carga (`ctx=24576`):** `10.815 MiB / 12.288 MiB` (`1.301 MiB` libres).

## Lo que NO funcionó o trampas encontradas en Windows (`llama.cpp` y `v1.8.8`)

1. **`--moe-cache-fit` en `llama.cpp b13663`** deja `--moe-cache-cpu-share` en `0.00` y se queda en **`29,4 / 225 tok/s`**. Fijar `--n-cpu-moe` + `--moe-cache-mib` + `--moe-cache-cpu-share 0.97` prácticamente **duplicó** el rendimiento sin MTP (`50,4–58,1 tok/s`).
2. **`--no-host` desactiva la caché MoE:** mostró `MoE cache is disabled` y cayó a `16,9 tok/s` (`3,1 tok/s` prefill). No combinar con `--moe-cache-mib`.
3. **`-ctk q8_0 -ctv q8_0`** en `Qwen3.6` (Gated DeltaNet) solo ahorró **`218 MiB`** de VRAM y bajó **`2,2 tok/s`** (`48,8 → 46,6`).
4. **`--spec-type ngram-mod`** empeoró en `llama.cpp` (`48,8 → 45,3 tok/s`), igual que en la GTX 1650 (en cambio en `RustingStrata v1.9.1`, `suffix,ngram-cache` combinado con `--mtp 2` sí mejoró).
5. **Límite de *commit* en Windows (`41,6 GB`):** con `--load-mode none` + `34+3840` o `MTP 31+1536` puede fallar con `unable to allocate CUDA_Host buffer` si quedan `<20 GB` libres. En `llama.cpp`, `mmap` + `32+2048` pasó `7/7`; en **`RustingStrata`** no hubo ningún fallo de `CUDA_Host`.
6. **Drafter de `Inkling-2-Mini`:** `dspark` (`480,5 MiB`) empeoró a `12–25 tok/s` en híbrido (`40,5 %` aceptación); el drafter ATX falló por vocabulario (`201024` vs `200058`).
7. **`RustingStrata v1.8.8` ignora `reasoning_budget_tokens`:** requiere la bandera CLI **`--thinking-budget 2048`** (o `thinking_budget` en JSON). Sin ella, `suite_es` bajó de `12/12` a `8/12` por cortes dentro de `<think>`.
8. **Hilos (`-t`):** en el i7-13700 (8P+8E), `-t 6`–`8` (solo *P-cores*) rindió mejor que usar 12–16 hilos mezclando *E-cores* (también confirmado por `strata calibrate` en `Qwen4 UD-IQ4_XS`, que eligió `threads=8`).
9. **`--ctx-checkpoints 32`:** bajó la 2.ª pregunta sobre `6.624` tokens de `6,2 s` a **`0,5 s`**.

## Pruebas de inteligencia y duelo inicial (`Qwen3.6-MTP` vs `Inkling-2-Mini`)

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
| **`RustingStrata v1.9.1` `Qwen4 UD-IQ4_XS` (`128K q4`)** | **`--thinking-budget 1024, pp=1.5, --prefill-cpu`** | **`12/12 (100 %)`** | — | **`72,2 tok/s` media** |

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

### Duelo ampliado (`eval_duelo.py`, `Qwen3.6-MTP` vs `Inkling-2-Mini`)

| Suite | `Qwen3.6-MTP` (`RustingStrata v1.8.8`) | `Inkling-2-Mini` (`llama.cpp b13663`) | Lectura |
|---|---|---|---|
| **`SmallMath`** (`20` exactos del repo, **sin Python**, `max=4.500`) | **`11/20 (55 %)`** · `n2:5/5 n3:3/5 n4:2/5 n5:1/5` · `7` cortes · `80,1 tok/s` · `1.034,6 s` | `10/20 (50 %)` · `n2:5/5 n3:3/5 n4:2/5 n5:0/5` · `10` cortes · `34,5 tok/s` · `1.649,0 s` | Empate (`McNemar 2–1`); `Qwen3.6` `1,6×` más rápido, `Inkling` más conciso (`2.846` vs `4.142` tok medios). |
| **`long_ctx`** (`~10,3–12,7K` tok en español) | **`3/3 (100 %)`** · `~1.311 tok/s` prefill · **`57,5 s`** | `2/3 (67 %)` · `~626 tok/s` · `93,7 s` | Gana `Qwen3.6-MTP` (`RustingStrata`). |
| **`tools_es`** (`6` casos, calculadora AST segura) | **`6/6 (100 %)`** · `3.487` tok · `49,7 s` | **`6/6 (100 %)`** · **`809` tok · `30,1 s`** | Empate en precisión; `Inkling` `4,3×` más conciso. |

## Hallazgos útiles para el resto del repositorio (`prueba-pensar/` y `scripts/`)

1. **`presence_penalty` ausente en `prueba-pensar/examen.py` y `hechos.py`:** la guía oficial de `Qwen3.6` / `Qwen4` sugiere `presence_penalty=1.5` para razonamiento general y chat sin pensar (`0.0` solo para código preciso).
2. **Falsos positivos de `nota()` en `hechos.py`:** exactamente `3` IDs (`5906802`, `2181201`, `1012322`) pasaron con `nota_repo` y fallaron con `nota_estricta` en todas las corridas (`"Brit Marling and Zal Batmanglij"`, `"Darren Aronofsky and Ari Handel"`, y `"Charles Cornwallis, 2nd Baron Cornwallis"` cuando se pedía `"1st Earl Cornwallis"`).
3. **Portabilidad a Windows:** `prueba-pensar/hechos.py` falla al importar `fcntl` a nivel de módulo vía `ejecutar_python.py`; en `scripts/comun.py` conviene usar `urllib.request.build_opener(urllib.request.ProxyHandler({}))` para evitar proxys del sistema al llamar a `127.0.0.1`.

## Contenido y reproducción

- [`NOTAS-PROXIMAS-PRUEBAS-197.md`](NOTAS-PROXIMAS-PRUEBAS-197.md) — lista corta de pruebas pendientes al actualizar este equipo a `RustingStrata v1.9.7` (`STRATA_CUDA_BLAS=1`, `STRATA_CUDA_QSA_GATHER`, y revisión previa del Borrador B por el cambio `3d943929` en Windows).
- [`NOTAS-REVISION-2026-12-30.md`](NOTAS-REVISION-2026-12-30.md) — notas de revisión del 30-12 y respuestas verificadas en vivo (31-12-2026).
- [`BORRADOR_REPORTE_RUSTINGSTRATA.md`](BORRADOR_REPORTE_RUSTINGSTRATA.md) — reporte técnico reproducible para `RustingStudio/RustingStrata` (feedback Windows `--ple-rows disk` + benchmarks `strata.bench.v1` a `24K/64K/128K` y optimización de recursos).
- [`datos/velocidad_rtx3060.csv`](datos/velocidad_rtx3060.csv) — `79` filas consolidadas desde las mediciones en `llama.cpp b13663` y `RustingStrata v1.8.8` (incluidas fallidas).
- [`datos/`](datos/) — JSON de `RustingStrata` hasta el 29-12 (`rs_*.json`, `rs188_ctx24576_*.json`, `rs191_ctx24576_*.json`), resultados por pregunta anteriores (`eval_*.jsonl`, `duelo_resultados.jsonl`) y la nueva carpeta [`datos/2026-12-30/`](datos/2026-12-30/) con los `15` `bench` (`24K/64K/128K`), `380` filas saneadas del duelo de 2 h, matrices de RAM/*Commit* y mediciones A.1/A.2/A.5 del 31-12 *(los enunciados con contexto laboral de `Code-12`/`Agent-12`/`Long-128K` se omitieron por privacidad)*.
- [`scripts/arrancar_strata.ps1`](scripts/arrancar_strata.ps1) — lanzador del servidor `RustingStrata v1.9.1` (`Qwen4-35B-A3B-UD-IQ4_XS`, `ctx=131072`, `--kv q4`, `--chunk 1024`, `--vram-margin 1024`, `--mtp 2`, `--spec-type suffix,ngram-cache --spec-draft-n-max 8`, `--prefill-cpu`, `--cache-ram 128`, `--ram-margin 8192`, `--auto-unload 1800`). No incluye el recorte `EmptyWorkingSet` ni el auto-reposo VRAM de 5 min (disponibles en [`scripts/vram_idle_y_memoria.py`](scripts/vram_idle_y_memoria.py)). Para código preciso, desactivar `presence_penalty`: `.\rtx3060-12gb\scripts\arrancar_strata.ps1 -PresencePenalty 0`.
- [`scripts/vram_idle_y_memoria.py`](scripts/vram_idle_y_memoria.py) — utilidad en Python para auto-reposo VRAM (`POST /v1/vram`) y recorte `EmptyWorkingSet` en Windows 11.
- [`scripts/arrancar.ps1`](scripts/arrancar.ps1) — alternativa `llama.cpp b13663` (`-Modo mtp | estable | rapido | cpu-moe | auto`).
- [`scripts/eval_inteligencia.py`](scripts/eval_inteligencia.py) y [`scripts/eval_duelo.py`](scripts/eval_duelo.py) — suites ejecutadas (requieren bajar `muestra.json` / `hechos.json` aparte y apuntar `--repo-res` a `../prueba-pensar/res`).

## Límites

- Un solo equipo, medido en diciembre de 2026 con DDR5 en **un módulo** (`1×32 GB`): con *dual-channel* (`2×32 GB`) los fallos de caché MoE en CPU y el límite de *Commit* mejorarían de forma sustancial.
- En el duelo de 2 horas de `Qwen4` (`190` pruebas pareadas), la ventaja global de `UD-IQ4_XS` (`114/190`) sobre `UD-Q4_K_XL` (`110/190`) tiene `McNemar p = 0,424` (empate estadístico en calidad; la victoria decisiva es en velocidad `+24–43 %`, `+946` expertos en GPU y margen de RAM).
- `SmallMath` aquí corrió **sin Python**, por lo que no es una comparación directa contra el `15/20` con Python de `../prueba-pensar/`.
- La técnica de `EmptyWorkingSet` reduce la presión de RAM activa devolviendo páginas frías al *Standby Cache* de Windows; no reduce el *Commit Charge* de las asignaciones privadas CUDA (para bajar *Commit* lo que funciona linealmente 1:1 es `--vram-margin` y `POST /v1/vram`).

Hecho con ayuda de Google Antigravity.
