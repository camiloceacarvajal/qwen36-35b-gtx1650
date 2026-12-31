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

- [ ] Hecho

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

**Respuesta:**

### 2. Medir si `EmptyWorkingSet` escribe en el SSD (borrador B)

- [ ] Hecho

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

| | Páginas antes | Páginas después | Uso del archivo de paginación (MB) |
|---|---:|---:|---:|
| Con `EmptyWorkingSet` | | | |
| Sin `EmptyWorkingSet` | | | |

**Respuesta:**

### 3. Subir los datos y scripts del 30-12

- [ ] Hecho

`datos/` solo tiene mediciones hasta el 29-12. Sin estos archivos no se pueden comprobar las cifras del 30-12:

- [ ] Las 380 respuestas del duelo `UD-IQ4_XS` contra `UD-Q4_K_XL`.
- [ ] Los scripts de `SmallMath-40`, `PopQA-120`, `Code-12`, `Agent-12` y `Long-128K`. `eval_duelo.py` es el del duelo anterior.
- [ ] Los `bench` a 64K y 128K (`--json-out`).
- [ ] Las mediciones de RAM, *Commit* y VRAM, incluidos los turnos de seguimiento.
- [ ] El programa en Python que llama a `EmptyWorkingSet` y a `POST /v1/vram`, si se puede publicar.

**Respuesta (qué se encontró y qué ya no existe):**

### 4. Buscar los tiempos de los turnos de seguimiento

- [ ] Hecho

El README y el borrador dicen «2,2–2,5× más rápidos (`2,16–3,10 s` contra `6,52–7,15 s`)». No calza: el turno de 2,16 s sería al menos
3,0 veces más rápido que cualquiera de los otros. Falta saber qué tiempo se comparó con cuál.

**Respuesta:**

### 5. Repetir la prueba larga con el ajuste final

- [ ] Hecho (opcional)

El 100 % de recuerdo hasta 103K se midió con `--chunk 2048 --cache-ram 512`. El lanzador recomendado usa `--chunk 1024 --cache-ram 128`,
`--prefill-cpu` y `suffix,ngram-cache`; con ese ajuste solo hay `suite_es` (12/12), un texto de 16,5K y turnos de seguimiento.

**Respuesta:**

---

## B. Correcciones de texto (se pueden hacer desde cualquier PC)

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
