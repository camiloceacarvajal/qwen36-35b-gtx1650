# Borrador de reporte técnico para `RustingStudio/RustingStrata`

> **Borrador técnico pendiente de revisión** antes de abrir *issue* o comentario en `RustingStudio/RustingStrata`. Puedes copiar secciones individuales para abrir un *issue*, comentar en el PR `#682` (`--ple-rows disk`), o enviar un reporte de verificación estilo `#656`.
> Todo el contenido siguiente es estrictamente técnico (hardware, motor, cuantizaciones públicas de Unsloth y salidas reproducibles de `rustingstrata`); no incluye datos privados ni rutas personales.

---

## 1. Entorno y modelos probados (100 % reproducible)

- **Motor:** `RustingStrata v1.9.1` (`rustingstrata-windows-x86_64.exe`, backend `cuda` + NVRTC `12.9`)
- **Equipo:** Windows 11 x64 · HP Z2 SFF G9 · Intel Core i7-13700 (8P+8E, 24 hilos) · **NVIDIA GeForce RTX 3060 12 GB (`sm_86`)** · **31,71 GiB RAM DDR5-5600 (`1×32 GB`, single-channel)** · NVMe Samsung `MZVL81T0HELB-00BH1`
- **Modelos (`unsloth/Qwen4-35B-A3B-GGUF`, actualización *Unsloth Dynamic v3.5*, 28-12-2026):**
  1. `Qwen4-35B-A3B-UD-Q4_K_XL` (`34,10 GiB` total):
     - Shard 1: `23,373 GiB` (`25.096.552.544` B, SHA-256 `a890a0e126b81d9718d67d35f848c6e92d63d25e34984d4d2d663cedb40fd9ce`)
     - Shard 2 (PLE/engram): `10,729 GiB` (`11.520.258.240` B, SHA-256 `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`)
  2. `Qwen4-35B-A3B-UD-IQ4_XS` (`29,84 GiB` total; comparte el mismo Shard 2 mediante *hardlink* NTFS):
     - Shard 1: `19,107 GiB` (`20.516.282.464` B, SHA-256 `9ac1d6d207656af457571f7acd06896f0af1a71c40cd14ea1c99d2c1d2bd1832`)
     - Shard 2 (PLE/engram): idéntico al anterior (`419b9385...`)

---

## 2. Borrador A — Bug menor en `GET /v1/models` (`reasoning_efforts` vacío para `qwen4exp`)

**Título sugerido (Issue):**
`[Bug] GET /v1/models returns empty reasoning_efforts: [] for Qwen4-35B-A3B (arch: qwen4exp)`

**Cuerpo en inglés listo para copiar:**

```markdown
### Summary
On `RustingStrata v1.9.1` (Windows x64, CUDA), `GET /v1/models` reports `"reasoning_effort": []` and `"reasoning_efforts": []` for `Qwen4-35B-A3B` (`arch: "qwen4exp"`, Unsloth Dynamic v3.5 GGUFs), even though `docs/MODELS.md` documents `reasoning_effort` support (`xhigh`, `high`, `low`, `off`) for Qwen4.

### Environment
- RustingStrata: `v1.9.1` (`rustingstrata-windows-x86_64.exe`)
- OS / GPU: Windows 11 x64, RTX 3060 12 GB (`sm_86`), NVRTC 12.9
- Model: `unsloth/Qwen4-35B-A3B-GGUF` (`UD-Q4_K_XL` and `UD-IQ4_XS`, Dynamic v3.5, `arch: "qwen4exp"`)

### Command
```powershell
rustingstrata-windows-x86_64.exe serve `
  --model Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf `
  --gpu --backend cuda --ctx 24576 --kv q8 --chunk 2048 --mtp 2 --cache-ram 1024 --jinja --addr 127.0.0.1:8090
```

### Actual response (`GET /v1/models`)
```json
{
  "data": [
    {
      "id": "Qwen4-35B-A3B-UD-Q4_K_XL",
      "meta": {
        "n_ctx": 24576,
        "n_ctx_train": 1048576,
        "reasoning_effort": []
      },
      "object": "model",
      "owned_by": "strata",
      "reasoning_efforts": []
    }
  ],
  "object": "list"
}
```

### Expected
Advertise the supported Qwen4 reasoning effort levels (`["off", "low", "high", "xhigh"]`) in `/v1/models` so OpenAI-compatible UIs/clients that auto-discover reasoning effort options don't disable effort selection for `qwen4exp`.
```

