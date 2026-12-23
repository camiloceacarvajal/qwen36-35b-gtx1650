#!/usr/bin/env python3
"""Mide tres formas de usar el mismo Qwen con los mismos problemas. Sigue donde quedó.

python3 examen.py HH:MM [cuántos]      no empieza nada nuevo después de esa hora
python3 examen.py ensayo               dos problemas fuera de la muestra, para probar el programa

directo        sin pensar y sin herramientas
python         sin pensar, puede ejecutar programas (como quedó instalado el 22-12-2026)
piensa_python  piensa hasta PIENSA tokens en total y puede ejecutar programas
"""
import contextlib, json, os, signal, subprocess, sys, threading, time, urllib.request

signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import corrector, ejecutar_python as py

PUERTO, PAR = 8097, int(os.environ.get("PAR", 2))
PIENSA, RESPUESTA, DIRECTA, VUELTAS = 8000, 3000, 8192, 6  # 8192 es el tope que ya usa qwen-preguntar
CIERRE = "\n\nI have used my thinking budget. I will stop here and give my best final answer now.\n"
PIDE = "Solve the following problem. Put your final answer, a single integer, in \\boxed{{}}.\n\n{}"
PAUSA = os.environ.get("PAUSA", "")  # por ejemplo 13:00-13:30, para dejar libre la tarjeta
LLAMA = os.environ.get("LLAMA_SERVER", "llama-server")
MODELO = os.environ.get("MODELO", "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf")
SERVIDOR = [LLAMA, "-m", MODELO] + (f"-ngl 99 --cpu-moe -t 6 -c 24576 -fa 1 -np {PAR} --kv-unified -ub 2048 --load-mode mmap+mlock "
            f"--moe-cache-mib 256 --moe-cache-cpu-share 0.97 --ctx-checkpoints 32 --jinja --reasoning auto --host 127.0.0.1 --port {PUERTO} --alias qwen3.6-35b").split()
TOOL = {"type": "function", "function": {"name": "python_ejecutar", "description": py.HERRAMIENTA["description"], "parameters": py.HERRAMIENTA["inputSchema"]}}
ABRE = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
CANDADO = threading.Lock()


