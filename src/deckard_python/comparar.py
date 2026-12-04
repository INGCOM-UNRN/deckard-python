"""Comparación de salidas (especificación §3.2). Es la misma que usa hijitus en «Probar casos»:
un cambio acá necesita el mismo cambio allá y un caso nuevo en `tests/conformidad/casos.json`."""

from __future__ import annotations

import math
from typing import List, Literal

Modo = Literal["exacto", "lineas", "numeros"]
MODOS: tuple = ("exacto", "lineas", "numeros")

#: Veredictos de un caso: `ok`, `distinto`, `error` (con la excepción), `tiempo` y `entrada`
#: (pidió más líneas de las que había).
VEREDICTOS: tuple = ("ok", "distinto", "error", "tiempo", "entrada")

TOLERANCIA = 1e-9


def lineas(texto: str) -> List[str]:
    """Las líneas sin los espacios del final ni las líneas en blanco del final."""
    ls = [l.rstrip() for l in texto.replace("\r\n", "\n").split("\n")]
    while ls and not ls[-1]:
        ls.pop()
    return ls


def _numero(s: str):
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def _tokens_iguales(a: str, b: str) -> bool:
    if a == b:
        return True
    x, y = _numero(a), _numero(b)
    return x is not None and y is not None and math.isclose(x, y, rel_tol=TOLERANCIA, abs_tol=1e-12)


def comparar(esperada: str, obtenida: str, modo: Modo = "lineas") -> bool:
    """¿La salida obtenida coincide con la esperada en ese modo?"""
    if modo == "exacto":
        return esperada == obtenida
    a, b = lineas(esperada), lineas(obtenida)
    if modo == "lineas":
        return a == b
    if modo == "numeros":
        if len(a) != len(b):
            return False
        for la, lb in zip(a, b):
            ta, tb = la.split(), lb.split()
            if len(ta) != len(tb) or not all(_tokens_iguales(x, y) for x, y in zip(ta, tb)):
                return False
        return True
    raise ValueError(f"modo de comparación desconocido: {modo!r} (exacto, lineas o numeros)")
