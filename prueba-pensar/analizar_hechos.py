#!/usr/bin/env python3
"""python3 analizar_hechos.py   Aciertos, errores afirmados y «no sé» de hechos.py. Solo preguntas con las tres formas terminadas."""
import collections, json, os, random, sys

from estadistica import mcnemar, wilson

F, r = ("rapido", "lista", "piensa"), {}
for x in map(json.loads, open(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/res/hechos.jsonl")):
    if not x["error"]:
        r.setdefault(x["id"], {})[x["forma"]] = x
V = [v for v in r.values() if len(v) == 3]
N = len(V)
print("preguntas completas:", N)
for f in F:
    c, t = collections.Counter(v[f]["nota"] for v in V), sorted(v[f]["tok"] for v in V)
    dice = c["bien"] + c["mal"]
    print(f"{f:7} bien {wilson(c['bien'], N)} | mal {wilson(c['mal'], N)} | no sabe {c['no_sabe']} | sin respuesta {c['sin_respuesta']} | cuando responde acierta {wilson(c['bien'], dice) if dice else '-'} | tokens mediana {t[N // 2]} media {sum(t) // N}")


def dif(a, b, B=10000):
    z, d = random.Random(1), [x - y for x, y in zip(a, b)]
    s = sorted(sum(z.choices(d, k=N)) for _ in range(B))
    return f"{100 * sum(d) / N:+.0f} puntos [{100 * s[int(.025 * B)] / N:+.0f}; {100 * s[int(.975 * B)] / N:+.0f}]"


for a, b, que in (("piensa", "rapido", "bien"), ("piensa", "rapido", "mal"), ("lista", "rapido", "bien"), ("lista", "rapido", "mal")):
    x, y = ([v[f]["nota"] == que for v in V] for f in (a, b))
    g, p, pv = mcnemar(x, y)
    print(f"{'PRINCIPAL ' if (a, que) == ('piensa', 'bien') else '  '}{a} contra {b}, «{que}»: solo {a} {g}, solo {b} {p}, p = {pv:.3g}; {dif(x, y)}")
print("piensa llegó al tope:", sum(v["piensa"]["tope"] for v in V))
