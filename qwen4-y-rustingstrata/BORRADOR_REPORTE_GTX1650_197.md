# Technical Field Report & Optimization Feedback for `RustingStudio/RustingStrata` (4 GB GTX 1650 · Linux · `v1.9.7`)

> **Ready-to-post draft (2027-01-02).** All measurements were run on `RustingStrata v1.9.7` vs `v1.9.1` on Pop!_OS 24.04 Linux with a 4 GB Turing GPU (`GTX 1650 Mobile`, `sm_75`), Ryzen 5 4600H (6C/12T), and 32 GB DDR4-3200. Every claim about engine internals (`#720` / `68dd51a5`, `src/gpu_model.rs:4852`, `--auto-unload`) was verified both in source code and live against the official release binary. Raw sanitized `strata.bench.v1` JSONs and `serve` diagnostics live in [`datos-197/`](datos-197/).

---

## 1. Ready-to-copy GitHub Issue / Discussion body (English)

**Suggested title:**
`[Report / Feedback] v1.9.7 on 4 GB GTX 1650 (Linux CUDA): Qwen4 35B-A3B & Qwen3.6 benchmarks, 64K context, POST /v1/vram + #720 idle-wake cache wipe, and --kv-stream notes`

```markdown
### Summary
Field benchmarks and live `serve` diagnostics for **RustingStrata `v1.9.7`** vs **`v1.9.1`** on a **4 GB VRAM** laptop GPU (GTX 1650 Mobile, Turing `sm_75`, Linux CUDA), testing two 35B MoE models including **Qwen4-35B-A3B GSQ-RCO Q3_K (38.4 GB, larger than 32 GB host RAM)**.

Highlights:
1. **`v1.9.7` is a major win on 4 GB GPUs:** `c9ff53b4` cut Qwen4 prefill scratch from `347 → 250 MB` (`−97 MB`), lifting resident GPU experts from **`187 → 297` (+59 %, hit rate `28.6% → 39.5%`)** with identical flags, and letting full **24K `--kv q4`** fit on-GPU (`215` experts, **`41.0 tok/s` at 4K**, **`40.0 tok/s` at 12K**, **`+32.6 %`** decode on tool-calling workloads vs `--kv-host all`).
2. **64K context (`35,451` real tokens) runs cleanly in 4 GB VRAM** (`3/3` needle retrieval, `0.83 s` follow-up with `99.9%` KV cache hit).
3. **`--auto-unload` now cleanly frees VRAM on Linux CUDA** (`3,496 → 4 MiB`, reload in `4.6 s`).
4. **Two concrete optimization/UX items verified in `v1.9.7`:**
   - `POST /v1/vram` wake (`{}`) wipes all cached KV prefixes (`cached_tokens: 0`) via `#720` (`68dd51a5`) **even when zero tokens were generated while shrunk**, and on 4 GB only recovered `171/215` expert slots.
   - `--kv-stream` docs (`docs/KV_STREAM.md`) do not yet note that `park()` returns `Ok(None)` (`src/gpu_model.rs:4852`), and on 4 GB it hits a sharp PCIe thrashing cliff past the `102 MiB` pool (`38.9 → 31.6 tok/s` on Qwen4, `35.2 → 23.9 tok/s` on Qwen3.6 at `12K`).

---

### Environment
- **Engine:** Official `rustingstrata-linux-x86_64` **`v1.9.7`** (SHA-256 `69a2836fc999d0ca5ff5f24c3e9af610427c76f7b5ea0aa2c850918d903bd185`) vs **`v1.9.1`**
- **Hardware:** NVIDIA GeForce GTX 1650 Mobile **4 GB** (`sm_75`, driver `595.104.02`, NVRTC `12.9`), AMD Ryzen 5 4600H (6C/12T), 32 GB DDR4-3200, NVMe SSD
- **OS:** Pop!_OS 24.04 (Linux x86_64)
- **Models:**
  - `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` (`Q3_K`, 2 shards, 38.4 GB total — larger than 32 GB RAM)
  - `unsloth/Qwen3.6-35B-A3B-GGUF` (`UD-Q4_K_M`, 22.1 GB, SHA-256 `ac0e2c1189e055faa36eff361580e79c5bd6f8e76bffb4ce547f167d53e31a61`)

---

### 1. Official `strata.bench.v1` results (`--pp 512,4096,12288 --tg 128 --reps 3`, all `v1.9.7` runs generated `128/128` tokens)

