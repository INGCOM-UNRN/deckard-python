"""Comparación de salidas (especificación §3.2). Es la misma que usa hijitus en «Probar casos»:
un cambio acá necesita el mismo cambio allá y un caso nuevo en `tests/conformidad/casos.json`."""

from __future__ import annotations

import hashlib
import math
import re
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
        for la, lb in zip(a, b, strict=True):
            ta, tb = la.split(), lb.split()
            if len(ta) != len(tb) or not all(_tokens_iguales(x, y) for x, y in zip(ta, tb, strict=True)):
                return False
        return True
    raise ValueError(f"modo de comparación desconocido: {modo!r} (exacto, lineas o numeros)")


# ------------------------------------------------------------------ huellas (casos de verificación)
#
# Un caso de verificación se publica sin su salida: solo con la huella de la salida esperada,
# así hijitus dice si el programa pasa sin mostrar qué tenía que imprimir. La huella es el
# sha256 de la salida normalizada según el modo. En `numeros`, cada número se redondea a
# 9 cifras significativas: es una aproximación de la tolerancia de `comparar` (dos números
# muy cerca de un límite de redondeo pueden dar huellas distintas). El redondeo se hace sobre
# los dígitos de `repr()`, que son los mismos que da `String()` en JavaScript, para que
# hijitus calcule la misma huella.

CIFRAS = 9
_REPR = re.compile(r"^(-?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$")


def _redondeado(x: float) -> str:
    """El número con CIFRAS cifras significativas (mitad al par, sobre los dígitos de repr)."""
    if abs(x) < 1e-12:
        return "0"
    m = _REPR.match(repr(x))
    assert m, repr(x)
    signo, entero, frac, exp = m.group(1), m.group(2), m.group(3) or "", int(m.group(4) or 0)
    digitos = entero + frac
    exp += len(entero)  # valor = 0.digitos × 10^exp
    sin_ceros = digitos.lstrip("0")
    exp -= len(digitos) - len(sin_ceros)
    digitos = sin_ceros.rstrip("0") or "0"
    if len(digitos) > CIFRAS:
        resto = digitos[CIFRAS:]
        digitos = digitos[:CIFRAS]
        mitad = "5" + "0" * (len(resto) - 1)
        if resto > mitad or (resto == mitad and int(digitos[-1]) % 2 == 1):
            n = str(int(digitos) + 1)
            if len(n) > CIFRAS:
                exp += 1
            digitos = n[:CIFRAS]
        digitos = digitos.rstrip("0") or "0"
    mantisa = digitos[0] + ("." + digitos[1:] if len(digitos) > 1 else "")
    return f"{signo}{mantisa}e{exp - 1}"


def _canonico(token: str) -> str:
    x = _numero(token)
    return token if x is None else _redondeado(x)


def normalizar(salida: str, modo: Modo = "lineas") -> str:
    """La salida como la compara el modo, en una sola cadena (para la huella)."""
    if modo == "exacto":
        return salida
    ls = lineas(salida)
    if modo == "lineas":
        return "\n".join(ls)
    if modo == "numeros":
        return "\n".join(" ".join(_canonico(t) for t in l.split()) for l in ls)
    raise ValueError(f"modo de comparación desconocido: {modo!r} (exacto, lineas o numeros)")


def huella(salida: str, modo: Modo = "lineas") -> str:
    """sha256 de la salida normalizada: lo que se publica de un caso de verificación."""
    return hashlib.sha256(f"hijitus-verificacion\0{modo}\0{normalizar(salida, modo)}".encode("utf-8")).hexdigest()
