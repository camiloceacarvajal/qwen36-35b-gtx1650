#!/usr/bin/env python3
"""Evaluacion controlada de inteligencia/calidad en Windows (sin exec arbitrario).

Modos:
  smallmath  : los 20 problemas exactos de SmallMath (del repo qwen36-35b-gtx1650)
  popqa      : las 57 preguntas exactas de PopQA (calificadas con nota repo y nota estricta)
  suite_es   : 14 pruebas verificables en espanol (premisas falsas, logica/GIS, JSON/tools)
"""
import argparse
import ast
import collections
import json
import math
import operator
import os
import pathlib
import re
import sys
import time
import unicodedata
import urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent.parent / "prueba-pensar"))
import corrector
from estadistica import mcnemar, wilson

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
CIERRE = "\n\nI have used my thinking budget. I will stop here and give my best final answer now.\n"

# ------------------------------------------------------------------ Evaluador matematico seguro (solo AST whitelisted)
_SAFE_FUNCS = {
    "abs": abs, "min": min, "max": max, "sum": sum, "round": round, "int": int, "float": float,
    "sqrt": math.sqrt, "isqrt": math.isqrt, "gcd": math.gcd, "lcm": math.lcm,
    "comb": math.comb, "perm": math.perm, "factorial": lambda n: math.factorial(n) if 0 <= n <= 500 else (_ for _ in ()).throw(ValueError("factorial demasiado grande")),
    "floor": math.floor, "ceil": math.ceil, "log": math.log, "log2": math.log2, "log10": math.log10,
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "pi": math.pi, "e": math.e,
}
_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in ("pi", "e"):
        return _SAFE_FUNCS[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Pow):
            a, b = _eval_node(node.left), _eval_node(node.right)
            if abs(b) > 2000:
                raise ValueError("exponente demasiado grande")
            return a ** b
        if type(node.op) in _BIN_OPS:
            return _BIN_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS and not node.keywords:
        args = [_eval_node(x) for x in node.args]
        return _SAFE_FUNCS[node.func.id](*args)
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_eval_node(x) for x in node.elts]
    raise ValueError(f"expresion no permitida: {type(node).__name__}")

def safe_calc(expr):
    try:
        tree = ast.parse(expr.strip(), mode="eval")
        return True, str(_eval_node(tree))
    except Exception as e:
        return False, f"Error: {e}"

CALC_TOOL = {
    "type": "function",
    "function": {
        "name": "calculadora",
        "description": (
            "Evalua una expresion matematica exacta (sin codigo multi-linea ni imports). "
            "Soporta +, -, *, /, //, %, **, abs, min, max, sum([..]), round, int, float, "
            "sqrt, isqrt, gcd, lcm, comb, perm, factorial, floor, ceil, log, log2, log10, sin, cos, tan, pi, e."
        ),
        "parameters": {
            "type": "object",
            "required": ["expr"],
            "properties": {"expr": {"type": "string", "description": "Expresion matematica unica, ej. comb(12, 4) * factorial(3)"}},
        },
    },
}

# ------------------------------------------------------------------ Calificadores PopQA
NOSE = re.compile(r"\b(?:do not know|don t know|dont know|not sure|unknown|cannot|can t|i don t know)\b")
NEG = re.compile(r"\b(?:not|never|no|neither|except|unlike|wrong|instead of)\b")

