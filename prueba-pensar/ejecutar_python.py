#!/usr/bin/env python3
"""Ejecuta programas de Python escritos por el Qwen local, aislados del PC.

  ejecutar_python.py < programa.py      lo ejecuta y muestra lo que imprimió
  ejecutar_python.py --mcp              servidor MCP por entrada y salida estándar (así lo usa llama-server)

El programa no ve internet, tus archivos ni los otros procesos. Cada uno parte de cero y lo que escribe se borra al terminar.
Si el aislamiento no se puede armar, no ejecuta nada.
"""
import fcntl, itertools, json, os, re, signal, struct, subprocess, sys, threading

SEGUNDOS, MEMORIA, SALIDA = 20, "1G", 6000  # la salida que lee el modelo, en caracteres
IMPRESO = 20_000_000  # bytes que puede imprimir un programa
NOMBRE, HERRAMIENTA = "python", {
    "name": "ejecutar",
    "description": (
        "Ejecuta un programa de Python 3 y devuelve lo que imprime. "
        "Un programa escrito en la respuesta no se ejecuta y deja al usuario sin resultado: llama a esta herramienta, espera lo que devuelve y "  # sin esto Qwen escribe el programa y no lo ejecuta
        "responde con eso. Escribe código en la respuesta solo si el usuario pidió el código. "
        "Úsala siempre que la respuesta dependa de calcular, contar, ordenar, "
        "comparar números, sumar tablas, fechas y plazos, probabilidades, conversiones de unidades o coordenadas, contar o cambiar letras de un texto, "
        "o buscar la combinación que cumple unas condiciones: es más exacta que hacerlo de memoria. "
        "No la uses para redactar, opinar, traducir, explicar ni recordar datos: eso respóndelo directamente. "
        "Imprime con print los resultados que necesites. Cada llamada parte de cero, sin internet y sin acceso a los archivos del usuario: "
        "escribe los datos dentro del programa. Hay biblioteca estándar, numpy, scipy, sympy, pyproj y GDAL (osgeo)."),
    "inputSchema": {"type": "object", "required": ["code"],
                    "properties": {"code": {"type": "string", "description": "El programa completo de Python 3"}}},
}

# Corre dentro del aislamiento: como en un cuaderno, si la última línea es una expresión, muestra su valor.
# Tiene sus propias variables globales: un programa que define «eval», «print» o «type» no cambia lo que hace el corredor.
CORREDOR = "exec(%r, {'__name__': 'corredor'})" % r'''
import ast, fcntl, linecache, sys, traceback

def corta(x):
    """Deja las líneas del programa y las últimas de la biblioteca donde nació el error, también en los errores encadenados."""
    faltan = [x]
    while faltan:
        x = faltan.pop()
        mias = [i for i, f in enumerate(x.stack) if f.filename == n]
        x.stack = traceback.StackSummary.from_list([x.stack[i] for i in sorted({*mias[:1], *mias[-3:], *range(len(x.stack))[-4:]})])
        faltan += [y for y in (x.__cause__, x.__context__, *(x.exceptions or ())) if y]

g, n = sys.modules["__main__"].__dict__, "programa.py"
c = sys.stdin.read()
fcntl.fcntl(0, fcntl.F_ADD_SEALS, fcntl.F_SEAL_GROW)  # marca que no se puede deshacer: el programa sí llegó a leerse
sys.stdout.reconfigure(line_buffering=True)  # si se corta a la mitad, lo ya impreso no se pierde. Con -u se mezclan las líneas de varios hilos
linecache.cache[n] = (len(c), None, [x + "\n" for x in c.split("\n")], n)
try:
    a = ast.parse(c, n)
    u = a.body.pop() if a.body and isinstance(a.body[-1], ast.Expr) else None
    exec(compile(a, n, "exec"), g)
    v = eval(compile(ast.Expression(u.value), n, "eval"), g) if u else None
    if v is not None and not (isinstance(u.value, ast.Call) and getattr(u.value.func, "attr", "") == "write"):  # write devuelve cuántas letras escribió
        print(v)
except Exception as e:
    t = e.__traceback__
    while t and t.tb_frame.f_code.co_filename != n:
        t = t.tb_next
    x = traceback.TracebackException(type(e), e, t)
    corta(x)
    sys.stderr.write("".join(x.format()))
    sys.exit(1)
'''


def zona():
    z = os.path.realpath("/etc/localtime").split("/zoneinfo/")
    return z[1] if len(z) == 2 else "UTC"


