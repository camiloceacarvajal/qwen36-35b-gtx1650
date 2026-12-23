#!/usr/bin/env python3
"""python3 -I preparar_hechos.py CARPETA   Baja 123 preguntas al azar de PopQA (datos de Wikidata, respuesta corta) y escribe CARPETA/hechos.json.

Solo temas con 5.000 visitas o más al mes en Wikipedia (columna s_pop) y relaciones con una respuesta clara:
quedan fuera oficio, género, color, deporte y religión, que admiten varias respuestas o se adivinan.
"""
import json, random, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

DONDE = '"s_pop">=5000' + "".join(f" AND \"prop\"<>'{p}'" for p in ("occupation", "genre", "color", "sport", "religion"))


def pide(desde, n=3):
    q = urllib.parse.urlencode(dict(dataset="akariasai/PopQA", config="default", split="test", where=DONDE, offset=desde, length=n))
    for i in range(5):
        try:
            with urllib.request.urlopen("https://datasets-server.huggingface.co/filter?" + q, timeout=30) as f:
                return json.load(f)
        except OSError:
            time.sleep(2 + 2 * i)
    raise SystemExit("no respondió")


total = pide(0, 1)["num_rows_total"]
bloques = random.Random(20261222).sample(range(total // 3), 41)
with ThreadPoolExecutor(4) as e:
    filas = [x["row"] for r in e.map(lambda b: pide(3 * b), bloques) for x in r["rows"]]
ps = [dict(id=x["id"], rel=x["prop"], pop=x["s_pop"], texto=x["question"], acepta=json.loads(x["possible_answers"])) for x in filas]
assert len({p["id"] for p in ps}) == 123 and all(p["acepta"] for p in ps)
random.Random(1).shuffle(ps)
json.dump(dict(ensayo=ps[:1], muestra=ps[3:]), open(sys.argv[1] + "/hechos.json", "w"), ensure_ascii=False, indent=1)
print("de", total, "elegibles;", len(ps[3:]), "preguntas")
