# Notas de revisión para el PC con la RTX 3060 (30-12-2026)

Revisión del commit `7daf1ee`: [`README.md`](README.md), [`BORRADOR_REPORTE_RUSTINGSTRATA.md`](BORRADOR_REPORTE_RUSTINGSTRATA.md) y
[`scripts/arrancar_strata.ps1`](scripts/arrancar_strata.ps1). Se hizo desde el otro PC, leyendo el repositorio y el código de
RustingStrata (`v1.9.1` y `f0ac0b1`, del 29-12-2026). **No se ejecutó nada en la RTX 3060.** El README y el borrador siguen sin cambios.

**Cómo usarlo:** baja los cambios con `git pull` y corre los comandos desde la carpeta principal del repositorio. Marca cada casilla, escribe en «Respuesta» y sube este mismo archivo con los datos que encuentres (pasos al final).

**Conclusión:** elegir `UD-IQ4_XS` está bien respaldado por velocidad y memoria. En calidad es un empate (114 contra 110 de 190,
p = 0,424). Antes de enviar el borrador a RustingStrata hay que resolver los puntos 1 y 2.

---

## A. Hay que hacerlo en ese PC

### 1. Repetir la consulta de `reasoning_efforts` (borrador A)

- [x] Hecho

Lo más probable es que **no sea el fallo que describe el borrador**. En la `v1.9.1` el motor entrega `off, low, high, xhigh` para Qwen4
(`src/main.rs:6097`), pero los anota al final de la carga, justo antes de escribir `loaded …` (`src/main.rs:7014`). El tamaño
`n_ctx_train` se anota antes (`src/main.rs:6911`). La respuesta copiada en el borrador trae `n_ctx_train` y la lista vacía, que es lo
que se ve **mientras el modelo todavía carga**.

La lista también se vacía cuando `--auto-unload` descarga el modelo (`src/serve.rs:1514`).

Con el servidor abierto, espera a que la ventana diga `loaded` y corre:

```powershell
(Invoke-RestMethod http://127.0.0.1:8090/v1/models).data | Select-Object id, reasoning_efforts
```

- Si aparecen los cuatro niveles: no enviar el borrador A.
- Si sigue vacía después de `loaded`: el fallo es real; anotar aquí la salida completa.

**Respuesta:** Confirmado — **era falsa alarma (la revisión tenía razón)**. Sondeando `/v1/models` durante el arranque (`datos/2026-12-30/revision_2026_12_31_results.json`), en `t = 1,25 s` (`log_has_loaded = false`) efectivamente respondió `n_ctx_train: 1048576` con `reasoning_efforts: []`, pero apenas apareció `loaded` en el log (`t = 25,98 s` y repetido en segundo arranque a `t = 15,84 s`), devolvió los cuatro niveles:

```json
{"data": [{"id": "Qwen4-35B-A3B-UD-IQ4_XS", "meta": {"n_ctx": 131072, "n_ctx_train": 1048576, "reasoning_effort": ["off", "low", "high", "xhigh"]}, "reasoning_efforts": ["off", "low", "high", "xhigh"]}]}
```

Se marcó el Borrador A como **no enviar / falsa alarma** en `BORRADOR_REPORTE_RUSTINGSTRATA.md`.

### 2. Medir si `EmptyWorkingSet` escribe en el SSD (borrador B)

- [x] Hecho

El código nuevo del motor evita esa función a propósito: dice que manda memoria modificada al archivo de paginación y desgasta el SSD
(`src/memory.rs` en `f0ac0b1`). Pedirles `--win-trim-idle` tal como está choca con esa decisión. Además, buena parte de la RAM
«liberada» son páginas del archivo del modelo, que Windows ya podía recuperar por su cuenta.

La versión en desarrollo trae `--watchdog`, que en Windows recorta la memoria de otra forma. La `v1.9.1` no lo tiene.

Corre esto justo **antes** y justo **después** de unos 10 turnos normales, y resta `PagesOutputPersec`. Pese al nombre, en esta clase
es un contador acumulado; cada página son 4 KB. Los comandos no se han probado en ese PC.

```powershell
Get-CimInstance Win32_PerfRawData_PerfOS_Memory | Select-Object PagesOutputPersec
Get-CimInstance Win32_PageFileUsage | Select-Object Name, CurrentUsage, PeakUsage
```

Repítelo sin el recorte de memoria. Si con el recorte se escribe mucho más, conviene quitarlo.

| | Páginas antes | Páginas después | Escrito a pagefile | Uso del archivo de paginación (MB) |
|---|---:|---:|---:|---:|
| Con `EmptyWorkingSet` | `614.201` | `623.351` | **`+9.150` pág. (`35,74 MB`)** | `2.043 → 1.855 MB` (`−188 MB`) |
| Sin `EmptyWorkingSet` | `312.305` | `605.077` | **`+292.772` pág. (`1.143,64 MB`)** | `1.084 → 2.093 MB` (`+1.009 MB`, pico `2.121`) |