def filtro():
    """Filtro seccomp para x86-64: niega los llaveros del kernel (no los separa ningún aislamiento), bpf, perf, userfaultfd, io_uring y los enchufes raros."""
    niega, familias, no, si = (248, 249, 250, 298, 321, 323, 425, 426, 427), (1, 2, 10, 16), (6, 0, 0, 0x50001), (6, 0, 0, 0x7FFF0000)
    p = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xC000003E), (6, 0, 0, 0x80000000), (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), no]  # otra arquitectura: se cierra; x32: no
    for n in niega:
        p += [(0x15, 0, 1, n), no]
    p += [(0x15, 0, len(familias) + 2, 41), (0x20, 0, 0, 16)] + [(0x15, len(familias) - i, 0, f) for i, f in enumerate(familias)] + [no, si]
    return b"".join(struct.pack("HBBI", *x) for x in p)


NUMERO = itertools.count(1)


def orden(fil):
    aislar = ["bwrap", "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--clearenv",
              "--seccomp", str(fil), "--hostname", "aislado", "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local", "--remount-ro", "/usr/local", "--ro-bind", "/etc/alternatives", "/etc/alternatives",  # numpy encuentra ahí sus bibliotecas
              "--ro-bind-try", "/etc/matplotlibrc", "/etc/matplotlibrc", "--ro-bind-try", "/etc/fonts", "/etc/fonts",
              "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
              "--proc", "/proc", *(x for d in ("driver", "bus", "asound", "scsi") if os.path.isdir(f"/proc/{d}") for x in ("--tmpfs", f"/proc/{d}", "--remount-ro", f"/proc/{d}")),  # identifican el PC
              "--dev", "/dev",
              "--ro-bind", "/dev/null", "/proc/cmdline", "--ro-bind", "/dev/null", "/proc/keys", "--size", "200000000", "--tmpfs", "/dev/shm", "--size", "200000000", "--tmpfs", "/tmp",
              "--remount-ro", "/dev", "--remount-ro", "/", "--chdir", "/tmp"]
    for k, v in dict(HOME="/tmp", PATH="/usr/bin", LANG="C.UTF-8", TZ=zona(), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MPLBACKEND="Agg").items():
        aislar += ["--setenv", k, v]
    return ["setpriv", "--pdeathsig", "KILL", "systemd-run", "--user", "--scope", "--unit", f"qwen-python-{os.getpid()}-{next(NUMERO)}", "--quiet", "--collect", "-p", f"MemoryMax={MEMORIA}", "-p", "MemorySwapMax=0", "-p", "OOMPolicy=continue", "-p", "TasksMax=64",
            "-p", "CPUQuota=200%", "-p", f"RuntimeMaxSec={SEGUNDOS + 5}",  # no quitar: es lo que corta el programa si matan a quien lo llamó mientras se armaba el aislamiento
            "prlimit", "--fsize=20000000", "--core=1", "--nofile=256",  # con 0, cada caída despierta igual a apport como root
            "env", "-i", "PATH=/usr/bin",  # el primer proceso del aislamiento es bwrap: sin esto se le leen las variables del PC en /proc/1/environ
            *aislar, "/usr/bin/python3", "-I", "-B", "-c", CORREDOR]


def limpia(b):
    """Texto sin órdenes de terminal, sin letras invisibles que dan vuelta el texto y sin marcas de turno del modelo."""
    t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", "\ufffd", b.decode("utf-8", "replace").replace("\r\n", "\n"))
    return re.sub(r"<(?=\||/?(?:think|tool_call|tool_response)>)", "< ", t)


def recorta(b, tope=SALIDA):
    """Lo que quedó escrito, sin pasar de «tope» letras: el principio y el final, sin dejar una línea a medias que parezca entera."""
    n, k = len(b), tope // 2
    t = limpia(b[:tope * 4])
    if n <= tope * 4 and len(t) <= tope:
        return t.rstrip().lstrip("\n")  # sin tocar la sangría de la primera línea
    a, b = t[:k], limpia(b[-tope * 2:])[-k:]
    i, j = a.rfind("\n"), b.find("\n")
    a, b = a[:i] if i > k - 200 else a + "…", b[j + 1:] if 0 <= j < 200 else "…" + b
    return f"{a}\n[... se omitió una parte: era muy largo ({n} bytes) ...]\n{b}".rstrip().lstrip("\n")


def junta(f, b):
    """Guarda lo que va imprimiendo el programa. Al pasar del máximo cierra el caño, y el programa ya no puede imprimir más."""
    with f:
        while len(b) < IMPRESO and (x := f.read(65536)):
            b += x


def sin_memoria(p):
    """¿El kernel mató algún proceso del programa por memoria? Sirve cuando el resto se queda esperándolo."""
    try:
        with open(f"/proc/{p.pid}/cgroup") as f, open(f"/sys/fs/cgroup{f.read().strip().split('::')[1]}/memory.events") as g:
            return not re.search(r"^oom_kill 0$", g.read(), re.M)
    except (OSError, IndexError):
        return False


