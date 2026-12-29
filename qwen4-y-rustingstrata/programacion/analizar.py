#!/usr/bin/env python3
"""Resume res/qwen36.jsonl y res/qwen4.jsonl. La unidad independiente es el encargo: las dos vueltas de cada uno se suman."""
import json, os, statistics as st, sys
from collections import defaultdict
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "../../prueba-pensar"))
from estadistica import mcnemar
D = {m: [json.loads(l) for l in open(f"{AQUI}/res/{m}.jsonl")] for m in ("qwen36", "qwen4")}
def por_encargo(m, i):
    c = defaultdict(int)
    for r in D[m]: c[r["id"]] += r["vueltas"][i]["ok"]
    return c
for m, R in D.items():
    v = [x for r in R for x in r["vueltas"]]
    print(f"{m}: primer intento {sum(r['vueltas'][0]['ok'] for r in R)}/{len(R)}, con el segundo {sum(r['vueltas'][-1]['ok'] for r in R)}/{len(R)}, "
          f"{sum(x['s'] for x in v) / 60:.0f} min, mediana {st.median(r['vueltas'][0]['tok'] for r in R):.0f} tokens")
for n, i in (("primer intento", 0), ("con el segundo", -1)):
    a, b = por_encargo("qwen4", i), por_encargo("qwen36", i)
    g, p, pv = mcnemar([a[k] > b[k] for k in a], [b[k] > a[k] for k in a])
    print(f"{n}, por encargo: Qwen4 mejor en {g}, Qwen3.6 en {p}, iguales {len(a) - g - p}; p = {pv:.2f}")
print("ninguno resolvió:", [k for k in a if not a[k] and not b[k]])