---

## 3. Borrador B — Feedback de Windows (32 GB RAM) sobre `--ple-rows disk` (PR `#682` / `#671` / `2c55eef`) y *Working Set* `mmap`

**Contexto:** Actualmente `--ple-rows disk` usa `O_DIRECT` (solo Linux). En Windows 11 con 32 GB de RAM + RTX 3060 12 GB, el Shard 2 de `10,73 GiB` y los expertos fríos en CPU entran al *Active Working Set* de Windows y presionan la RAM reportada como ocupada cuando hay otras aplicaciones de escritorio abiertas en paralelo.

**Comentario en inglés listo para copiar (p. ej. en `#682` o en un *Feature Request* aparte):**

```markdown
### Windows 11 (32 GB RAM + RTX 3060 12 GB) field note for `--ple-rows disk` & Windows Working Set

Running `Qwen4-35B-A3B` (2-shard Unsloth Dynamic v3.5 GGUFs, `10.73 GiB` PLE/engram shard 2) on Windows 11 x64 (`i7-13700`, `31.7 GiB` RAM single-channel, `RTX 3060 12 GB`, Samsung PCIe 4.0 NVMe) with `RustingStrata v1.9.1`:

- At `ctx=24576 --kv q8 --chunk 2048 --mtp 2 --cache-ram 1024`:
  - **`UD-Q4_K_XL` (`23.37 + 10.73 GiB`):** free physical RAM dropped to **`0.29–0.89 GiB`** (`0.74–3.62 GiB` free commit) across 112 consecutive agentic requests (0 crashes).
  - **`UD-IQ4_XS` (`19.11 + 10.73 GiB`):** free physical RAM stayed at **`1.05–1.66 GiB`** (`3.56–4.59 GiB` free commit) across the same 112 requests (0 crashes).
- At `ctx=131072 --kv q4 --chunk 1024 --vram-margin 1024 --mtp 2 --cache-ram 128 --ram-margin 8192` with `STRATA_PRELOAD_PLE=0`:
  - Windows keeps touched read-only `mmap` GGUF pages inside the process Active Working Set (`10–14 GiB`), pushing system RAM to `88–97 %` even while idle between turns.
  - Calling Win32 `EmptyWorkingSet` (no admin required) once after startup warm-up and once at the end of each chat turn demotes cold pages to Windows Standby Cache, dropping reported system RAM from **`97.3 %` (`0.9 GiB` free) down to `43.1–49.9 %` (`15.9–18.0 GiB` free)** with `rustingstrata` WS at `0.00–0.11 GiB`, while subsequent turns stay fast (`~69–77 tok/s`) via soft page faults from Standby. (By contrast, `SetProcessWorkingSetSizeEx` without elevation did not prevent read-only `mmap` views from growing to `13–14 GiB`.)

Two Windows-side improvements would help 32 GB Windows workstations tremendously:
1. Supporting Windows unbuffered I/O (`FILE_FLAG_NO_BUFFERING` / aligned reads) for `--ple-rows disk` — combined with the bounded row cache in #682 and the Windows RAM governor (`2c55eef`).
2. An optional post-request / idle `EmptyWorkingSet` flag on Windows (e.g., `--win-trim-idle`), avoiding aggressive mid-prefill trims (which we measured cost `-11 %` to `-18 %` speed when triggered every 3–6 s).

Happy to test a Windows build on this RTX 3060 12 GB + NVMe machine.
```

---

## 4. Borrador C — Reporte reproducible de rendimiento `v1.9.1` en Windows CUDA `sm_86` (`RTX 3060 12 GB`)

