"""Los casos de un ejercicio (especificación §2 y §3): `tests/NN_<nombre>.in` y `.out`, y los
ocultos en `tests/ocultos/`, que solo usa la corrección."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from .comparar import MODOS, Modo, comparar
from .ejecutor import TIEMPO, Corrida, ejecutar


@dataclass
class Caso:
    nombre: str
    entrada: str
    salida: str
    oculto: bool = False


@dataclass
class Resultado:
    caso: Caso
    veredicto: str
    corrida: Corrida

    def a_dict(self) -> dict:
        d = {"nombre": self.caso.nombre, "oculto": self.caso.oculto, "veredicto": self.veredicto,
             "error": self.corrida.error, "linea": self.corrida.linea}
        if not self.caso.oculto:
            d.update(entrada=self.caso.entrada, esperada=self.caso.salida, obtenida=self.corrida.salida)
        return d


def _leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8") if ruta.is_file() else ""


def cargar_casos(dir_ejercicio: Path, ocultos: bool = False) -> List[Caso]:
    """Los casos en orden de nombre. Un `.out` sin `.in` es un caso sin entrada."""
    casos: List[Caso] = []
    dirs = [(Path(dir_ejercicio) / "tests", False)]
    if ocultos:
        dirs.append((Path(dir_ejercicio) / "tests" / "ocultos", True))
    for d, es_oculto in dirs:
        if not d.is_dir():
            continue
        nombres = sorted({p.stem for p in d.iterdir() if p.suffix in (".in", ".out") and p.is_file()})
        for n in nombres:
            if not (d / f"{n}.out").is_file():
                continue
            casos.append(Caso(n, _leer(d / f"{n}.in"), _leer(d / f"{n}.out"), es_oculto))
    return casos


_COMPARAR = re.compile(r"^comparar:\s*[\"']?(\w+)[\"']?\s*(#.*)?$", re.M)


def modo_del_ejercicio(dir_ejercicio: Path) -> Modo:
    """El campo `comparar` de `ejercicio.yaml` (por omisión, `lineas`)."""
    m = _COMPARAR.search(_leer(Path(dir_ejercicio) / "ejercicio.yaml"))
    modo = m.group(1) if m else "lineas"
    if modo not in MODOS:
        raise ValueError(f"comparar: {modo!r} no es un modo (exacto, lineas o numeros)")
    return modo  # type: ignore[return-value]


def correr_caso(programa: str, caso: Caso, modo: Modo = "lineas", tiempo: float = TIEMPO) -> Resultado:
    corrida = ejecutar(programa, caso.entrada, tiempo=tiempo)
    if corrida.veredicto != "ok":
        return Resultado(caso, corrida.veredicto, corrida)
    return Resultado(caso, "ok" if comparar(caso.salida, corrida.salida, modo) else "distinto", corrida)


def correr_casos(dir_ejercicio: Path, programa: Optional[Path] = None, ocultos: bool = False,
                 modo: Optional[Modo] = None, tiempo: float = TIEMPO) -> List[Resultado]:
    """Corre el programa (por omisión, `solucion.py`) contra los casos del ejercicio."""
    dir_ejercicio = Path(dir_ejercicio)
    ruta = programa or dir_ejercicio / "solucion.py"
    texto = ruta.read_text(encoding="utf-8")
    m = modo or modo_del_ejercicio(dir_ejercicio)
    return [correr_caso(texto, c, m, tiempo) for c in cargar_casos(dir_ejercicio, ocultos)]
