#!/usr/bin/env python3
"""python3 analizar.py [res/muestra.jsonl] [--numero-solo]   Resultados con intervalos. Solo problemas con las tres formas terminadas.

--numero-solo   también acepta una respuesta final que es únicamente el número, sin \\boxed (regla agregada después de medir: ver PLAN.md)"""
import json, os, random, sys

from corrector import caja, entero
from estadistica import mcnemar, wilson

AQUI = os.path.dirname(os.path.abspath(__file__))
F = ("directo", "python", "piensa_python")
r, arg = {}, [a for a in sys.argv[1:] if a != "--numero-solo"]
for x in map(json.loads, open(arg[0] if arg else f"{AQUI}/res/muestra.jsonl")):
    if not x["error"]:
        t = x["pasos"][-1]["texto"] if "pasos" in x else ""
        if "--numero-solo" in sys.argv and caja(t) is None and (n := entero(t)) is not None:
            x |= dict(resp=n, ok=n == int(x["verdad"]))
        r.setdefault(x["id"], {})[x["forma"]] = x
r = {k: v for k, v in r.items() if len(v) == 3}
N = len(r)


def dif(a, b, B=10000):
    z = random.Random(1)
    por = {}
    for i, v in enumerate(r.values()):
        por.setdefault(v["python"]["nivel"], []).append(a[i] - b[i])
    s = sorted(sum(sum(z.choices(d, k=len(d))) for d in por.values()) / N for _ in range(B))
    return f"{100 * (sum(a) - sum(b)) / N:+.0f} puntos [{100 * s[int(.025 * B)]:+.0f}; {100 * s[int(.975 * B)]:+.0f}]"


V = list(r.values())
ok = {f: [bool(v[f]["ok"]) for v in V] for f in F}
tok = {f: [v[f]["tok"] for v in V] for f in F}
duda = {"R1 no coinciden": [v["directo"]["resp"] is None or v["directo"]["resp"] != v["python"]["resp"] for v in V],
        "R2 sin programa": [v["python"]["usos"] == 0 or v["python"]["resp"] is None or v["python"]["fin"] == "length" for v in V]}
for k, d in duda.items():
    ok[k] = [c if e else p for c, p, e in zip(ok["piensa_python"], ok["python"], d)]
    tok[k] = [p + (c if e else 0) + (a if k.startswith("R1") else 0) for a, p, c, e in zip(tok["directo"], tok["python"], tok["piensa_python"], d)]
print("problemas completos:", N, {n: sum(v["python"]["nivel"] == n for v in V) for n in (2, 3, 4, 5)})
for k in ok:
    t = sorted(tok[k])
    print(f"{k:16} {wilson(sum(ok[k]), N):24} por nivel", {n: f"{sum(o for o, v in zip(ok[k], V) if v['python']['nivel'] == n)}/{sum(v['python']['nivel'] == n for v in V)}" for n in (2, 3, 4, 5)},
          f"tokens mediana {t[N // 2]} media {sum(t) // N} (~{sum(t) / N / 29.2:.0f} s)")
for k, d in duda.items():
    print(f"{k}: escala {sum(d)}/{N}; de los errores de «python» detecta {sum(e and not p for e, p in zip(d, ok['python']))}/{N - sum(ok['python'])}")
pr = [("piensa_python", "python"), ("python", "directo"), ("piensa_python", "directo"), ("R1 no coinciden", "python"), ("R2 sin programa", "python"), ("piensa_python", "R1 no coinciden")]
res = [(a, b, *mcnemar(ok[a], ok[b])) for a, b in pr]
print(f"PRINCIPAL {res[0][0]} contra {res[0][1]}: gana {res[0][2]}, pierde {res[0][3]}, p = {res[0][4]:.4g}; {dif(ok[res[0][0]], ok[res[0][1]])}")
m, tope = 0, 0
for i, x in enumerate(sorted(res[1:], key=lambda x: x[4])):
    tope = max(tope, min(1, x[4] * (len(res) - 1 - i)))
    print(f"  {x[0]} contra {x[1]}: gana {x[2]}, pierde {x[3]}, p Holm = {tope:.3g}; {dif(ok[x[0]], ok[x[1]])}")
print("piensa_python: llegó al tope", sum(v["piensa_python"]["tope"] for v in V), "| usó programas", sum(v["piensa_python"]["usos"] > 0 for v in V), "| python usó programas", sum(v["python"]["usos"] > 0 for v in V))
if os.path.exists(f"{AQUI}/datos/publicados.json"):
    P = json.load(open(f"{AQUI}/datos/publicados.json"))
    for m in sorted({x["modelo"] for x in P}):
        f = [x for x in P if x["modelo"] == m and int(x["id"]) in {int(i) for i in r}]
        if f:
            print(f"publicado {m}: {100 * sum(x['ok'] for x in f) / len(f):.0f} % en {len({x['id'] for x in f})} de esos problemas ({len(f)} respuestas), {sum(x['tok'] for x in f) // len(f)} tokens de media, sin programas")
