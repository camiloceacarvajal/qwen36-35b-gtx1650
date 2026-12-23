#!/usr/bin/env python3
"""Baja de MathArena/smallmath_outputs solo si otros modelos acertaron en nuestros primeros N problemas (no guarda sus textos).  python3 -I publicados.py CARPETA N"""
import concurrent.futures as cf, json, sys, time, urllib.parse, urllib.request

D, N = sys.argv[1], int(sys.argv[2])
ids = [str(x["id"]) for x in json.load(open(f"{D}/muestra.json"))["muestra"][:N]]


def trae(modelo, grupo):
    w = f"\"model_name\"='{modelo}' AND (" + " OR ".join(f"\"problem_idx\"='{i}'" for i in grupo) + ")"
    u = "https://datasets-server.huggingface.co/filter?" + urllib.parse.urlencode(dict(dataset="MathArena/smallmath_outputs", config="default", split="train", where=w, length=100))
    for i in range(3):
        try:
            r = json.load(urllib.request.urlopen(u, timeout=25))
            assert r["num_rows_total"] <= 100
            return [dict(modelo=modelo, id=x["row"]["problem_idx"], nivel=x["row"]["level"], ok=x["row"]["correct"], tok=x["row"]["output_tokens"]) for x in r["rows"]]
        except OSError as e:
            print(modelo, grupo[0], e, flush=True)
            time.sleep(3)
    return []


with cf.ThreadPoolExecutor(3) as ex:
    sal = sum(ex.map(lambda a: trae(*a), [(m, ids[i:i + 12]) for m in ("Qwen4 35B A3B (low)", "Qwen3.8-27B (low)") for i in range(0, N, 12)]), [])
json.dump(sal, open(f"{D}/publicados.json", "w"))
for m in sorted({x["modelo"] for x in sal}):
    f = [x for x in sal if x["modelo"] == m]
    print(m, "respuestas", len(f), "problemas", len({x["id"] for x in f}), "acierto", round(sum(x["ok"] for x in f) / len(f), 3), "tokens medios", sum(x["tok"] for x in f) // len(f),
          {n: round(sum(x["ok"] for x in f if x["nivel"] == n) / max(1, sum(x["nivel"] == n for x in f)), 2) for n in (2, 3, 4, 5)})
