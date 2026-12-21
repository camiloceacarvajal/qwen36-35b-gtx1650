#!/usr/bin/env bash
# Arranca Qwen3.6-35B-A3B (UD-Q4_K_M) en una tarjeta de 4 GB con llama.cpp v1.2.0 o posterior.
# Uso: LLAMA_SERVER=/ruta/llama-server MODELO=/ruta/modelo.gguf ./arrancar.sh [opciones extra]
set -euo pipefail
: "${LLAMA_SERVER:?falta LLAMA_SERVER=/ruta/llama-server}"
: "${MODELO:?falta MODELO=/ruta/modelo.gguf}"

# mlock fija ~20 GB en RAM. Si el límite es menor, el modelo parte igual, pero Linux puede mandar partes al disco.
if [ "$(ulimit -l)" != unlimited ]; then
  echo "aviso: 'ulimit -l' es $(ulimit -l) KB; con systemd usa LimitMEMLOCK=infinity" >&2
fi

exec "$LLAMA_SERVER" -m "$MODELO" \
  -ngl 99 --cpu-moe \
  -t "${HILOS:-6}" -c 24576 -fa 1 -np 2 --kv-unified -ub 2048 \
  --load-mode mmap+mlock \
  --moe-cache-mib 256 --moe-cache-cpu-share 0.97 \
  --ctx-checkpoints 32 \
  --jinja --reasoning off \
  --host 127.0.0.1 --port "${PUERTO:-8090}" --alias qwen3.6-35b "$@"
