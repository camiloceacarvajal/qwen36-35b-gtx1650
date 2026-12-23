#!/usr/bin/env python3
"""Mide si pensar ayuda al mismo Qwen a recordar datos. Mismo servidor y mismas opciones que examen.py. Sigue donde quedó.

python3 hechos.py HH:MM     no empieza nada nuevo después de esa hora
python3 hechos.py ensayo    una pregunta fuera de la muestra
python3 hechos.py prueba    prueba el corrector

rapido   sin pensar, como quedó instalado
lista    sin pensar, pero se le pide anotar primero lo que sabe del tema
piensa   piensa hasta 2.048 tokens
Las tres pueden ejecutar programas y las tres pueden decir que no saben.
"""
import json, os, re, sys, time, unicodedata
import examen as ex

FORMAS = ("piensa", "rapido", "lista")
FIN = "End with a last line that says exactly \"ANSWER: \" followed by only the answer. If you are not sure, write \"ANSWER: I don't know\"."
PIDE = dict(rapido="{}\n\n" + FIN, piensa="{}\n\n" + FIN, lista="{}\n\nFirst list briefly the facts you remember about the subject of the question. Then answer. " + FIN)
NOSE = re.compile(r"\b(?:do not know|don t know|dont know|not sure|unknown|cannot|can t)\b")


def limpia(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[\W_]+", " ", t).split())


def nota(texto, acepta):
    """bien, mal, no_sabe o sin_respuesta."""
    x = re.findall(r"(?im)^\W*answer\W*:[ \t*]*(.*)$", texto)
    if not x or not limpia(x[-1]):
        return "sin_respuesta"
    r = limpia(x[-1])
    if any(re.search(rf"\b{re.escape(limpia(a))}\b", r) for a in acepta if limpia(a)):
        return "bien"
    return "no_sabe" if NOSE.search(r) else "mal"


def una(p, forma, sal):
    t0 = time.time()
    try:
        pasos, error = ex.resuelve(PIDE[forma].format(p["texto"]), forma == "piensa", True, 2048), None
    except Exception as e:  # noqa: un error del servidor se anota y no cuenta como hecho
        pasos, error = [], f"{type(e).__name__}: {e}"
        time.sleep(5)  # si el servidor se cerró, que no se gaste la cola en errores
    t = pasos[-1]["texto"] if pasos else ""
    d = dict(id=p["id"], rel=p["rel"], pop=p["pop"], forma=forma, nota=nota(t, p["acepta"]), acepta=p["acepta"], tok=sum(x["tok"] for x in pasos), s=round(time.time() - t0, 1), usos=sum(len(x["programas"]) for x in pasos),
             tope=any(ex.CIERRE.strip() in x["piensa"] for x in pasos), error=error, pasos=pasos)
    with ex.CANDADO:
        with open(sal, "a") as f:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(time.strftime("%T"), f"{p['id']:>8} {forma:7} {d['nota']:13} {d['tok']:5} tok {d['s']:5.0f} s usos {d['usos']}{' TOPE' if d['tope'] else ''}  {(t.strip().splitlines() or [''])[-1][:70]!r} acepta {p['acepta'][:2]} {error or ''}", flush=True)


def prueba():
    for t, a, n in [("x\nANSWER: Paris", ["Paris"], "bien"), ("**ANSWER:** São Paulo.", ["Sao Paulo"], "bien"), ("ANSWER: I don't know", ["Paris"], "no_sabe"), ("ANSWER: I don’t know", ["Paris"], "no_sabe"), ("ANSWER: Lyon", ["Paris"], "mal"),
                    ("It is Paris", ["Paris"], "sin_respuesta"), ("ANSWER:", ["Paris"], "sin_respuesta"), ("ANSWER: Parisian", ["Paris"], "mal"), ("ANSWER: Lyon\nANSWER: Paris", ["Paris"], "bien"), ("ANSWER: George R. R. Martin", ["George R.R. Martin"], "bien"),
                    ("ANSWER: the U.S.", ["US", "United States", "U.S."], "bien"), ("ANSWER: 東京", ["東京"], "bien")]:
        assert nota(t, a) == n, (t, a, n, nota(t, a))
    print("corrector de datos: 12 de 12")


if __name__ == "__main__":
    if sys.argv[1] == "prueba":
        sys.exit(prueba())
    ensayo = sys.argv[1] == "ensayo"
    sal = f"{ex.AQUI}/res/{'hechos-ensayo' if ensayo else 'hechos'}.jsonl"
    hechas = {(r["id"], r["forma"]) for r in map(json.loads, open(sal)) if not r["error"]} if os.path.exists(sal) else set()
    cola = [(p, f, sal) for p in json.load(open(f"{ex.AQUI}/datos/hechos.json"))["ensayo" if ensayo else "muestra"] for f in FORMAS if (p["id"], f) not in hechas]
    ex.corre(cola, una, "23:59" if ensayo else sys.argv[1], f"{ex.AQUI}/res/servidor-hechos.log")
