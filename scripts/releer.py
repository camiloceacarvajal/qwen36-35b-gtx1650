#!/usr/bin/env python3
"""Mide cuánto vuelve a leer el servidor cuando cambia la pregunta o se corta una respuesta.

  python3 releer.py "--ctx-checkpoints 0" "--ctx-checkpoints 32"
"""
import comun

a = comun.argumentos(__doc__.splitlines()[0])
a.add_argument("--entrada", type=int, default=6600, help="tokens de las instrucciones")
a.add_argument("config", nargs="*", default=["--ctx-checkpoints 0", "--ctx-checkpoints 32"])
o = comun.leer(a)

for cfg in o.config:
    print(cfg or "(base)")
    with comun.Servidor(o, f"{comun.CACHE} {cfg}") as s:
        def pedir(nombre, ms, n):
            t, m, seg = s.chat(ms, n)
            print(f"  {nombre}: leyó {t['prompt_n']} tokens, {seg:.1f} s en total", flush=True)
            return m["content"]

        ins = {"role": "system", "content": s.recortar(comun.texto(o.entrada // 15, 1), o.entrada)}
        for i, p in enumerate(("¿Qué dice el punto 3?", "¿Quién aparece en el punto 8?", "¿Qué quedó pendiente en el punto 12?"), 1):
            pedir(f"pregunta {i}", [ins, {"role": "user", "content": p}], 40)
        ms = [{"role": "user", "content": s.recortar(comun.texto(o.entrada // 15, 2), o.entrada) + "\n\nExplica lo anterior en 8 puntos."}]
        ms += [{"role": "assistant", "content": pedir("respuesta cortada", ms, 80)}, {"role": "user", "content": "¿Cuál pesa más?"}]
        pedir("seguir después del corte", ms, 80)
