#!/usr/bin/env python3
"""Busca largos de instrucciones que hagan caer al servidor en el primer mensaje.

  python3 barrido_caidas.py --extra "--moe-cache-mib 256 --moe-cache-cpu-share 0.97" 448 40-1000:24

Reinicia el servidor en cada largo: la caída que encontramos solo aparece en el primer mensaje después de partir.
"""
import comun

a = comun.argumentos(__doc__.splitlines()[0])
a.add_argument("--extra", default="", help="opciones que se agregan a --base")
a.add_argument("--usuario", type=int, default=300, help="tokens del mensaje del usuario")
a.add_argument("largos", nargs="+", help="tokens de las instrucciones: un número o desde-hasta:paso")
o = comun.leer(a)

largos = []
for x in o.largos:
    r, _, paso = x.partition(":")
    ini, _, fin = r.partition("-")
    largos += range(int(ini), int(fin or ini) + 1, int(paso or 1))

caidas = []
for i, n in enumerate(largos):
    with comun.Servidor(o, o.extra) as s:
        ins, usu = s.recortar(comun.texto(n // 10 + 5, i), n), s.recortar(comun.texto(o.usuario // 10 + 5, 500 + i), o.usuario)
        try:
            s.chat([{"role": "system", "content": ins}, {"role": "user", "content": usu}], 4, 0)
            print(f"{n}: bien", flush=True)
        except OSError as e:
            caidas.append(n)
            print(f"{n}: SE CAYÓ ({type(e).__name__}; {s.cola()})", flush=True)
print(f"{len(largos)} largos probados, {len(caidas)} caídas {caidas}")