#### Qwen4-35B-A3B GSQ-RCO Q3_K (`--ctx 24576 --chunk 1024 --vram-margin 256 --mtp 1`)
| Config | Resident experts | Hit % | `pp512` (pp / tg) | `pp4096` (pp / tg) | `pp12288` (pp / tg) |
|---|---:|---:|---:|---:|---:|
| `v1.9.1` `--kv q8 --kv-host all` | 187 / 10,496 | 28.6% | 257.3 / 35.5 | 355.0 / 35.6 | 313.3 / 35.7 |
| `v1.9.7` `--kv q8 --kv-host all` | **297** / 10,496 | **39.5%** | 260.0 / 36.2 | 358.3 / 37.9 | 316.7 / 37.1 |
| `v1.9.7` `--kv q8 --kv-host all --prefill-cpu` | 297 / 10,496 | 39.4% | **306.2** / 35.5 | 356.8 / 37.5 | 312.8 / 36.5 |
| **`v1.9.7` `--kv q4` on GPU + `--prefill-cpu`** | **215** / 10,496 | 32.2% | **310.2 / 39.7** | **357.7 / 41.0** | **308.9 / 40.0** |
| `v1.9.7` `--kv q4 --prefill-cpu --ple-rows disk` (`STRATA_PLE_CACHE_MB=32`) | 215 / 10,496 | 32.5% | 307.6 / 39.6 | 356.3 / 40.8 | 309.0 / 39.8 |
| `v1.9.7` `--kv q8 --kv-stream --kv-resident-mib 64` | 230 / 10,496 | 33.8% | 263.1 / 39.0 | 343.6 / 38.9 | 298.4 / **31.6** |

#### Qwen3.6-35B-A3B UD-Q4_K_M (`--ctx 24576 --chunk 2048 --vram-margin 256 --mtp 0`)
| Config | Resident experts | Hit % | `pp512` (pp / tg) | `pp4096` (pp / tg) | `pp12288` (pp / tg) |
|---|---:|---:|---:|---:|---:|
| `v1.9.1` `--kv q8` | 369 / 10,240 | 29.0% | 145.6 / 33.2 | 426.0 / 33.8 | 382.0 / 32.4 |
| `v1.9.7` `--kv q8` | 360 / 10,240 | 29.3% | 196.4 / 34.1 | 430.5 / 34.0 | 382.8 / 32.3 |
| **`v1.9.7` `--kv q4 --prefill-cpu`** | **429** / 10,240 | 31.5% | **286.3 / 35.1** | **471.8 / 33.9** | **400.0 / 32.2** |
| `v1.9.7` `--kv q8 --kv-stream --kv-resident-mib 64` | **449** / 10,240 | **33.4%** | 198.3 / **37.0** | 437.0 / **35.2** | 379.9 / **23.9** |

- **Quality check on `--kv q4` vs `--kv q8` for Qwen4 `Q3_K`:** across 44 paired Python coding runs (22 hidden-test tasks × 2 seeds, `--think false`), `v1.9.7 --kv q4 --prefill-cpu` matched `1.8.8 --kv q8` statistically (`28/44` vs `26/44` first try, `p = 0.754`; `31/44` vs `33/44` with 1 retry, McNemar `p = 1.000` per task) in **22.2 min vs 27.2 min (−18%, median `36.8 tok/s`)**.
- **Paired warm `serve` check (3 alternating rounds, Qwen4 `v1.9.7`):** `--kv q4` on GPU beat `--kv q8 --kv-host all` in 3/3 rounds — tool-calling decode **`34.2` vs `25.8 tok/s` (+32.6%)**, long-prompt decode **`31.8` vs `29.0 tok/s` (+9.7%)**, plus `+352 MiB` extra free host RAM.
- **`--ple-rows disk` + `STRATA_PLE_CACHE_MB=32` (`#682`) validation:** `< 0.5%` overhead in `bench` (`40.8` vs `41.0 tok/s`, `309.0` vs `308.9 pp/s`), and `−6.7%` prefill (`255.3` vs `273.7 tok/s`) on diverse Python code prompts while keeping Linux page cache clean with a 38.4 GB model in 32 GB RAM.

---

### 2. Live `serve` diagnostics on `v1.9.7` (4 GB GTX 1650)

#### A. `--auto-unload` VRAM release (Confirmed working cleanly in `v1.9.7`)
With `--auto-unload 15`:
- Active VRAM: `3,496 MiB` (`220 MiB` free) → `16 s` after request, server logged `unloaded` → **`nvidia-smi` dropped to `4 MiB` (`3,712 MiB` free)**.
- Next chat request reloaded cleanly in **`4.6 s`** (`HTTP 200`, `3,498 MiB`).

#### B. 64K context on 4 GB VRAM (`35,451` real tokens, 3 needles at 10% / 50% / 90%)
Both configs loaded cleanly in `4.0 s` and scored **`3/3` needles exact** plus `99.9%` cached follow-up (`35,488 / 35,510` tok):

