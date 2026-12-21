#!/usr/bin/env python3
"""Comprueba que la memoria de la tarjeta alcance: un mensaje muy largo y después dos a la vez."""
import threading
import comun

a = comun.argumentos(__doc__)
a.add_argument("--extra", default=comun.CACHE, help="opciones que se agregan a --base")
a.add_argument("--largo", type=int, default=18000, help="tokens del mensaje largo")
o = comun.leer(a)

with comun.Servidor(o, o.extra) as s:
    def pedir(nombre, tokens, semilla, n):
        msj = s.recortar(comun.texto(tokens // 15, semilla), tokens) + "\n\nResume lo anterior en 10 puntos."
        try:
            t, _, _ = s.chat([{"role": "user", "content": msj}], n)
            print(f"{nombre}: leyó {t['prompt_n']} a {t['prompt_per_second']:.0f} tok/s, escribió {t['predicted_n']} a"
                  f" {t['predicted_per_second']:.1f} tok/s; pico de VRAM {s.pico} MiB", flush=True)
        except OSError as e:
            print(f"{nombre}: FALLÓ ({type(e).__name__}; {s.cola()}); pico de VRAM {s.pico} MiB", flush=True)

    pedir("largo", o.largo, 1, 300)
    hs = [threading.Thread(target=pedir, args=(f"a la vez {i}", 6000, 1 + i, 300)) for i in (1, 2)]
    [h.start() for h in hs]
    [h.join() for h in hs]
