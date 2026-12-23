"""Saca el último \\boxed{...} y lo compara con el entero correcto. «python3 corrector.py» lo prueba con respuestas buenas y malas."""
import re


def caja(t):
    i = max(t.rfind("\\boxed"), t.rfind("\\fbox"))
    if i < 0 or (j := t.find("{", i)) < 0:
        return None
    n = 0
    for k in range(j, len(t)):
        n += (t[k] == "{") - (t[k] == "}")
        if n == 0:
            return t[j + 1:k]
    return None


def entero(x):
    """El entero escrito en x, o None si no es exactamente un entero."""
    if x is None:
        return None
    x = re.sub(r"\\(?:text|mathrm|mathbf|textbf)\s*\{([^{}]*)\}", r"\1", x)
    x = re.sub(r"\\[,;:! ]|\{,\}|[\s$]|\\(?:left|right|displaystyle)", "", x).replace("−", "-").rstrip(".")
    x = re.sub(r"^[A-Za-z](?:_\w)?=", "", x)
    if re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+", x):
        x = x.replace(",", "")
    m = re.fullmatch(r"([+-]?\d+)(?:\.0+)?", x)
    return int(m[1]) if m else None


def bien(t, verdad):
    v = entero(caja(t))
    return v is not None and v == int(verdad)


if __name__ == "__main__":
    si = [(r"so \boxed{251}", 251), (r"\boxed{1,024}", 1024), (r"\boxed{1{,}024}", 1024), (r"\boxed{\text{7}}", 7), (r"$$\boxed{ -12 }$$", -12), (r"\boxed{5} no, \boxed{6}", 6), (r"\boxed{n=42}", 42),
          (r"\boxed{42.0}", 42), (r"\boxed{10\,000}", 10000), (r"\boxed{\mathbf{99}}.", 99), (r"\boxed{−3}", -3), (r"\boxed {8}", 8), (r"\boxed{$17$}", 17)]
    no = [(r"\boxed{252}", 251), ("251", 251), ("", 5), (r"\boxed{6} no, \boxed{5}", 6), (r"\boxed{\frac{12}{4}}", 3), (r"\boxed{42.5}", 42), (r"\boxed{1,2}", 12), (r"\boxed{25", 25), (r"\boxed{}", 0),
          (r"\boxed{3 \text{ or } 4}", 3), (r"\boxed{2^{5}}", 25), (r"\boxed{-7}", 7), (r"\boxed{x}", 0), (r"\boxed{10\%}", 10)]
    malas = [x for x in si if not bien(*x)] + [x for x in no if bien(*x)]
    print(f"{len(si) + len(no) - len(malas)} de {len(si) + len(no)} como corresponde", malas or "")
    raise SystemExit(bool(malas))