**Respuesta:** Ocurrió **exactamente lo contrario al temor teórico** (`datos/2026-12-30/revision_2026_12_31_results.json`, 10 turnos idénticos en arranques limpios, con carga real de escritorio):
- **Sin `EmptyWorkingSet`:** la vista `mmap` de `rustingstrata` subió de `6,25 → 15,33 GiB` de *Working Set*, empujó la RAM física de `83,0 % → 96,5 %` (`98,2 %` pico en turno 3) y obligó a Windows a paginar **`1.143,64 MB`** (`292.772` páginas; `+878` `PageWritesPersec`) de memoria privada modificada al `C:\pagefile.sys` (`1.084 → 2.093 MB`).
- **Con `EmptyWorkingSet` post-arranque + post-turno:** mantuvo la RAM en **`46,7 % → 47,0 %`** (`16,81 GB` libres; `WS = 0,01 GB`) con velocidad prácticamente idéntica (`39,1` vs `39,6 tok/s`) y escribió **`35,74 MB`** (`9.150` páginas; **`32×` menos** que sin recorte), porque casi todo el *Working Set* recortado son páginas limpias de solo lectura (`mmap` del GGUF) que pasan a *Standby Cache* sin escribir en el SSD y evitan el pánico de paginación global.
- De todos modos, dado que `RustingStrata` ya sigue su propio diseño en `src/memory.rs` (`--watchdog` en desarrollo), **retiramos la petición de `--win-trim-idle` del Borrador B** y dejamos el feedback enfocado únicamente en `--ple-rows disk` (`FILE_FLAG_NO_BUFFERING` en Windows, PR `#682`).

### 3. Subir los datos y scripts del 30-12

- [x] Hecho

`datos/` solo tiene mediciones hasta el 29-12. Sin estos archivos no se pueden comprobar las cifras del 30-12:

- [x] Las 380 respuestas del duelo `UD-IQ4_XS` contra `UD-Q4_K_XL` (`duelo_2h_results_public.jsonl` + `duelo_2h_summary_public.json`, saneado).
- [x] Los scripts de `SmallMath-40`, `PopQA-120`, `Code-12`, `Agent-12` y `Long-128K` *(ver nota de privacidad abajo)*.
- [x] Los `bench` a 64K y 128K (`--json-out`, 15 archivos `strata.bench.v1`).
- [x] Las mediciones de RAM, *Commit* y VRAM, incluidos los turnos de seguimiento (`ram_opt_bench.json`, `bat_resource_opt_matrix.json`, `bat_ablation_32k.json`, `micro_opt_lab_public.json`, `verify_micro_opt_final_public.json`, `revision_2026_12_31_results.json`).
- [x] El programa en Python que llama a `EmptyWorkingSet` y a `POST /v1/vram`: [`scripts/vram_idle_y_memoria.py`](scripts/vram_idle_y_memoria.py).

**Respuesta (qué se encontró y qué se saneó):** Todo quedó subido en [`datos/2026-12-30/`](datos/2026-12-30/) tras auditoría automática de privacidad (`0` hits). Sobre los scripts del duelo: `SmallMath-40` y `PopQA-120` ya estaban completos en las métricas por ID (`muestra` / `hechos` de `../prueba-pensar/`); en cambio, los enunciados completos de `Code-12`, `Agent-12` y `Long-128K` contienen términos y esquemas de herramientas de trabajo interno, por lo que no se sube el archivo monolítico del duelo ni las vistas previas de texto (`snippet`/`content`), y en `duelo_2h_results_public.jsonl` se renombraron `code12` (`C01`–`C12`) y `agent12` (`A01`–`A12`) manteniendo intactas las `380` filas con sus aciertos, tokens y tiempos.

### 4. Buscar los tiempos de los turnos de seguimiento

- [x] Hecho

El README y el borrador dicen «2,2–2,5× más rápidos (`2,16–3,10 s` contra `6,52–7,15 s`)». No calza: el turno de 2,16 s sería al menos
3,0 veces más rápido que cualquiera de los otros. Falta saber qué tiempo se comparó con cuál.

**Respuesta:** La observación es correcta y fue un error nuestro al comparar tiempos absolutos de respuestas con distinto largo de salida: en `bat_ablation_32k.json`, `A1` (`--chunk 1024`, `3,10 s`) generó **`115` tokens** (`58,2 tok/s`) frente a `A2` (`--chunk 2048`, `7,15 s`) que generó **`353` tokens** (`59,0 tok/s`), y `A3` (`3,13 s`, `102` tok) vs `A4` (`6,52 s`, `267` tok); además, `2,16 s` pertenecía a otro chequeo distinto (`verify_micro_opt_final`, 22K). **No hubo aceleración de `2,2–2,5×` en decode**; la ganancia real verificada de `--chunk 1024` es bajar el *prefill scratch* de `629 → 364 MB`, alojar `+185` expertos en VRAM (con `--vram-margin 1024`) y evitar el disparo del *watchdog* de RAM en `84,0 %`. Corregido en el README y el borrador.

