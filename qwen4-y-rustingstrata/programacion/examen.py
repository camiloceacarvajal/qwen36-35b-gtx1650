#!/usr/bin/env python3
"""examen.py ref | examen.py NOMBRE URL SEMILLA...  : encargos de programación con pruebas ocultas; si falla, una oportunidad de corregir con el error a la vista"""
import json, os, re, sys, time, urllib.request
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, "../../prueba-pensar")]
from ejecutar_python import ejecuta
from tareas import T
PIE = "\n\nResponde solo con un bloque de código Python completo, sin ejemplos de uso. Hay biblioteca estándar, numpy."
def corre(cod, t):
    if t["id"] == "expresion" and re.search(r"(?<![\w.])(eval|exec|compile)\(|import ast|from ast", cod): return False, "usa eval/exec/compile/ast, que estaba prohibido"
    ok, s = ejecuta(cod + "\n\n" + t["pruebas"] + "\nprint('PRUEBAS-OK')")
    return ok and s.rstrip().endswith("PRUEBAS-OK"), s
def codigo(r):
    b = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", r, re.S)
    return max(b, key=len) if b else r
def pide(url, ms, sem):
    c = dict(messages=ms, temperature=0.7, top_p=0.8, top_k=20, min_p=0, max_tokens=5000, seed=sem, stream=False)
    q = urllib.request.Request(url + "/v1/chat/completions", json.dumps(c).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(q, timeout=600)); return r["choices"][0]["message"].get("content") or "", r["usage"]["completion_tokens"], r["choices"][0].get("finish_reason")
if sys.argv[1] == "ref":
    for t in T:
        ok, s = corre(t["ref"], t); print(t["id"], "ok" if ok else "FALLA " + s[-700:])
    sys.exit()
mod, url = sys.argv[1:3]; sal = f"{AQUI}/res/{mod}.jsonl"
H = {(r["id"], r["sem"]) for r in map(json.loads, open(sal))} if os.path.exists(sal) else set()
os.makedirs(f"{AQUI}/res", exist_ok=True)
for sem in map(int, sys.argv[3:]):
    for t in T:
        if (t["id"], sem) in H: continue
        ms = [{"role": "user", "content": t["encargo"] + PIE}]; v = []
        try:
            for _ in range(2):
                t0 = time.time(); r, n, fin = pide(url, ms, sem); s = time.time() - t0; ok, e = corre(codigo(r), t)
                v.append(dict(ok=ok, s=round(s, 1), tok=n, fin=fin, resp=r, sal=e[-1500:]))
                if ok: break
                ms += [{"role": "assistant", "content": r}, {"role": "user", "content": "Al probarlo falló:\n\n" + e[-1200:] + "\n\nCorrige el código y responde solo con el bloque completo."}]
        except Exception as x: print(t["id"], "ERROR DE MOTOR", x, getattr(x, "read", lambda: b"")()[:300], flush=True); continue
        open(sal, "a").write(json.dumps(dict(id=t["id"], tipo=t["tipo"], sem=sem, vueltas=v), ensure_ascii=False) + "\n")
        print(time.strftime("%T"), f"{t['id']:14} s{sem}", " | ".join(f"{'bien' if x['ok'] else 'MAL '} {x['s']:5} s {x['tok']:5} tok {x['fin']}" for x in v), "" if v[0]["ok"] else repr(v[0]["sal"][-90:]), flush=True)
