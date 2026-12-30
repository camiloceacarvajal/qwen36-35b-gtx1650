#!/usr/bin/env bash
# Arranca Qwen3.6-35B-A3B (UD-Q4_K_M) o Qwen4-35B-A3B (GSQ-RCO Q3_K) en una tarjeta de 4 GB con RustingStrata 1.9.1.
# Uso: STRATA=/ruta/rustingstrata MODELO=/ruta/modelo.gguf ./arrancar-rustingstrata.sh qwen36|qwen4 [opciones extra]
# NVRTC=/carpeta/con/libnvrtc.so.12 si el del sistema es anterior al 12.9. PUERTO=8110 por defecto.
set -euo pipefail
: "${STRATA:?falta STRATA=/ruta/rustingstrata}"
: "${MODELO:?falta MODELO=/ruta/modelo.gguf}"
case "${1:-}" in
  qwen36) ajuste=(--chunk 2048 --vram-margin 256 --mtp 0) ;;
  qwen4)  ajuste=(--chunk 1024 --vram-margin 256 --kv-host all --mtp 1) ;;  # con la 1.8.8 quita --vram-margin: dio error 500 al usar herramientas
  *) echo "uso: $0 qwen36|qwen4 [opciones extra]" >&2; exit 2 ;;
esac
nombre=$1; shift
if [ -n "${NVRTC:-}" ]; then
  export STRATA_NVRTC="$NVRTC/libnvrtc.so.12" LD_LIBRARY_PATH="$NVRTC${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
exec "$STRATA" serve --model "$MODELO" --alias "$nombre-35b" --gpu --backend cuda --ctx 24576 --kv q8 "${ajuste[@]}" \
  --think false --jinja --addr "127.0.0.1:${PUERTO:-8110}" "$@"
