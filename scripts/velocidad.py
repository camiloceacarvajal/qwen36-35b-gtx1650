#!/usr/bin/env python3
"""Mide cuántos tokens por segundo lee y escribe cada configuración, una después de la otra.

  python3 velocidad.py -n 2 "" "--moe-cache-mib 256 --moe-cache-cpu-share 0.97"

Cada texto entre comillas son opciones de llama-server que se agregan a --base ("" = solo la base).
Cada medición usa un mensaje nuevo, para que el servidor no reutilice nada, y la primera no se cuenta.
Hazlo con el PC en reposo y enchufado.
"""
import statistics as st
import comun

a = comun.argumentos(__doc__.splitlines()[0])
a.add_argument("-n", type=int, default=2, help="mediciones por configuración")
a.add_argument("--entrada", type=int, default=6600, help="tokens del mensaje")
a.add_argument("--salida", type=int, default=256, help="tokens que escribe")
a.add_argument("config", nargs="*", default=["", comun.CACHE])
o = comun.leer(a)

for cfg in o.config:
    lee, escribe = [], []
    try:
        with comun.Servidor(o, cfg) as s:
            for i in range(o.n + 1):
                msj = s.recortar(comun.texto(o.entrada // 15, 1000 + i), o.entrada)
                t, _, _ = s.chat([{"role": "user", "content": msj + "\n\nResume lo anterior con detalle, en varios párrafos."}], o.salida)
                if i:
                    lee.append(t["prompt_per_second"])
                    escribe.append(t["predicted_per_second"])
            print(f"{cfg or '(base)'}\n  escribe {st.median(escribe):.1f} tok/s {[round(x, 1) for x in escribe]}"
                  f" · lee {st.median(lee):.0f} tok/s · {t['prompt_n']} tokens leídos, {t['predicted_n']} escritos"
                  f" · VRAM {s.pico} MiB · listo en {s.carga:.0f} s", flush=True)
    except (RuntimeError, OSError) as e:
        print(f"{cfg or '(base)'}\n  FALLÓ: {e}", flush=True)