def ejecuta(codigo, al_partir=lambda p: None):
    """Devuelve (salió bien, texto para el modelo)."""
    if not isinstance(codigo, str) or not codigo.strip():
        return False, "Error: falta el programa en «code»."
    ent, fil = (os.memfd_create(x, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING) for x in ("entrada", "filtro"))
    sal, err = bytearray(), bytearray()
    try:
        try:
            os.write(ent, codigo.encode("utf-8", "replace"))
            os.lseek(ent, 0, 0)
            os.write(fil, filtro())
            os.lseek(fil, 0, 0)
            p = subprocess.Popen(orden(fil), pass_fds=(fil,), stdin=ent, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, start_new_session=True)
        except OSError as e:
            return False, f"Error: no se pudo preparar el aislamiento, así que no se ejecutó nada ({e})."
        al_partir(p)
        hilos = [threading.Thread(target=junta, args=x, daemon=True) for x in ((p.stdout, sal), (p.stderr, err))]
        for h in hilos:
            h.start()
        try:
            p.wait(SEGUNDOS)
            corto = ""
        except subprocess.TimeoutExpired:
            corto = f"Error: el programa se detuvo por usar demasiada memoria (máximo {MEMORIA})." if sin_memoria(p) else f"Error: el programa se detuvo porque pasó de {SEGUNDOS} segundos. Usa un método más rápido."
            mata(p)
        for h in hilos:
            h.join(5)
        if max(len(sal), len(err)) >= IMPRESO:
            corto = f"Error: el programa imprimió más de {IMPRESO // 10**6} MB y se cortó: lo último que se ve no es el final."
        s, e = recorta(bytes(sal)), recorta(bytes(err), SALIDA // 2)
        if p.returncode == 0 and not corto:
            if not s and not e:
                return True, "El programa terminó sin imprimir nada. Usa print para mostrar el resultado."
            return True, (s + (f"\n[avisos]\n{e}" if e else "")).lstrip("\n")
        if not corto and p.returncode in (-9, 137):
            corto = f"Error: el programa se detuvo por usar demasiada memoria (máximo {MEMORIA}) o porque lo cancelaron."
        elif not corto and fcntl.fcntl(ent, fcntl.F_GET_SEALS) == 0:  # nadie llegó a leer el programa
            corto = "Error: no se pudo preparar el aislamiento, así que no se ejecutó nada."
        elif not corto and not e:
            corto = f"Error: el programa terminó con código {p.returncode} sin decir por qué" + (" (se cayó el intérprete)." if p.returncode in (132, 134, 135, 136, 139, 159) else ".")
        if "can't start new thread" in e or "Resource temporarily unavailable" in e:
            corto = corto or "Error: el máximo es de unos 60 hilos y procesos a la vez."
        return False, "\n".join(x for x in (s, corto or "Error:", e) if x)
    finally:
        for f in (ent, fil):
            os.close(f)


def mata(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    p.wait()


def mcp():
    candado, turno, vivos, cancelados = threading.Lock(), threading.Semaphore(2), {}, set()

    def responde(i, **r):
        with candado:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": i, **r}) + "\n")
            sys.stdout.flush()

    def parte(i, p):
        vivos[i] = p
        if i in cancelados:  # la cancelación llegó mientras partía
            mata(p)

    def llamada(i, par):
        with turno:
            if i in cancelados:
                return
            if par.get("name") != HERRAMIENTA["name"]:
                return responde(i, error={"code": -32602, "message": "no existe esa herramienta"})
            arg = par.get("arguments")
            bien, texto = ejecuta(arg.get("code") if isinstance(arg, dict) else None, lambda p: parte(i, p))
            vivos.pop(i, None)
            if i not in cancelados:
                responde(i, result={"content": [{"type": "text", "text": texto}], "isError": not bien})

    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    for linea in sys.stdin:
        try:
            m = json.loads(linea)
            i, que, par = m.get("id"), m.get("method"), m.get("params") or {}
            quien = par.get("requestId") if isinstance(par, dict) else None
        except (ValueError, AttributeError, RecursionError):
            continue
        par = par if isinstance(par, dict) else {}
        if not all(isinstance(x, (str, int, float, type(None))) for x in (i, quien)):
            continue
        if que == "initialize":
            responde(i, result={"protocolVersion": par.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                                "serverInfo": {"name": NOMBRE, "version": "1"}})
        elif que == "tools/list":
            responde(i, result={"tools": [HERRAMIENTA]})
        elif que == "tools/call":
            threading.Thread(target=llamada, args=(i, par), daemon=True).start()
        elif que == "ping":
            responde(i, result={})
        elif que == "notifications/cancelled":
            cancelados.add(quien)
            if p := vivos.get(quien):
                mata(p)
        elif i is not None:
            responde(i, error={"code": -32601, "message": "método desconocido"})
    for p in list(vivos.values()):
        mata(p)


if __name__ == "__main__":
    if sys.argv[1:] == ["--mcp"]:
        mcp()
    elif sys.argv[1:]:
        sys.exit(__doc__)
    else:
        bien, texto = ejecuta(sys.stdin.read())
        print(texto)
        sys.exit(not bien)