### Comandos oficiales ejecutados (`ctx=24832`)
```powershell
# UD-Q4_K_XL (calibración: strata calibrate --ctx 24576 --kv q8 --cache-ram 1024 --samples 6 --reps 1 -> best mtp=1, short=32, avx_vnni=1)
rustingstrata-windows-x86_64.exe bench --model Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --gpu --backend cuda --ctx 24832 --kv q8 --chunk 2048 --mtp 0 --cache-ram 1024 --pp 512,8192,24576 --tg 128 --reps 2 --json-out bench_qwen4_xl_mtp0.json
rustingstrata-windows-x86_64.exe bench --model Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --gpu --backend cuda --ctx 24832 --kv q8 --chunk 2048 --mtp 2 --cache-ram 1024 --pp 512,8192,24576 --tg 128 --reps 2 --json-out bench_qwen4_xl_mtp2.json

# UD-IQ4_XS (mismo comando, defaults sin calibrar)
rustingstrata-windows-x86_64.exe bench --model Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf --gpu --backend cuda --ctx 24832 --kv q8 --chunk 2048 --mtp 0 --cache-ram 1024 --pp 512,8192,24576 --tg 128 --reps 2 --json-out bench_qwen4_iq4xs_mtp0.json
rustingstrata-windows-x86_64.exe bench --model Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf --gpu --backend cuda --ctx 24832 --kv q8 --chunk 2048 --mtp 2 --cache-ram 1024 --pp 512,8192,24576 --tg 128 --reps 2 --json-out bench_qwen4_iq4xs_mtp2.json
```

### Resultados oficiales (`strata.bench.v1`, `tg=128`, `reps=2`, `ctx=24832`, `kv=q8`, `chunk=2048`)

| Cuantización | MTP | Expertos GPU | Hit rate | `pp 512` (prefill / decode) | `pp 8192` (prefill / decode) | `pp 24576` (prefill / decode) | Tráfico exp. |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`UD-Q4_K_XL`** (`23,37 + 10,73 GiB`) | `0` | `3.526 / 10.240` | `96,6 %` | `428,1` / `62,0 tok/s` | `1.369,6` / `65,0 tok/s` | `1.235,9` / `63,4 tok/s` | `637,5 MB/tok` (`44,2 GB/s`) |
| **`UD-Q4_K_XL`** (`23,37 + 10,73 GiB`) | `2` | `3.420 / 10.496` | `95,8 %` | `425,2` / `96,4 tok/s` | `1.323,7` / `106,2 tok/s` (`108,5` máx) | `1.145,7` / `99,6 tok/s` | `654,0 MB/tok` (`74,4 GB/s`) |
| **`UD-IQ4_XS`** (`19,11 + 10,73 GiB`) | `0` | `4.590 / 10.240` | `98,3 %` | `588,0` / `70,9 tok/s` | `1.560,3` / `73,9 tok/s` | `1.366,2` / `70,0 tok/s` | `520,0 MB/tok` (`40,8 GB/s`) |
| **`UD-IQ4_XS`** (`19,11 + 10,73 GiB`) | `2` | `4.438 / 10.496` | `97,9 %` | `509,8` / `103,7 tok/s` | `1.433,5` / `109,9 tok/s` (`115,0` máx) | `1.316,0` / `107,4 tok/s` | `536,5 MB/tok` (`64,7 GB/s`) |

*(Nota: en `bench` repetitivo el borrador MTP alcanza `510/510` = `100 %`. En carga real no repetitiva de servidor HTTP `/v1/chat/completions` — 112 solicitudes cada uno, con tool-calling y hasta ~22K tokens de contexto — los valores reales fueron:*
- *`UD-Q4_K_XL`: decode medio **`62,8 tok/s`** (`32,9–82,6`), expert hit rate medio **`85,3 %`**, MTP aceptados **`76,8 %`** (`50,0–96,6 %`), 0 errores.*
- *`UD-IQ4_XS`: decode medio **`72,9 tok/s`** (`40,2–92,5`), expert hit rate medio **`91,1 %`**, MTP aceptados **`77,4 %`** (`100 %` pico), 0 errores.*
*)*

### Nota adicional de calibración (`UD-Q4_K_XL` y `UD-IQ4_XS`)
- `UD-Q4_K_XL` (`strata calibrate --ctx 24576 --kv q8 --cache-ram 1024 --pp 512,2048 --tg 64 --samples 6 --reps 1`): eligió `chunk=4096, mtp=1, short=32, avx_vnni=1, threads=16` (`score 1.124` vs baseline `mtp=0`, `draft 70,7 %`).
- `UD-IQ4_XS` (mismo comando): eligió **`threads=8`** (los 8 *P-cores* del i7-13700 superaron en >2 % a los 16 hilos, `score 1.275`), `chunk=4096, mtp=1, short=32, avx_vnni=1` (`draft 67,1 %`).

