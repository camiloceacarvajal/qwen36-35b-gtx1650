#!/usr/bin/env python3
"""Baja SmallMath (MathArena, 600 problemas de competencias de 2026) y elige la muestra. No necesita cuenta.

python3 -I preparar.py CARPETA     baja solo lo que falte y escribe CARPETA/muestra.json

Fuente: https://huggingface.co/datasets/MathArena/smallmath — licencia CC BY-NC-SA 4.0: los problemas no se copian en el repositorio, se bajan.
"""
import json, os, random, re, sys, urllib.request

D = sys.argv[1]
URL = "https://datasets-server.huggingface.co/rows?dataset=MathArena/smallmath&config=default&split=train&offset={}&length=100"
NIVELES, SEMILLA = (2, 3, 4, 5), 20261222  # decidido antes de ver resultados: el 1 es muy fácil y el 6 casi no separa métodos

os.makedirs(D, exist_ok=True)
filas = []
for o in range(0, 600, 100):
    f = f"{D}/r{o}.json"
    if not os.path.exists(f):
        with urllib.request.urlopen(URL.format(o), timeout=60) as r, open(f, "wb") as g:
            g.write(r.read())
    filas += [x["row"] for x in json.load(open(f))["rows"]]
assert len(filas) == 600 and all(re.fullmatch(r"-?\d+", x["answer"].strip()) for x in filas)
r = random.Random(SEMILLA)
por = {n: r.sample(sorted((x for x in filas if x["level"] == n), key=lambda x: x["problem_idx"]), 100) for n in range(1, 7)}
corta = lambda x: dict(id=x["problem_idx"], nivel=x["level"], texto=x["problem"], verdad=x["answer"].strip(), fuente=x["source_competition"])
# un problema de cada nivel por vuelta: si se acaba el tiempo, los niveles quedan parejos
json.dump(dict(muestra=[corta(por[n][i]) for i in range(100) for n in NIVELES], ensayo=[corta(por[1][0]), corta(por[6][0])]), open(f"{D}/muestra.json", "w"), ensure_ascii=False, indent=1)
print("listo:", 100 * len(NIVELES), "problemas en orden")
