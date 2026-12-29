# Borrador de reporte técnico para `RustingStudio/RustingStrata`

> **Borrador técnico pendiente de revisión** antes de abrir *issue* o comentario en `RustingStudio/RustingStrata`.
> Todo el contenido siguiente es estrictamente técnico (hardware, motor, cuantizaciones públicas de Unsloth y salidas reproducibles de `rustingstrata`); no incluye datos institucionales ni rutas privadas.

---

## 1. Entorno y modelos probados (100 % reproducible)

- **Motor:** `RustingStrata v1.9.1` (`rustingstrata-windows-x86_64.exe`, backend `cuda` + NVRTC `12.9`)
- **Equipo:** Windows 11 x64 · HP Z2 SFF G9 · Intel Core i7-13700 (16 hilos) · **NVIDIA GeForce RTX 3060 12 GB (`sm_86`)** · **31,71 GiB RAM** · NVMe Samsung `MZVL81T0HELB-00BH1`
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

## 3. Borrador B — Feedback de Windows (32 GB RAM) sobre `--ple-rows disk` (PR `#682` / `#671` / `2c55eef`)

**Contexto:** Actualmente `--ple-rows disk` usa `O_DIRECT` (solo Linux). En Windows 11 con 32 GB de RAM + RTX 3060 12 GB, el Shard 2 de `10,73 GiB` entra al *page cache* y presiona la RAM libre cuando hay otras aplicaciones de escritorio abiertas en paralelo.

**Comentario en inglés listo para copiar (p. ej. en `#682` o en un *Feature Request* aparte):**

```markdown
### Windows 11 (32 GB RAM + RTX 3060 12 GB) field note for `--ple-rows disk`

Running `Qwen4-35B-A3B` (2-shard Unsloth Dynamic v3.5 GGUFs, `10.73 GiB` PLE/engram shard 2) on Windows 11 x64 (`i7-13700`, `31.7 GiB` RAM, `RTX 3060 12 GB`, Samsung PCIe 4.0 NVMe) with `RustingStrata v1.9.1`:

- `serve` flags: `--gpu --backend cuda --ctx 24576 --kv q8 --chunk 2048 --mtp 2 --cache-ram 1024 --jinja`
- Starting from ~`15.6–16.3 GiB` free physical RAM (typical desktop session):
  - **`UD-Q4_K_XL` (`23.37 + 10.73 GiB`):** free physical RAM dropped to **`0.29–0.89 GiB`** (`0.74–3.62 GiB` free commit) during sustained multi-turn agentic workloads (112 consecutive requests, 0 crashes).
  - **`UD-IQ4_XS` (`19.11 + 10.73 GiB`):** free physical RAM stayed at **`1.05–1.66 GiB`** (`3.56–4.59 GiB` free commit) across the same 112 requests (0 crashes).

Because `--ple-rows disk` (`O_DIRECT`) is currently Linux-only, Windows pulls the `10.73 GiB` PLE shard through the OS page cache, leaving very little headroom on 32 GB desktop machines running concurrent tools (e.g. GIS/browser).

Supporting Windows unbuffered I/O (`FILE_FLAG_NO_BUFFERING` / aligned reads) for `--ple-rows disk` — combined with the bounded row cache in #682 and the Windows RAM governor (`2c55eef`) — would make `UD-Q4_K_XL` and `UD-Q5_K_M` much safer on 32 GB Windows workstations. Happy to test a Windows build on this RTX 3060 12 GB + NVMe machine.
```

---

## 4. Borrador C — Reporte reproducible de rendimiento `v1.9.1` en Windows CUDA `sm_86` (`RTX 3060 12 GB`)

### Comandos oficiales ejecutados
```powershell
# UD-Q4_K_XL (con calibración previa: strata calibrate --ctx 24576 --kv q8 --cache-ram 1024 --samples 6 --reps 1 -> best mtp=1, short=32, avx_vnni=1)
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

---

## 5. Qué NO incluir si abres un *issue* en `RustingStrata`

- No incluir puntajes de benchmarks de inteligencia (`SmallMath`, `suite_es`, `PopQA`) ni flujos de trabajo internos: eso evalúa los pesos de `Qwen4`/Unsloth y prompts de usuario, no el motor de inferencia (salvo que además midas `rustingstrata perplexity --kld-base` contra `llama.cpp`).
- Los JSON crudos `strata.bench.v1` pueden regenerarse directamente con los comandos `rustingstrata bench --json-out` de la sección 4.
