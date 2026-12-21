"""Lo que comparten los bancos: arrancar llama-server, pedirle texto y medir la memoria de la tarjeta."""
import argparse, json, os, random, shlex, socket, subprocess, tempfile, threading, time, urllib.request

BASE = ("-ngl 99 --cpu-moe -t 6 -c 24576 -fa 1 -np 2 --kv-unified -ub 2048 --load-mode mmap+mlock "
        "--ctx-checkpoints 32 --jinja --reasoning off")
CACHE = "--moe-cache-mib 256 --moe-cache-cpu-share 0.97"


def argumentos(descripcion):
    a = argparse.ArgumentParser(description=descripcion)
    a.add_argument("--servidor", default=os.environ.get("LLAMA_SERVER"), help="ruta de llama-server (o LLAMA_SERVER)")
    a.add_argument("--modelo", default=os.environ.get("MODELO"), help="ruta del GGUF (o MODELO)")
    a.add_argument("--base", default=BASE, help="opciones comunes a todas las configuraciones")
    return a


def leer(a):
    o = a.parse_args()
    if not (o.servidor and o.modelo):
        a.error("faltan --servidor y --modelo (o las variables LLAMA_SERVER y MODELO)")
    return o


def vram():
    """MiB ocupados en la tarjeta; None si no hay nvidia-smi."""
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        return int(r.stdout.split()[0])
    except (OSError, IndexError, ValueError, subprocess.TimeoutExpired):
        return None


class Servidor:
    """with Servidor(o, "opciones extra") as s: s.chat(...). Siempre lo cierra al salir."""

    def __init__(self, o, extra="", espera=400):
        with socket.socket() as k:  # un puerto libre distinto en cada arranque
            k.bind(("127.0.0.1", 0))
            puerto = k.getsockname()[1]
        self.url, self.espera, self.pico, self._fin = f"http://127.0.0.1:{puerto}", espera, 0, False
        self.orden = [o.servidor, "-m", o.modelo, *shlex.split(o.base), *shlex.split(extra),
                      "--host", "127.0.0.1", "--port", str(puerto), "--alias", "m"]

    def __enter__(self):
        self.log, t0 = tempfile.TemporaryFile("w+"), time.time()
        self.p = subprocess.Popen(self.orden, stdout=self.log, stderr=subprocess.STDOUT)
        self._hilo = threading.Thread(target=self._mirar, daemon=True)
        self._hilo.start()
        while True:
            if self.p.poll() is not None or time.time() - t0 > self.espera:
                fin = self.cola()
                self.__exit__()
                raise RuntimeError(f"el servidor no partió: {fin}")
            try:
                urllib.request.urlopen(self.url + "/health", timeout=5).read()
                break
            except OSError:
                time.sleep(0.3)
        self.carga = time.time() - t0
        return self

    def __exit__(self, *_):
        self._fin = True
        self._hilo.join()
        if self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(60)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait()
        self.log.close()

    def _mirar(self):
        while not self._fin:
            self.pico = max(self.pico, vram() or 0)
            time.sleep(0.3)

    def cola(self):
        """Última línea del registro que explica un error."""
        self.log.seek(0)
        ls = [l.strip() for l in self.log if any(k in l.lower() for k in ("error", "out of memory", "failed", "invalid"))]
        return ls[-1][:160] if ls else "sin mensaje de error"

    def post(self, ruta, cuerpo, t=900):
        r = urllib.request.Request(self.url + ruta, json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=t) as f:
            return json.load(f)

    def chat(self, mensajes, n, temp=0.2, **extra):
        t0 = time.time()
        r = self.post("/v1/chat/completions", {"model": "m", "max_tokens": n, "temperature": temp, "messages": mensajes, **extra})
        return r["timings"], r["choices"][0]["message"], time.time() - t0

    def recortar(self, texto, n):
        """Los primeros n tokens de un texto."""
        return self.post("/detokenize", {"tokens": self.post("/tokenize", {"content": texto})["tokens"][:n]})["content"]


SUJETOS = ("La estación", "El refugio", "La cuadrilla", "El laboratorio", "La biblioteca", "El vivero", "La cooperativa", "El observatorio")
HECHOS = ("registró {a} visitas y {b} incidencias menores", "cambió {a} piezas antes de la semana {b}", "midió {a} mm de lluvia en {b} horas",
          "recibió {a} cajas, de las que devolvió {b}", "redujo el consumo de {a} a {b} kWh", "revisó {a} planos y corrigió {b}")
CIERRES = ("El encargado pidió repetir la medición.", "No hubo cambios respecto del mes anterior.", "Queda pendiente confirmar la fecha.",
           "El dato viene de una sola fuente.", "La diferencia se explica por el turno de noche.", "Se archivó junto con el informe previo.")


def texto(frases, semilla):
    """Un informe inventado: sirve para medir sin publicar los mensajes reales. Unos 27 tokens por frase."""
    r = random.Random(semilla)
    return "\n".join(f"{i}. {r.choice(SUJETOS)} {r.choice(HECHOS).format(a=r.randint(20, 990), b=r.randint(2, 19))}. {r.choice(CIERRES)}"
                     for i in range(1, frases + 1))