| Config (`--ctx 65536 --kv q4 --chunk 1024 --mtp 1 --prefill-cpu`) | Resident experts | Peak VRAM | Turn 1 (`35,451` tok) pp / tg | Turn 2 follow-up |
|---|---:|---:|---:|---:|
| **Contiguous `--kv q4`** (`device KV 396 MiB`) | `0 / 10,496` | `3,544 MiB` | **`231.7 pp/s · 28.4 tg/s`** (`154.4 s`) | **`0.83 s`** (`26.6 tg/s`) |
| `--kv-stream --kv-resident-mib 64` (`123 MiB` pool) | `164 / 10,496` | `3,452 MiB` | `213.6 pp/s · 23.9 tg/s` (`167.5 s`) | `0.89 s` (`19.1 tg/s`) |

Interesting takeaway: on 4 GB, even with **0 GPU experts**, keeping 64K `q4` KV contiguous in VRAM beat paged `--kv-stream` (`164` GPU experts) by **+19% decode** and **+8.5% prefill**, because streaming paged KV across PCIe at 35K depth outweighed the 164 GPU experts.

#### C. `--prefill-cpu` adaptive vs fixed `--cpu-frac` (`bench --pp 4096 --tg 128 --reps 2`, Qwen4 `q4`)
| Flag | `pp4096` (tok/s) | `tg128` (tok/s) | Note |
|---|---:|---:|---|
| Without `--prefill-cpu` | `357.4` | `41.0` | Baseline on built-in prose |
| **`--prefill-cpu` (adaptive)** | **`355.5`** | `39.4` | Correctly backs off on built-in prose; gains **`+8.6%`** on real code prompts and **`+18%` / `+97%`** on `pp512` |
| `--prefill-cpu --cpu-frac 0.25` | `253.3` (−29%) | `39.7` | Fixed share hurts on 6-core Ryzen 5 4600H |
| `--prefill-cpu --cpu-frac 0.50` | `176.5` (−51%) | `39.1` | |
| `--prefill-cpu --cpu-frac 0.75` | `143.7` (−60%) | `38.9` | |

---

### 3. Concrete suggestions for upstream

1. **`POST /v1/vram` wake + `#720` (`68dd51a5`) — preserve prefixes when idle, and investigate incomplete slot recovery on 4 GB:**
   - **Observed (`v1.9.7`):** After a 2,049-token turn, we called `POST /v1/vram {"reserve_mib": 1024}` (experts shrank `215 → 12`, `255 → 14 MiB`) and then woke with `POST /v1/vram {}` **without running any requests while shrunk**.
   - **Finding 1 (prefix wipe):** Turn 2 (`2,088` tok) got **`cached_tokens: 0`** (`6.49 s` full re-prefill) because `68dd51a5` clears all reusable prefixes unconditionally on `if grew`. Since zero tokens were evaluated with CPU fallback experts during idle lend, tracking a small `ran_while_shrunk` flag (only clearing prefixes if a forward pass actually ran while shrunk) would preserve the `#720` safety guarantee while keeping hot-idle `POST /v1/vram` lending zero-cost on wake.
   - **Finding 2 (incomplete recovery):** Waking with `{}` (`reserve_mib: null`) only recovered **`171` of `215` slots (`203 / 255 MiB`, `vram_free_mib: 263` vs `reserve_mib: 256`)**, permanently losing `44` expert slots (−20%) with no other GPU activity.
2. **`--kv-stream` (`docs/KV_STREAM.md`):**
   - Consider documenting that `park()` returns `Ok(None)` (`src/gpu_model.rs:4852`), so multi-conversation workloads with a shared system prompt re-prefill from scratch (`cache=0`) when switching conversations (in our 6-turn tool benchmark, wall time rose from `12.3 s` to `20.9 s` despite faster raw decode).
   - Also worth noting for 4 GB cards: `--kv-stream` excels while active pages fit in the resident pool (`<= 4K` with `--kv-resident-mib 64`), then drops sharply once paging begins (`12K`: `−19%` Qwen4, `−32%` Qwen3.6; `35K`: `23.9` vs `28.4 tg/s` contiguous `q4`).
```

---

## 2. Datos crudos adjuntables

Todos los JSON oficiales `strata.bench.v1` saneados (sin rutas locales) y el log estructurado de diagnósticos están en [`datos-197/`](datos-197/):
- `bench-qwen4-191-q8-host.json`, `bench-qwen4-197-q8-host.json`, `bench-qwen4-197-q8-pcpu.json`, `bench-qwen4-197-q4-vram.json`, `bench-qwen4-197-ple-disk32.json`, `bench-qwen4-197-kvstream64.json`
- `bench-qwen36-191-q8.json`, `bench-qwen36-197-q8.json`, `bench-qwen36-197-q4-pcpu.json`, `bench-qwen36-197-kvstream64.json`
- `bench-q4-no-pcpu.json`, `bench-q4-pcpu-auto.json`, `bench-q4-pcpu-025.json`, `bench-q4-pcpu-050.json`, `bench-q4-pcpu-075.json`
- `diag_serve_197.json` (pruebas A `--auto-unload`, B `POST /v1/vram`, C `64K` en 4 GB y D `--cpu-frac`)