### 5. Repetir la prueba larga con el ajuste final

- [x] Hecho (completado con documento sintético público a `~104K` tokens)

**Respuesta:** Ejecutado hoy (`datos/2026-12-30/revision_2026_12_31_results.json` → `a5_real_103k`) con `--ctx 131072 --kv q4 --chunk 1024 --vram-margin 1024 --mtp 2 --spec-type suffix,ngram-cache --spec-draft-n-max 8 --prefill-cpu --cache-ram 128 --ram-margin 8192 --thinking-budget 1024 --presence-penalty 1.5`:
- **Turno 1 (frío, `104.498` tokens):** JSON estricto con 5 agujas dispersas + suma = **`100 %` exacto (`5/5`)**, `pp = 448,0 tok/s`, `tg = 40,2 tok/s`, `239,15 s` (bajo carga real de escritorio con `52 %` CPU y `0,88 GB` de Commit libre); tras trim post-turno la RAM volvió a `51,7 %` (`15,31 GB` libres, `WS = 0,0 GB`).
- **Turno 2 (seguimiento, `104.625` tokens):** **`104.494` tokens cacheados (`99,9 %` hit)**, respuesta exacta en **`4,30 s`** (`40,9 tok/s`).

---

## B. Correcciones de texto (se pueden hacer desde cualquier PC)

*(Aplicadas en el commit actual sobre `README.md`, `rtx3060-12gb/README.md` y `rtx3060-12gb/BORRADOR_REPORTE_RUSTINGSTRATA.md`: `19 a 30 %` más lento para `UD-Q4_K_XL`, `+185` expertos `3.720 → 3.905`, empate en calidad con ventaja de velocidad/memoria, velocidades reales de `serve` al principio, aclaración de `STRATA_PRELOAD_PLE=0` / `--ram-margin 8192` / `arrancar_strata.ps1` + `-PresencePenalty 0`, índice `datos/2026-12-30/` y nota de calibración en sección 4 del borrador.)*

| Dónde | Dice | Debería decir |
|---|---|---|
| README, tabla de KV | `UD-Q4_K_XL` es «−24 % a −43 % más lento» | 19 a 30 % más lento. El 24–43 % es lo que gana `UD-IQ4_XS` |
| README y borrador 4.2, `--chunk 1024` | «+174 expertos (3.720 → 3.905)» | La resta da **185**. Confirmar cuál de los tres números está mal |
| README, conclusión del duelo | «estrictamente dominante» | Empate en calidad, ventaja clara en velocidad y memoria. En PopQA ganó `UD-Q4_K_XL` (66 contra 64) |
| README, `STRATA_PRELOAD_PLE=0` | Evita precargar el PLE | En la `v1.9.1` ya viene apagado; la línea no cambia nada |
| README, `--ram-margin 8192` | Protege el margen de RAM | Limita la memoria propia del motor; no cuenta el archivo del modelo |
| README, lanzador | Optimización completa | `arrancar_strata.ps1` no incluye `EmptyWorkingSet` ni el reposo de VRAM a los 5 min |
| README, «`datos/`: JSON crudos» | Parece incluir todo | Aclarar que faltan los del 30-12, hasta subirlos |
| Borrador, sección 4 | `UD-IQ4_XS` «sin calibrar» | Más abajo sí aparece calibrado; aclarar que el `bench` se corrió antes o sin usarla |

**Velocidad:** los 1.377 y 113,9 tok/s son de `bench`, con texto repetitivo y `--chunk 2048`. En el servidor, con el ajuste final, se
midieron 654 tok/s leyendo (texto de 16,5K) y unos 70 tok/s escribiendo. Conviene poner estas últimas primero.

**Lanzador:** `--presence-penalty 1.5` queda puesto para todo, pero el propio README recomienda `0.0` para código. Para programar:

```powershell
.\rtx3060-12gb\scripts\arrancar_strata.ps1 -PresencePenalty 0
```

---

## C. Lo que cuadra

- Las sumas del duelo (114, 110 y 190) y los valores p de McNemar.
- La ventaja de velocidad de 24 a 43 % de `UD-IQ4_XS`, según la tabla de `bench`.
- Los porcentajes de reutilización de caché.
- El duelo anterior, Qwen3.6 contra Inkling, contra `datos/duelo_resultados.jsonl`.
- La lista de pruebas que no sirvieron: vale la pena conservarla.

---

## D. Cómo devolverlo

Este repositorio es **público**. Antes de subir datos, busca el nombre de usuario y el del equipo:

```powershell
Get-ChildItem .\rtx3060-12gb -Recurse -File | Select-String -SimpleMatch -List -Pattern $env:USERNAME, $env:COMPUTERNAME
```

Si no sale nada, revisa también que las respuestas guardadas no traigan textos del trabajo, y sube:

```powershell
git add rtx3060-12gb
git status
git commit -m "Responder notas de revision y agregar datos del 30-12"
git push
```

Después, en el otro PC, basta con avisar que ya está arriba.
