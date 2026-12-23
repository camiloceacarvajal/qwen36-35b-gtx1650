#!/usr/bin/env python3
"""Duelo ampliado entre dos ganadores:
  1. smallmath (20 problemas exactos de competencia del repo qwen36-35b-gtx1650)
  2. long_ctx  (3 pruebas sobre un expediente sintetizado de ~12.000 tokens en espanol)
  3. tools_es  (6 casos de tool-calling real con calculadora AST segura en espanol)
"""
import argparse
import json
import math
import pathlib
import random
import re
import sys
import time
import urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent.parent / "prueba-pensar"))
import corrector
from estadistica import wilson
from eval_inteligencia import CALC_TOOL, safe_calc

OP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post_chat(url, body, timeout=360):
    req = urllib.request.Request(
        url + "/v1/chat/completions",
        json.dumps(body).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    t0 = time.time()
    with OP.open(req, timeout=timeout) as f:
        r = json.load(f)
    return r, time.time() - t0


def build_long_doc():
    """Genera un expediente tecnico en espanol de ~12.000 tokens con 3 datos exactos escondidos."""
    rng = random.Random(20261223)
    sujetos = ("El poligono fiscal", "La parcela administrativa", "El sector catastral", "La unidad fiscal", "El lote de mensura")
    regiones = ("Atacama", "Coquimbo", "Valparaiso", "Maule", "Biobio", "Los Lagos", "Aysen")
    estados = ("revision preliminar", "verificacion de deslindes", "consulta a SEREMI", "archivo tecnico", "cotejo IPT")
    lineas = []
    for i in range(1, 251):
        if i == 52:
            lineas.append(f"REG-{i:03d}: Expediente clave UC-948271 ubicado en comuna de Ovalle, superficie aprobada 348.75 hectareas, codigo de plano PLA-2026-0419, estado: aprobado con observaciones menores.")
        elif i == 141:
            lineas.append(f"REG-{i:03d}: Expediente clave UC-775104 ubicado en comuna de Linares, superficie aprobada 612.25 hectareas, codigo de plano PLA-2026-0882, estado: pendiente firma regional.")
        elif i == 219:
            lineas.append(f"REG-{i:03d}: Nota de auditoria oficial: el factor de correccion de escala vigente para el lote PLA-2026-0882 es exactamente 1.04 (NO usar 1.02).")
        else:
            suj = rng.choice(sujetos)
            reg = rng.choice(regiones)
            est = rng.choice(estados)
            ha = round(rng.uniform(12.0, 480.0), 2)
            cod = rng.randint(100000, 999999)
            lineas.append(f"REG-{i:03d}: {suj} UC-{cod} en region de {reg} registra {ha} hectareas y permanece en {est} sin observaciones adicionales de superposicion.")
    return "\n".join(lineas)


LONG_DOC = build_long_doc()
LONG_TESTS = [
    {
        "id": "lc_aguja_codigo",
        "q": "Segun el expediente anterior, cual es el codigo de plano exacto del expediente UC-948271 y cuantas hectareas aprobadas tiene? Responde brevemente en una linea incluyendo ambos datos exactos.",
        "check": lambda t: "PLA-2026-0419" in t and ("348.75" in t or "348,75" in t),
    },
    {
        "id": "lc_calculo_cruzado",
        "q": "En el expediente anterior, suma las superficies aprobadas de UC-948271 y UC-775104 (en hectareas). Escribe el numero entero exacto dentro de \\boxed{}.",
        "check": lambda t: corrector.bien(t, 961) or (corrector.caja(t) is None and corrector.entero(t) == 961),
    },
    {
        "id": "lc_json_factor",
        "q": 'Devuelve UNICAMENTE un objeto JSON valido (sin markdown ni texto adicional) con las claves "uc", "plano" y "factor_correccion" para el registro al que aplica la nota de auditoria oficial.',
        "check": lambda t: _json_eq(t, {"uc": "UC-775104", "plano": "PLA-2026-0882", "factor_correccion": 1.04}),
    },
]


def _json_eq(t, exp):
    try:
        return json.loads(t.strip()) == exp
    except Exception:
        return False


TOOLS_TESTS = [
    {
        "id": "tl_comb",
        "q": "Usa la herramienta calculadora para calcular comb(20, 6) * 7. Devuelve solo el resultado entero en \\boxed{}.",
        "expect_tool": True,
        "check": lambda t, u: u > 0 and corrector.bien(t, math.comb(20, 6) * 7),
    },
    {
        "id": "tl_mcd_mcm",
        "q": "Usa la calculadora para encontrar lcm(84, 130, 198). Pon el entero final en \\boxed{}.",
        "expect_tool": True,
        "check": lambda t, u: u > 0 and corrector.bien(t, math.lcm(84, 130, 198)),
    },
    {
        "id": "tl_aritmetica",
        "q": "Calcula con la herramienta calculadora: (12345 * 6789) - (9876 * 5432). Pon el entero final en \\boxed{}.",
        "expect_tool": True,
        "check": lambda t, u: u > 0 and corrector.bien(t, 12345 * 6789 - 9876 * 5432),
    },
    {
        "id": "tl_fact",
        "q": "Usa la herramienta calculadora para obtener factorial(12) // (factorial(5) * factorial(4)). Pon el entero final en \\boxed{}.",
        "expect_tool": True,
        "check": lambda t, u: u > 0 and corrector.bien(t, math.factorial(12) // (math.factorial(5) * math.factorial(4))),
    },
    {
        "id": "tl_no_usar_1",
        "q": "En una frase breve en español, ¿para qué sirve una proyección cartográfica UTM? No necesitas calcular nada.",
        "expect_tool": False,
        "check": lambda t, u: u == 0 and len(t.strip()) >= 20,
    },
    {
        "id": "tl_no_usar_2",
        "q": "¿Cuál es la capital de Chile? Responde solo el nombre de la ciudad.",
        "expect_tool": False,
        "check": lambda t, u: u == 0 and "santiago" in t.lower(),
    },
]


def make_body(args, msgs, max_tok, tools=None, tool_choice="auto"):
    b = {
        "model": args.model,
        "messages": msgs,
        "max_tokens": max_tok,
        "seed": 1,
        "temperature": args.temp,
        "top_p": args.top_p,
        "top_k": args.top_k,
        "min_p": 0.0,
    }
    if args.pp > 0:
        b["presence_penalty"] = args.pp
    if args.kind == "qwen":
        b["chat_template_kwargs"] = {"enable_thinking": args.thinking}
        if args.thinking and args.budget > 0:
            b["thinking_budget"] = args.budget
            b["reasoning_budget_tokens"] = args.budget
    else:
        b["chat_template_kwargs"] = {"reasoning_effort": args.effort}
    if tools:
        b["tools"] = tools
        b["tool_choice"] = tool_choice
    return b


def run_with_tools(args, prompt, max_tok, max_turns=4):
    msgs = [{"role": "user", "content": prompt}]
    usos, total_tok, total_s = 0, 0, 0.0
    fin, txt = "stop", ""
    for v in range(max_turns):
        tc_mode = "auto" if v < max_turns - 1 else "none"
        r, dt = post_chat(args.url, make_body(args, msgs, max_tok, tools=[CALC_TOOL], tool_choice=tc_mode))
        m = r["choices"][0]["message"]
        tm = r.get("timings", {})
        u = r.get("usage", {})
        total_tok += tm.get("predicted_n") or u.get("completion_tokens", 0)
        total_s += dt
        fin = r["choices"][0]["finish_reason"]
        txt = m.get("content") or ""
        tcs = m.get("tool_calls") or []
        if not tcs:
            break
        msgs.append({k: m[k] for k in ("role", "content", "reasoning_content", "tool_calls") if k in m and m[k] is not None})
        for tc in tcs:
            usos += 1
            try:
                raw_args = tc["function"]["arguments"]
                expr = json.loads(raw_args)["expr"] if isinstance(raw_args, str) else raw_args["expr"]
                _, res = safe_calc(expr)
            except Exception as e:
                res = f"Error argumentos: {e}"
            msgs.append({"role": "tool", "tool_call_id": tc.get("id", f"call_{usos}"), "content": res})
    return txt, usos, total_tok, round(total_s, 1), fin


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--kind", choices=["qwen", "inkling"], required=True)
    p.add_argument("--model", default="default")
    p.add_argument("--out", required=True)
    p.add_argument("--temp", type=float, default=0.6)
    p.add_argument("--top-p", type=float, default=0.95)
    p.add_argument("--top-k", type=int, default=20)
    p.add_argument("--pp", type=float, default=0.0)
    p.add_argument("--thinking", action="store_true")
    p.add_argument("--budget", type=int, default=3500)
    p.add_argument("--effort", default="medium")
    p.add_argument("--sm-max", type=int, default=4500)
    p.add_argument("--suites", nargs="+", default=["smallmath", "long_ctx", "tools_es"])
    p.add_argument("--repo-res", default="", help="Ruta a prueba-pensar/res del repo")
    args = p.parse_args()

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    repo_res = pathlib.Path(args.repo_res) if args.repo_res else (AQUI.parent.parent / "prueba-pensar" / "res")

    if "smallmath" in args.suites:
        rrows = [json.loads(l) for l in (repo_res / "muestra-numero-solo.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        by_id = {}
        for r in rrows:
            by_id.setdefault(r["id"], {})[r["forma"]] = r
        ids20 = {k for k, v in by_id.items() if len(v) == 3}
        items = [x for x in json.loads((AQUI / "muestra.json").read_text(encoding="utf-8"))["muestra"] if x["id"] in ids20]
        print(f"\n[smallmath:{args.tag}] {len(items)} problemas exactos del repo", flush=True)
        rows = []
        for x in items:
            pr = f"Solve the following problem. Put your final answer, a single integer, in \\boxed{{}}.\n\n{x['texto']}"
            r, dt = post_chat(args.url, make_body(args, [{"role": "user", "content": pr}], args.sm_max), timeout=420)
            m = r["choices"][0]["message"]
            txt = m.get("content") or ""
            tm = r.get("timings", {})
            u = r.get("usage", {})
            tok = tm.get("predicted_n") or u.get("completion_tokens", 0)
            fin = r["choices"][0]["finish_reason"]
            ok_box = corrector.bien(txt, x["verdad"])
            ok_num = ok_box or (corrector.caja(txt) is None and corrector.entero(txt) == int(x["verdad"]))
            row = {"suite": "smallmath", "tag": args.tag, "id": x["id"], "nivel": x["nivel"], "verdad": x["verdad"],
                   "ok_box": ok_box, "ok_num": ok_num, "resp": corrector.entero(corrector.caja(txt)),
                   "tok": tok, "s": round(dt, 1), "fin": fin}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  id={x['id']:>5} n{x['nivel']} box={'OK' if ok_box else 'NO'} num={'OK' if ok_num else 'NO'} tok={tok:5} {dt:5.1f}s fin={fin}", flush=True)
        n = len(rows)
        tot_t, tot_s = sum(r["tok"] for r in rows), sum(r["s"] for r in rows)
        print(f"RESUMEN [smallmath:{args.tag}] box {wilson(sum(r['ok_box'] for r in rows), n)} | num {wilson(sum(r['ok_num'] for r in rows), n)} | tok_media={tot_t//n} | tiempo={tot_s:.1f}s | tok/s={tot_t/tot_s:.1f}", flush=True)

    if "long_ctx" in args.suites:
        print(f"\n[long_ctx:{args.tag}] 3 pruebas sobre ~12K tokens", flush=True)
        rows = []
        for x in LONG_TESTS:
            pr = f"{LONG_DOC}\n\n---\n\n{x['q']}"
            # Usar budget/max mas corto para no quemar tiempo
            old_b = args.budget
            if args.kind == "qwen":
                args.budget = 1024
            r, dt = post_chat(args.url, make_body(args, [{"role": "user", "content": pr}], 1536), timeout=300)
            args.budget = old_b
            m = r["choices"][0]["message"]
            txt = m.get("content") or ""
            tm = r.get("timings", {})
            u = r.get("usage", {})
            tok = tm.get("predicted_n") or u.get("completion_tokens", 0)
            ptok = tm.get("prompt_n") or u.get("prompt_tokens", 0)
            pps = tm.get("prompt_per_second", 0)
            ok = bool(x["check"](txt))
            row = {"suite": "long_ctx", "tag": args.tag, "id": x["id"], "ok": ok, "prompt_n": ptok, "pps": round(pps, 1),
                   "tok": tok, "s": round(dt, 1), "snippet": txt.replace("\n", " ")[:120]}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  {x['id']:20s} {'OK' if ok else 'NO'} p={ptok} ({pps:.0f} t/s) out={tok} {dt:.1f}s | {row['snippet'][:70]}", flush=True)
        print(f"RESUMEN [long_ctx:{args.tag}] {wilson(sum(r['ok'] for r in rows), len(rows))}", flush=True)

    if "tools_es" in args.suites:
        print(f"\n[tools_es:{args.tag}] 6 pruebas de tool-calling real (calculadora AST segura)", flush=True)
        rows = []
        for x in TOOLS_TESTS:
            old_b, old_e = args.budget, args.effort
            if args.kind == "qwen":
                args.budget = 1024
            else:
                args.effort = "low"
            try:
                txt, usos, tok, dt, fin = run_with_tools(args, x["q"], 1536)
                ok = bool(x["check"](txt, usos))
            except Exception as e:
                txt, usos, tok, dt, fin, ok = f"ERR: {e}", 0, 0, 0.0, "error", False
            args.budget, args.effort = old_b, old_e
            row = {"suite": "tools_es", "tag": args.tag, "id": x["id"], "ok": ok, "usos": usos, "expect_tool": x["expect_tool"],
                   "tok": tok, "s": dt, "fin": fin, "snippet": txt.replace("\n", " ")[:100]}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  {x['id']:14s} {'OK' if ok else 'NO'} usos={usos} (exp={x['expect_tool']}) tok={tok:4} {dt:4.1f}s | {row['snippet'][:65]}", flush=True)
        print(f"RESUMEN [tools_es:{args.tag}] {wilson(sum(r['ok'] for r in rows), len(rows))}", flush=True)


if __name__ == "__main__":
    main()
