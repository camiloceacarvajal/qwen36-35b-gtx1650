import math


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return f"{k}/{n} = {100 * p:.0f} % [{100 * (c - h):.0f}; {100 * (c + h):.0f}]"


def mcnemar(a, b):
    """(gana a, gana b, p exacta de dos colas) con los aciertos de a y b en las mismas preguntas."""
    g, p = sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b))
    n = g + p
    return g, p, min(1, 2 * sum(math.comb(n, i) for i in range(min(g, p) + 1)) / 2 ** n) if n else 1.0