def pide(cuerpo):
    r = urllib.request.Request(f"http://127.0.0.1:{PUERTO}/v1/chat/completions", json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
    with ABRE(r, timeout=1800) as f:
        return json.load(f)


def resuelve(pedido, pensar, herr, piensa=PIENSA):
    msj, pasos, queda = [{"role": "user", "content": pedido}], [], piensa
    for v in range(VUELTAS + 1):
        c = dict(messages=msj, seed=1, top_k=20, min_p=0, temperature=0.6 if pensar else 0.7, top_p=0.95 if pensar else 0.8, max_tokens=RESPUESTA + max(queda, 0) if pensar else DIRECTA,
                 chat_template_kwargs={"enable_thinking": pensar})
        if pensar:
            c |= dict(reasoning_budget_tokens=max(queda, 1), reasoning_budget_message=CIERRE)
        if herr:
            c |= dict(tools=[TOOL], tool_choice="auto" if v < VUELTAS else "none")
        r = pide(c)
        m, t = r["choices"][0]["message"], r.get("timings", {})
        p = dict(tok=t.get("predicted_n", 0), lee=t.get("prompt_n", 0), tok_s=t.get("predicted_per_second", 0), fin=r["choices"][0]["finish_reason"], piensa=m.get("reasoning_content") or "", texto=m.get("content") or "", programas=[])
        pasos.append(p)
        queda -= p["tok"]
        if not m.get("tool_calls"):
            break
        msj.append({k: m[k] for k in ("role", "content", "reasoning_content", "tool_calls") if k in m})
        for x in m["tool_calls"]:
            try:
                cod = json.loads(x["function"]["arguments"])["code"]
            except (ValueError, KeyError, TypeError):
                cod, x["function"]["arguments"] = None, "{}"
            ok, sale = py.ejecuta(cod) if isinstance(cod, str) and cod.strip() else (None, "Error: el programa llegó cortado, escribe uno más corto.")
            p["programas"].append(dict(codigo=cod, bien=ok, sale=sale))
            msj.append({"role": "tool", "tool_call_id": x["id"], "content": sale})
    return pasos


def una(p, forma, sal):
    t0 = time.time()
    try:
        pasos, error = resuelve(PIDE.format(p["texto"]), forma == "piensa_python", forma != "directo"), None
    except Exception as e:  # noqa: un error del servidor se anota y no cuenta como hecho
        pasos, error = [], f"{type(e).__name__}: {e} {getattr(e, 'read', lambda: b'')()[:300]}"
        time.sleep(5)  # si el servidor se cerró, que no se gaste la cola en errores
    t = pasos[-1]["texto"] if pasos else ""
    d = dict(id=p["id"], nivel=p["nivel"], forma=forma, ok=corrector.bien(t, p["verdad"]), resp=corrector.entero(corrector.caja(t)), verdad=p["verdad"], tok=sum(x["tok"] for x in pasos), s=round(time.time() - t0, 1),
             usos=sum(len(x["programas"]) for x in pasos), fin=pasos[-1]["fin"] if pasos else "error", tope=any(CIERRE.strip() in x["piensa"] for x in pasos), error=error, pasos=pasos)
    with CANDADO:
        with open(sal, "a") as f:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(time.strftime("%T"), f"{p['id']:>6} n{p['nivel']} {forma:13} {'bien' if d['ok'] else 'MAL '} {d['tok']:6} tok {d['s']:6.0f} s  usos {d['usos']}{' TOPE' if d['tope'] else ''}  dio {d['resp']} era {d['verdad']}  {error or ''}", flush=True)


def pausa():
    a, _, b = PAUSA.partition("-")
    return a <= time.strftime("%H:%M") < b


@contextlib.contextmanager
def servidor(registro):
    with open(registro, "w") as log:
        s = subprocess.Popen(SERVIDOR, stdout=log, stderr=log)
        try:
            for _ in range(300):
                try:
                    ABRE(f"http://127.0.0.1:{PUERTO}/health", timeout=2).read()
                    break
                except OSError:
                    assert s.poll() is None, f"el servidor no partió: ver {registro}"
                    time.sleep(1)
            yield s
        finally:
            s.terminate()
            s.wait(60)


def corre(cola, trabajo, limite, registro):
    """Reparte la cola entre PAR hilos; no empieza nada nuevo después de la hora «limite»."""
    with servidor(registro) as s:
        print(time.strftime("%T"), "servidor listo;", len(cola), "tareas", flush=True)

        def obrero():
            while s.poll() is None:
                while pausa():
                    time.sleep(10)
                with CANDADO:
                    if not cola or time.strftime("%H:%M") >= limite:
                        return
                    x = cola.pop(0)
                trabajo(*x)

        hs = [threading.Thread(target=obrero) for _ in range(PAR)]
        [h.start() for h in hs]
        [h.join() for h in hs]
    print(time.strftime("%T"), "fin", flush=True)


def main():
    ensayo, sal = sys.argv[1] == "ensayo", f"{AQUI}/res/{'ensayo' if sys.argv[1] == 'ensayo' else 'muestra'}.jsonl"
    m = json.load(open(f"{AQUI}/datos/muestra.json"))
    ps = m["ensayo"] if ensayo else m["muestra"][:int(sys.argv[2]) if len(sys.argv) > 2 else 400]
    hechas = {(r["id"], r["forma"]) for r in map(json.loads, open(sal)) if not r["error"]} if os.path.exists(sal) else set()
    cola = [(p, f, sal) for p in ps for f in ("piensa_python", "python", "directo") if (p["id"], f) not in hechas]
    corre(cola, una, "23:59" if ensayo else sys.argv[1], f"{AQUI}/res/servidor.log")


if __name__ == "__main__":
    main()