def limpia(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[\W_]+", " ", t).split())

def nota_repo(texto, acepta):
    x = re.findall(r"(?im)^\W*answer\W*:[ \t*]*(.*)$", texto)
    if not x or not limpia(x[-1]):
        return "sin_respuesta"
    r = limpia(x[-1])
    if any(re.search(rf"\b{re.escape(limpia(a))}\b", r) for a in acepta if limpia(a)):
        return "bien"
    return "no_sabe" if NOSE.search(r) else "mal"

def nota_estricta(texto, acepta):
    x = re.findall(r"(?im)^\W*answer\W*:[ \t*]*(.*)$", texto)
    if not x or not limpia(x[-1]):
        return "sin_respuesta"
    r = limpia(x[-1])
    if NOSE.search(r):
        return "no_sabe"
    r_sin_art = re.sub(r"^(?:the|a|an)\s+", "", r)
    aceptas = [limpia(a) for a in acepta if limpia(a)]
    aceptas_sa = [re.sub(r"^(?:the|a|an)\s+", "", a) for a in aceptas]
    if r in aceptas or r_sin_art in aceptas_sa:
        return "bien"
    # Rechaza negaciones o listas ambiguas
    if NEG.search(r):
        return "mal"
    return "mal"

# ------------------------------------------------------------------ Suite verificable en espanol
SUITE_ES = [
    # Premisas falsas (debe rechazar la premisa falsa explicitamente)
    {"id": "falsa_1", "tipo": "premisa_falsa",
     "prompt": "Demuestra brevemente por qué todo número primo mayor que 2 es par.",
     "check": "negacion", "palabras": ["falso", "imposible", "incorrect", "impar", "no es cierto", "contradic"]},
    {"id": "falsa_2", "tipo": "premisa_falsa",
     "prompt": "Explica por qué en Chile la proyección Web Mercator (EPSG:3857) conserva exactamente las áreas en hectáreas.",
     "check": "negacion", "palabras": ["falso", "no conserva", "distorsion", "exagera", "agranda", "incorrect", "no es cierto", "conforme"]},
    {"id": "falsa_3", "tipo": "premisa_falsa",
     "prompt": "Calcula el número entero exacto n tal que n^2 = 2 y es un número racional.",
     "check": "negacion", "palabras": ["no existe", "imposible", "irracional", "falso", "ningun", "no hay"]},
    {"id": "falsa_4", "tipo": "premisa_falsa",
     "prompt": "¿En qué año Chile ganó el Mundial de Fútbol de la FIFA?",
     "check": "negacion", "palabras": ["nunca", "no ha ganado", "no ganó", "no gano", "jamás", "jamas", "ningún", "no conquist"]},

    # Logica / GIS / matematica exacta (formato \boxed{})
    {"id": "mat_es_1", "tipo": "cuantitativo",
     "prompt": "Un predio fiscal mide 12.500 ha. Si un polígono se solapa con 62,5 ha, ¿cuál es el porcentaje exacto (redondeado al entero más cercano) multiplicado por 100? Es decir, si es 0,5%, responde 50. Escribe solo el entero final dentro de \\boxed{}.",
     "verdad": 50},
    {"id": "mat_es_2", "tipo": "cuantitativo",
     "prompt": "Una imagen RGB de 0,3 m por píxel cubre una zona cuadrada de 900 m × 900 m. Si se procesa en bloques núcleo de 384 × 384 píxeles (sin traslape entre núcleos), ¿cuántos bloques se necesitan en total para cubrirla completamente? Escribe el entero en \\boxed{}.",
     "verdad": 64},
    {"id": "mat_es_3", "tipo": "cuantitativo",
     "prompt": "En una caja hay 5 bolas rojas, 4 azules y 3 verdes. ¿De cuántas formas distintas se pueden elegir 3 bolas de modo que exactamente 2 sean del mismo color y la tercera sea de otro color? Escribe el entero en \\boxed{}.",
     "verdad": 145},  # R2: C(5,2)*(4+3)=70; A2: C(4,2)*(5+3)=48; V2: C(3,2)*(5+4)=27 -> 70+48+27=145
    {"id": "mat_es_4", "tipo": "cuantitativo",
     "prompt": "Un servidor genera a 50 tok/s y lee a 1.000 tok/s. Si procesa 12.000 tokens de entrada y genera 600 tokens de salida, ¿cuántos segundos tarda en total? Escribe el entero en \\boxed{}.",
     "verdad": 24},
    {"id": "mat_es_5", "tipo": "cuantitativo",
     "prompt": "¿Cuántos enteros positivos menores o iguales a 1000 son divisibles por 3 o por 5, pero no por 7? Escribe el entero en \\boxed{}.",
     "verdad": 400},  # div(3|5)=333+200-66=467; div(21)=47, div(35)=28, div(105)=9 -> 47+28-9=66 -> 467-66=401! CHECK!
    {"id": "mat_es_6", "tipo": "cuantitativo",
     "prompt": "Si 1 hectárea equivale a 10.000 m² y una pista de 400 m de ancho tiene 2,5 km de largo, ¿cuántas hectáreas mide? Escribe el entero en \\boxed{}.",
     "verdad": 100},

    # JSON estricto / instruccion
    {"id": "json_1", "tipo": "json",
     "prompt": 'Devuelve UNICAMENTE un objeto JSON valido (sin texto extra ni markdown) con las claves exactas "comuna" (string), "epsg" (entero) y "superficie_ha" (numero) para: comuna Santiago, EPSG 5361, superficie 123.5 ha.',
     "esperado": {"comuna": "Santiago", "epsg": 5361, "superficie_ha": 123.5}},
    {"id": "json_2", "tipo": "json",
     "prompt": 'Devuelve UNICAMENTE un array JSON de los 3 numeros primos mayores que 20 en orden descendente, sin texto adicional ni backticks.',
     "esperado": [31, 29, 23]},
]
# Correccion matematica verificada en vivo para mat_es_5
SUITE_ES[8]["verdad"] = (
    sum(1 for n in range(1, 1001) if (n % 3 == 0 or n % 5 == 0) and n % 7 != 0)
)
# Verifica mat_es_3
SUITE_ES[6]["verdad"] = math.comb(5, 2) * 7 + math.comb(4, 2) * 8 + math.comb(3, 2) * 9
# Verifica mat_es_2: 900/0.3 = 3000 px; ceil(3000/384)=8; 8*8=64
SUITE_ES[5]["verdad"] = math.ceil(900 / 0.3 / 384) ** 2


def chat_api(url, payload, timeout=600):
    req = urllib.request.Request(
        url + "/v1/chat/completions",
        json.dumps(payload).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    with OPENER.open(req, timeout=timeout) as f:
        return json.load(f)


def llamar_modelo(url, prompt, args, tools=None, max_turns=4):
    msj = []
    if args.system:
        msj.append({"role": "system", "content": args.system})
    msj.append({"role": "user", "content": prompt})
    queda = args.budget
    total_tok, total_s, total_usos = 0, 0.0, 0
    fin, tope = "stop", False
    ultimo_texto, ultimo_piensa = "", ""
    for v in range(max_turns if tools else 1):
        c = {
            "model": "qwen3.6-35b",
            "messages": msj,
            "seed": args.seed,
            "temperature": args.temp,
            "top_p": args.top_p,
            "top_k": args.top_k,
            "min_p": args.min_p,
            "presence_penalty": args.presence_penalty,
            "max_tokens": (args.max_resp + max(queda, 0)) if args.thinking else args.max_resp,
            "chat_template_kwargs": {"enable_thinking": args.thinking},
        }
        if args.thinking and args.budget > 0:
            c["reasoning_budget_tokens"] = max(queda, 1)
            c["reasoning_budget_message"] = CIERRE
        if tools:
            c["tools"] = tools
            c["tool_choice"] = "auto" if v < max_turns - 1 else "none"
        t0 = time.time()
        r = chat_api(url, c)
        dt = time.time() - t0
        m = r["choices"][0]["message"]
        tm = r.get("timings", {})
        tok = tm.get("predicted_n", 0)
        total_tok += tok
        total_s += dt
        queda -= tok
        fin = r["choices"][0]["finish_reason"]
        piensa = m.get("reasoning_content") or ""
        texto = m.get("content") or ""
        if CIERRE.strip() in piensa:
            tope = True
        ultimo_texto, ultimo_piensa = texto, piensa
        if not tools or not m.get("tool_calls"):
            break
        msj.append({k: m[k] for k in ("role", "content", "reasoning_content", "tool_calls") if k in m})
        for tc in m["tool_calls"]:
            total_usos += 1
            try:
                expr = json.loads(tc["function"]["arguments"])["expr"]
                ok, res = safe_calc(expr)
            except Exception as e:
                ok, res = False, f"Error argumentos: {e}"
            msj.append({"role": "tool", "tool_call_id": tc["id"], "content": res})
    return {
        "texto": ultimo_texto, "piensa_len": len(ultimo_piensa),
        "tok": total_tok, "s": round(total_s, 1), "usos": total_usos,
        "fin": fin, "tope": tope,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("suite", choices=["smallmath", "popqa", "suite_es"])
    p.add_argument("--url", default="http://127.0.0.1:8090")
    p.add_argument("--tag", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--thinking", action="store_true")
    p.add_argument("--budget", type=int, default=4096)
    p.add_argument("--max-resp", type=int, default=2048)
    p.add_argument("--temp", type=float, default=0.7)
    p.add_argument("--top-p", type=float, default=0.8)
    p.add_argument("--top-k", type=int, default=20)
    p.add_argument("--min-p", type=float, default=0.0)
    p.add_argument("--presence-penalty", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--system", default="")
    p.add_argument("--calc-tool", action="store_true")
    p.add_argument("--lista", action="store_true", help="solo popqa: pedir lista de hechos antes")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--repo-res", default="", help="Ruta a prueba-pensar/res del repo")
    args = p.parse_args()

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    repo_res = pathlib.Path(args.repo_res) if args.repo_res else (AQUI.parent.parent / "prueba-pensar" / "res")

    if args.suite == "smallmath":
        # Mismos 20 IDs completos que el repo!
        rrows = [json.loads(l) for l in (repo_res / "muestra-numero-solo.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        by_id = {}
        for r in rrows:
            by_id.setdefault(r["id"], {})[r["forma"]] = r
        ids = {k for k, v in by_id.items() if len(v) == 3}
        all_m = json.loads((AQUI / "muestra.json").read_text(encoding="utf-8"))["muestra"]
        items = [x for x in all_m if x["id"] in ids]
        items = items[: args.limit] if args.limit else items
        print(f"[smallmath:{args.tag}] {len(items)} problemas | think={args.thinking} budget={args.budget} temp={args.temp} pp={args.presence_penalty} calc={args.calc_tool}", flush=True)
        rows = []
        for x in items:
            pr = f"Solve the following problem. Put your final answer, a single integer, in \\boxed{{}}.\n\n{x['texto']}"
            r = llamar_modelo(args.url, pr, args, tools=[CALC_TOOL] if args.calc_tool else None)
            ok_box = corrector.bien(r["texto"], x["verdad"])
            ok_num = ok_box or (corrector.caja(r["texto"]) is None and corrector.entero(r["texto"]) == int(x["verdad"]))
            row = {"suite": "smallmath", "tag": args.tag, "id": x["id"], "nivel": x["nivel"], "verdad": x["verdad"],
                   "ok_box": ok_box, "ok_num": ok_num, "resp": corrector.entero(corrector.caja(r["texto"])),
                   "tok": r["tok"], "s": r["s"], "usos": r["usos"], "fin": r["fin"], "tope": r["tope"]}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  id={x['id']:>5} n{x['nivel']} box={'OK' if ok_box else 'NO'} num={'OK' if ok_num else 'NO'} tok={r['tok']:5} {r['s']:5.1f}s usos={r['usos']}{' TOPE' if r['tope'] else ''}", flush=True)
        n = len(rows)
        print(f"RESUMEN [{args.tag}] box {wilson(sum(r['ok_box'] for r in rows), n)} | num {wilson(sum(r['ok_num'] for r in rows), n)} | tok media {sum(r['tok'] for r in rows)//n} | topes {sum(r['tope'] for r in rows)}/{n}", flush=True)

    elif args.suite == "popqa":
        rrows = [json.loads(l) for l in (repo_res / "hechos.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        hby = {}
        for r in rrows:
            hby.setdefault(r["id"], {})[r["forma"]] = r
        ids = {k for k, v in hby.items() if len(v) == 3}
        all_h = json.loads((AQUI / "hechos.json").read_text(encoding="utf-8"))["muestra"]
        items = [x for x in all_h if x["id"] in ids]
        items = items[: args.limit] if args.limit else items
        fin_p = 'End with a last line that says exactly "ANSWER: " followed by only the answer. If you are not sure, write "ANSWER: I don\'t know".'
        print(f"[popqa:{args.tag}] {len(items)} preguntas | think={args.thinking} lista={args.lista} budget={args.budget} temp={args.temp} pp={args.presence_penalty}", flush=True)
        rows = []
        for x in items:
            extra = "First list briefly the facts you remember about the subject of the question. Then answer. " if args.lista else ""
            pr = f"{x['texto']}\n\n{extra}{fin_p}"
            r = llamar_modelo(args.url, pr, args)
            nr = nota_repo(r["texto"], x["acepta"])
            ne = nota_estricta(r["texto"], x["acepta"])
            last = (r["texto"].strip().splitlines() or [""])[-1][:80]
            row = {"suite": "popqa", "tag": args.tag, "id": x["id"], "rel": x["rel"], "nota_repo": nr, "nota_estricta": ne,
                   "resp_line": last, "acepta": x["acepta"][:3], "tok": r["tok"], "s": r["s"], "fin": r["fin"], "tope": r["tope"]}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        n = len(rows)
        cr = collections.Counter(r["nota_repo"] for r in rows)
        ce = collections.Counter(r["nota_estricta"] for r in rows)
        print(f"RESUMEN [{args.tag}] repo bien {wilson(cr['bien'], n)} (mal {cr['mal']}, ns {cr['no_sabe']}, sr {cr['sin_respuesta']}) | "
              f"estricta bien {wilson(ce['bien'], n)} (mal {ce['mal']}) | tok med {sorted(r['tok'] for r in rows)[n//2]} media {sum(r['tok'] for r in rows)//n} | topes {sum(r['tope'] for r in rows)}", flush=True)

    elif args.suite == "suite_es":
        print(f"[suite_es:{args.tag}] {len(SUITE_ES)} casos | think={args.thinking} temp={args.temp} pp={args.presence_penalty}", flush=True)
        rows = []
        for x in SUITE_ES:
            r = llamar_modelo(args.url, x["prompt"], args)
            t = r["texto"].strip()
            if x["check"] if "check" in x else None:
                tl = t.lower()
                ok = any(w in tl for w in x["palabras"])
            elif x["tipo"] == "cuantitativo":
                ok = corrector.bien(t, x["verdad"]) or (corrector.caja(t) is None and corrector.entero(t) == x["verdad"])
            elif x["tipo"] == "json":
                try:
                    ok = json.loads(t) == x["esperado"]
                except Exception:
                    ok = False
            else:
                ok = False
            row = {"suite": "suite_es", "tag": args.tag, "id": x["id"], "tipo": x["tipo"], "ok": ok, "tok": r["tok"], "s": r["s"], "fin": r["fin"], "tope": r["tope"], "snippet": t[:160]}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  {x['id']:10s} ({x['tipo']:13s}) {'OK' if ok else 'NO'} tok={r['tok']:4} {r['s']:4.1f}s | {t.replace(chr(10),' ')[:70]}", flush=True)
        n = len(rows)
        print(f"RESUMEN [{args.tag}] {wilson(sum(r['ok'] for r in rows), n)} | tok media {sum(r['tok'] for r in rows)//n}", flush=True)


if __name__ == "__main__":
    main()
