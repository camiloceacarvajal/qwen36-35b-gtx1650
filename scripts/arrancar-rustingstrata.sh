#!/usr/bin/env bash
# Arranca Qwen3.6-35B-A3B (UD-Q4_K_M) o Qwen4-35B-A3B (GSQ-RCO Q3_K) en una tarjeta de 4 GB con RustingStrata 1.9.7.
# Uso: STRATA=/ruta/rustingstrata MODELO=/ruta/modelo.gguf ./arrancar-rustingstrata.sh qwen36|qwen4 [opciones extra]
# KV=q4 por defecto en 1.9.7 (para KV q8 en Qwen4 usa: KV=q8 ./arrancar-rustingstrata.sh qwen4 --kv-host all).
# NVRTC=/carpeta/con/libnvrtc.so.12 si el del sistema es anterior al 12.9. PUERTO=8110 por defecto.
set -euo pipefail
: "${STRATA:?falta STRATA=/ruta/rustingstrata}"
: "${MODELO:?falta MODELO=/ruta/modelo.gguf}"
case "${1:-}" in
  qwen36) ajuste=(--chunk 2048 --vram-margin 256 --mtp 0 --prefill-cpu) ;;
  qwen4)  ajuste=(--chunk 1024 --vram-margin 256 --mtp 1 --prefill-cpu) ;; # en 1.9.7 con KV=q4 la caché de 24K cabe en VRAM (215 expertos); con 1.9.1/q8 agrega --kv-host all
  *) echo "uso: $0 qwen36|qwen4 [opciones extra]" >&2; exit 2 ;;
esac
nombre=$1; shift
if [ -n "${NVRTC:-}" ]; then
  export STRATA_NVRTC="$NVRTC/libnvrtc.so.12" LD_LIBRARY_PATH="$NVRTC${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
exec "$STRATA" serve --model "$MODELO" --alias "$nombre-35b" --gpu --backend cuda --ctx 24576 --kv "${KV:-q4}" "${ajuste[@]}" \
  --think false --jinja --addr "127.0.0.1:${PUERTO:-8110}" "$@"
