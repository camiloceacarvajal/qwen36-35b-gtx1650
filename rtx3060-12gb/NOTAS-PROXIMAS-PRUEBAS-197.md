# Próximas pruebas sugeridas en el PC con la RTX 3060 12 GB (`RustingStrata v1.9.7`, 02-01-2027)

Desde la `v1.9.1` probada el 30–31-12 salieron seis versiones hasta **`v1.9.7`** (binario Windows `rustingstrata-windows-x86_64.exe` ya publicado). En la GTX 1650 de 4 GB dio una mejora clara en Qwen4 (`−97 MB` en prefill, `+110` expertos en VRAM y `+33 %` en herramientas al mantener `--kv q4` en VRAM + `--prefill-cpu`). Al volver al escritorio con RTX 3060 12 GB (Ampere `sm_86`, Windows 11), conviene verificar estos 5 puntos:

1. **Actualizar a `v1.9.7` y medir expertos residentes en VRAM (`UD-IQ4_XS` a `128K --kv q4`):**
   - El commit `c9ff53b4` (v1.9.2) reutiliza buffers de prefill de Qwen4 y entradas CUDA empaquetadas; en 4 GB ahorró `97 MB`, así que en 12 GB debería alojar todavía más expertos residentes sobre los `3.905–4.038` medidos en `v1.9.1`.
2. **Probar `STRATA_CUDA_BLAS=1` (solo Ampere+):**
   - Commit `bae87ec8` (v1.9.2) activa cuBLAS para prefill denso en chunks `>= 2048` (`Q4_0`, `Q4_K`, `Q5_K`, `Q6_K`, `Q8_0`; reserva `128 MiB` de scratch y puede cambiar tokens en greedy). Comparar `--chunk 2048` con `STRATA_CUDA_BLAS=1` frente al `--chunk 1024` actual en prefill real (`16,5K` y `104K`).
3. **Probar `STRATA_CUDA_QSA_GATHER=65536` (o `auto`):**
   - Kernel *gather* CUDA para contexto muy largo en Ampere (documentado en `docs/dev/ENV-VARS.md` con `65536` como umbral inicial para Qwen4 GSQ). Medir impacto en `64K` y `104K`.
4. **Revisar el Borrador B antes de publicarlo en `RustingStudio/RustingStrata` (`#682`):**
   - El commit `3d943929` (v1.9.4) cambió el comportamiento en Windows: ahora `serve` frena el precargado de la tabla PLE si quedan `< 4 GiB` de RAM disponible (revisando cada `16 MiB`) y mantiene el `--arena` residente durante el setup GPU.
   - Antes de comentar en `#682`, medir en `v1.9.7` cómo queda la RAM libre sin `EmptyWorkingSet` para actualizar las cifras del Borrador B con la versión actual.
5. **No activar `--kv-stream` para chat/herramientas de `128K`:**
   - En la GTX 1650 comprobamos que `--kv-stream` desactiva el caché de prefijos entre conversaciones distintas (`park()` devuelve `Ok(None)` en `src/gpu_model.rs:4852`) y cae fuerte al desbordar el pool residente (`−19 %` a `−32 %` a `12K` con pool de `102 MiB`). En la RTX 3060 `128K --kv q4` ya cabe entero en VRAM con `99,9 %` de hit de caché; reservar `--kv-stream` solo si se quisiera experimentar a `256K–512K`.
   - Tampoco aplica todavía `--kv-codec` (KVBits de `v1.9.6`/`v1.9.7`): hoy solo existen codecs para `UD-Q4_K_M`, `UD-Q5_K_M` y `UD-Q6_K` (no para `UD-IQ4_XS`) y desactiva la reutilización de prefijos entre turnos.
6. **Aviso crítico para `scripts/vram_idle_y_memoria.py` (`POST /v1/vram` en `v1.9.4+`):**
   - El commit `68dd51a5` (`v1.9.4`, fixes `#720`) borra todos los prefijos reusables y checkpoints cuando la caché de expertos vuelve a crecer tras `POST /v1/vram {}` (verificado en `v1.9.7`: `cached_tokens: 0` incluso si no se ejecutó ningún pedido mientras estuvo en reposo).
   - En `v1.9.1` el auto-reposo de 5 min preservaba el `98 %` de la caché KV; al subir a `v1.9.7`, conviene considerar que despertar de `POST /v1/vram` obligará a reprocesar el prefijo (y probar si `--auto-unload`, que en Linux `v1.9.7` ya libera la VRAM completa a `4 MiB`, resulta más limpio para reposos largos).
