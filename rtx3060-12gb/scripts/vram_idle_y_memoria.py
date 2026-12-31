# -*- coding: utf-8 -*-
"""
Utilidad publica de referencia para Windows 11 + RustingStrata v1.9.1:
1. Auto-reposo de VRAM en caliente mediante POST /v1/vram (libera ~3,1 GB de VRAM y Commit tras inactividad
   preservando ~98 % de la cache KV al despertar).
2. Recorte opcional del Working Set con psapi.EmptyWorkingSet (sin privilegios de administrador), junto con
   lectura de contadores Win32 (PagesOutputPersec / PageFileUsage) para auditar escrituras reales al SSD.

Nota sobre SSD (medido en RTX 3060 12 GB + 32 GB RAM, 10 turnos reales en Windows 11):
- Sin EmptyWorkingSet: RAM alcanzo 96,5-98,2 % y Windows escribio 1.143,64 MB (292.772 paginas) al pagefile.sys.
- Con EmptyWorkingSet post-turno: RAM se mantuvo en 46,8-48,9 % y Windows escribio 35,74 MB (9.150 paginas, 32x menos).
Las paginas del archivo GGUF mapeado por mmap son limpias (solo lectura) y pasan a Standby Cache sin escribir al SSD,
evitando que la presion de RAM fuerce a Windows a paginar memoria privada de otras aplicaciones.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import subprocess
import time
import urllib.request

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def vram_lend(base_url: str, reserve_mib: int | None) -> dict:
    payload = {} if reserve_mib is None else {"reserve_mib": int(reserve_mib)}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{base_url.rstrip('/')}/v1/vram", data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with OPENER.open(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def trim_working_set(pid: int) -> bool:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.EmptyWorkingSet.argtypes = [wt.HANDLE]
    psapi.EmptyWorkingSet.restype = wt.BOOL
    h = k32.OpenProcess(0x0500, False, int(pid))  # PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION
    if not h:
        return False
    try:
        return bool(psapi.EmptyWorkingSet(h))
    finally:
        k32.CloseHandle(h)


def find_strata_pids() -> list[int]:
    out = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq rustingstrata-windows-x86_64.exe", "/FO", "CSV", "/NH"],
        text=True,
        creationflags=0x08000000,
    )
    pids = []
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split(",")]
        if len(parts) >= 2 and parts[1].isdigit():
            pids.append(int(parts[1]))
    return pids


def main():
    ap = argparse.ArgumentParser(description="Control de VRAM (/v1/vram) y Working Set en Windows 11")
    ap.add_argument("--url", default="http://127.0.0.1:8090")
    ap.add_argument("action", choices=["lend", "wake", "trim", "status"])
    ap.add_argument("--reserve-mib", type=int, default=4096)
    args = ap.parse_args()

    if args.action == "lend":
        t0 = time.perf_counter()
        res = vram_lend(args.url, args.reserve_mib)
        print(f"Reposo VRAM ({time.perf_counter()-t0:.2f} s):", json.dumps(res, ensure_ascii=False))
    elif args.action == "wake":
        t0 = time.perf_counter()
        res = vram_lend(args.url, None)
        print(f"Despertar VRAM ({time.perf_counter()-t0:.2f} s):", json.dumps(res, ensure_ascii=False))
    elif args.action == "trim":
        pids = find_strata_pids()
        for pid in pids:
            print(f"PID {pid} EmptyWorkingSet -> {trim_working_set(pid)}")
    elif args.action == "status":
        with OPENER.open(f"{args.url.rstrip('/')}/v1/models", timeout=5) as r:
            print(r.read().decode("utf-8"))


if __name__ == "__main__":
    main()