### 4.1. Actualización 30-12-2026 — Escalado a `128K` (`ctx=131200`), matriz KV (`q8` / `k=q8 v=q4` / `q4` / `turbo4`) y `POST /v1/vram`

Probado en la misma RTX 3060 12 GB (`sm_86`, `--chunk 2048 --mtp 2 --cache-ram 512`):

| Modelo + KV (`ctx`) | KV VRAM | Expertos GPU (`hit%`) | `pp 8192` (`pp`/`tg`) | `pp 32768` (`pp`/`tg`) | `pp 65536` (`pp`/`tg`) | Notas |
|---|---:|---:|---:|---:|---:|---|
| `UD-IQ4_XS` · `64K q8` | `681 MB` | `4.120` (`96,8 %`) | `1.411` / `109,8` | `1.217` / `105,2` | — | Sólido |
| `UD-IQ4_XS` · `64K k=q8/v=q4` | `521 MB` | `4.223` (`97,1 %`) | `1.389` / `115,5` | `1.236` / `105,2` | — | Óptimo en 64K |
| `UD-IQ4_XS` · `64K/128K turbo4` | `361`/`721 MB` | `4.335`/`4.038` | `1.178`/`1.137` / `106`/`105` | **`753`/`734`** / `97` | — | **−38 % prefill 32K** en `sm_86` vs `q4`/`q8` |
| `UD-IQ4_XS` · `128K q8` | `1.361 MB` | `3.608` (`95,6 %`) | `1.349` / `111,1` | `1.185` / `101,5` | — | `-430` expertos vs `q4` |
| `UD-IQ4_XS` · `128K k=q8/v=q4` | `1.041 MB` | `3.823` (`96,3 %`) | `1.306` / `110,9` | `1.217` / `106,0` | — | `-215` expertos vs `q4` |
| **`UD-IQ4_XS` · `128K q4`** | **`721 MB`** | **`4.038` (`96,5 %`)** | **`1.377` / `113,9`** | **`1.202` / `109,1`** | **`980` / `100,6`** | **100 % recuerdo exacto hasta `103K` tok** (`4,6 s` en caché `99,2 %`) |
| `UD-Q4_K_XL` · `128K q4` | `721 MB` | `3.092` (`92,6 %`) | `967` / `86,0` | `951` / `76,2` | `790` / `75,1` | `-946` expertos, `0,48 GiB` RAM libre mín. (98 % RAM) |

**Hallazgos técnicos sobre KV y servidor (`v1.9.1`, `sm_86`):**
- **`--kv turbo4` en CUDA `sm_86`:** a `32K` tokens su prefill cayó **`−38 %`** (`734–753 tok/s`) frente a `--kv q4` (`1.179–1.202 tok/s`) ocupando exactamente la misma VRAM (`721 MB` a `128K`).
- **`--prompt-cache` entre reinicios:** creó un archivo `.stratapc` de `373 MB`, pero al reiniciar `serve` con un prompt distinto (compartiendo el mismo *system prompt*) devolvió `cached_tokens = 0`.
- **`--auto-unload 1800`:** libera VRAM y RAM tras 30 min sin solicitudes de chat (sin interferir con `GET /v1/models`) y recarga automáticamente en el siguiente turno.

### 4.2. Optimización de recursos en Windows 11 (`ctx=131072`, `--kv q4`, `32 GB` RAM single-channel)

Mediciones controladas sobre `serve` HTTP real (`UD-IQ4_XS`, `ctx=131072`, `--kv q4`, `--mtp 2`, `STRATA_PRELOAD_PLE=0`) buscando minimizar simultáneamente **RAM activa**, **Windows Commit Charge** y **VRAM** sin perder velocidad ni exactitud:

| Variable probada | Config ganadora | Efecto medido en `serve` real (Windows 11, `sm_86`) | Alternativa descartada y motivo |
|---|---|---|---|
| **Prefill chunk (`--chunk`)** | **`--chunk 1024`** | Reduce *prefill scratch* `629 → 364 MB` (`+174` expertos en GPU: `3.720 → 3.905` con margen `1024`), baja pico RAM `84,0 % → 81,4 %` y acelera **2,2–2,5× los turnos de seguimiento** (`2,16–3,10 s` vs `6,52–7,15 s`). | **`--chunk dynamic`**: asignó `9.499 MB` de estado (`3.556` exp.), llevó el sistema a **`98,0 %` RAM** (`0,65 GB` libre) y **`0,36 GB` Commit libre** (`14,65 GB` privados). |
| **Margen VRAM (`--vram-margin`)** | **`--vram-margin 1024`** | En Windows WDDM el *Commit privado* baja **1:1 con la VRAM reservada** (`11,42 → 10,78 → 10,27 → 9,42 GB` al subir `512 → 1024 → 1536 → 2560`). Con `1024` quedan **`3.905` expertos**, `1,78 GB` VRAM libre permanente y `2,6–3,5 GB` Commit libre. | `512`: `1,15 GB` VRAM libre y `< 1,8 GB` Commit libre en picos. `2560`: cae a `2.788` expertos y `56–59 tok/s`. |
| **Caché de prefijos RAM (`--cache-ram`)** | **`--cache-ram 128`** | Mantiene **`97,6 %` de reuso de caché KV** tras compactar el historial (`3.092 / 3.169` tok) ahorrando `896 MB` frente a `1024`. | **`--cache-ram 0`**: rompió el reuso de prefijo tras compactación (**`97,6 % → 0,0 %`** cache hit, `7,22 s` vs `2,74 s`). |
| **Prefill híbrido (`--prefill-cpu`)** | **`--prefill-cpu` (adaptativo)** | En prompt de `16,5K` tokens: **`+13,3 %` prefill** (`577,4 → 654,0 tok/s`), **`+3,0 %` decode** (`70,3 → 72,4 tok/s`), **`−3,3 pp` pico RAM** (`89,6 % → 86,3 %`), `12/12` en `suite_es`. | **`--prefill-cpu --cpu-frac 0.3 / 0.5`**: bajó el prefill (`504,7 / 410,9 tok/s`) y con `0.5` falló la extracción exacta de una coordenada del contexto largo. |
| **Especulación híbrida (`--spec-type`)** | **`suffix,ngram-cache` (`--spec-draft-n-max 8`)** | Mejor media combinada (`70,2 tok/s`): **`79,1 tok/s`** en extracción literal (`+15 %` vs `68,8` solo MTP) y **`61,4 tok/s`** en prosa libre (vs `58,9` `ngram-cache` default). | Solo MTP (`68,8 tok/s`) o `ngram-cache` sin `suffix` (`58,9 tok/s` en prosa libre). |
| **Auto-reposo VRAM (`POST /v1/vram`)** | **`{"reserve_mib": 4096}` tras 5 min inactivo** | Libera `~3,1 GB` VRAM (`4.818–4.847 MiB` libres) y **`+3,15 GB` Commit libre** (`2,59 → 5,74–6,0 GB`). Al despertar (`{}`): tarda **`2,84 s`** y **preserva `98,0 %` de la caché KV** (`4.638 / 4.735` tok; respuesta exacta en `3,05 s` a `69,5 tok/s`). | Apagar el servidor por completo cada 5 min (destruye la caché KV y obliga a recargar y reprocesar el prefijo completo). |
| **RAM `mmap` en Windows (`EmptyWorkingSet`)** | **Trim post-arranque + post-turno + watchdog `84 %`** | Baja el *Working Set* de `rustingstrata` de `8,5–14,1 GB` a **`0,00–0,11 GB`** en reposo/entre turnos, moviendo páginas frías a *Standby Cache*: RAM del sistema **`97,3 % → 43,1–49,9 %` (`15,9–18,0 GB` libres)** sin permisos de administrador. | `SetProcessWorkingSetSizeEx` (sin elevación no contiene `mmap` read-only: creció igual a `14,3 GB`). Watchdog agresivo cada `3–6 s` en `74 %` (disparó `12–25` trims en medio del prefill y costó `-11–18 %` de velocidad). |

---

## 5. Qué NO incluir si abres un *issue* en `RustingStrata`

- No incluir puntajes de benchmarks de inteligencia (`SmallMath`, `suite_es`, `PopQA`) ni flujos de trabajo propios: eso evalúa los pesos de `Qwen4`/Unsloth y prompts de usuario, no el motor de inferencia (salvo que además midas `rustingstrata perplexity --kld-base` contra `llama.cpp`).
- Los JSON crudos `strata.bench.v1` pueden regenerarse directamente con los comandos `rustingstrata bench --json-out ...` de la sección 4.
