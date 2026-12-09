"""Una corrida aislada de un programa con su entrada (especificación §3.2 y §5).

El programa corre en otro proceso (`python -I -S`), en un directorio temporal vacío, con un entorno
mínimo y topes de CPU y memoria. `input()` se reemplaza: lee una línea de la entrada y guarda el
mensaje aparte, así la salida no incluye los mensajes. El código nunca se importa en este proceso.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

TIEMPO = 5.0
# Memoria virtual (RLIMIT_AS), no la usada: algunos CPython reservan más de 256 MB solo para arrancar
# (el 3.12 de uv), y con ese tope todo programa terminaba en MemoryError.
MEMORIA = 512 * 1024 * 1024

# Corre dentro del proceso aislado. Los eventos (mensajes de input() y el final) van por el
# descriptor que recibe en argv[2], como líneas JSON; stdout es solo la salida del programa.
_ARRANQUE = r'''
import builtins, json, os, sys, traceback
_ev = os.fdopen(int(sys.argv[2]), "w", encoding="utf-8")
def _evento(**d):
    _ev.write(json.dumps(d, ensure_ascii=False) + "\n"); _ev.flush()
class _SinEntrada(BaseException):
    pass
def _input(mensaje=""):
    mensaje = str(mensaje)
    sys.stdout.flush()
    _evento(tipo="mensaje", texto=mensaje)
    linea = sys.stdin.readline()
    if not linea:
        raise _SinEntrada()
    return linea[:-1] if linea.endswith("\n") else linea
builtins.input = _input
_ruta = sys.argv[1]
sys.argv = [_ruta]
try:
    with open(_ruta, encoding="utf-8") as _f:
        _codigo = compile(_f.read(), "<alumno>", "exec")
    exec(_codigo, {"__name__": "__main__", "__builtins__": builtins})
except _SinEntrada:
    sys.stdout.flush(); _evento(tipo="fin", veredicto="entrada")
except SystemExit as e:
    sys.stdout.flush()
    if e.code in (None, 0):
        _evento(tipo="fin", veredicto="ok")
    else:
        _evento(tipo="fin", veredicto="error", error=f"SystemExit: {e.code}", linea=None)
except BaseException as e:
    sys.stdout.flush()
    linea = None
    for fr in traceback.extract_tb(e.__traceback__):
        if fr.filename == "<alumno>":
            linea = fr.lineno
    if isinstance(e, SyntaxError) and e.filename == "<alumno>":
        linea = e.lineno
    _evento(tipo="fin", veredicto="error", error="".join(traceback.format_exception_only(type(e), e)).strip(), linea=linea)
else:
    sys.stdout.flush(); _evento(tipo="fin", veredicto="ok")
'''


@dataclass
class Corrida:
    """El resultado de una corrida. `veredicto` es `ok`, `error`, `tiempo` o `entrada`: la
    comparación con la salida esperada (`distinto`) la hace `casos`."""

    veredicto: str
    salida: str = ""
    mensajes: List[str] = field(default_factory=list)
    error: Optional[str] = None
    linea: Optional[int] = None

    def a_dict(self) -> dict:
        return {"veredicto": self.veredicto, "salida": self.salida, "mensajes": self.mensajes,
                "error": self.error, "linea": self.linea}


def _limitar(memoria: int, tiempo: float):  # pragma: no cover - corre en el hijo
    def preparar():
        try:
            import resource
            cpu = int(tiempo) + 1
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
            resource.setrlimit(resource.RLIMIT_AS, (memoria, memoria))
            resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        except (ImportError, ValueError, OSError):
            pass
        os.setsid()
    return preparar


def ejecutar(programa: str, entrada: str = "", *, tiempo: float = TIEMPO, memoria: int = MEMORIA,
             python: Optional[str] = None) -> Corrida:
    """Corre el texto `programa` con `entrada` como stdin."""
    with tempfile.TemporaryDirectory(prefix="deckard-python-") as tmp:
        ruta = Path(tmp) / "programa.py"
        ruta.write_text(programa, encoding="utf-8")
        leer, escribir = os.pipe()
        env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0"}
        try:
            proc = subprocess.Popen(
                [python or sys.executable, "-I", "-S", "-X", "utf8", "-c", _ARRANQUE, str(ruta), str(escribir)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=tmp, env=env, pass_fds=(escribir,),
                preexec_fn=_limitar(memoria, tiempo) if os.name == "posix" else None,
            )
        finally:
            os.close(escribir)
        with os.fdopen(leer, encoding="utf-8") as eventos:
            try:
                out, err = proc.communicate(entrada.encode("utf-8"), timeout=tiempo)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, 9)
                except (ProcessLookupError, PermissionError, AttributeError):
                    proc.kill()
                out, err = proc.communicate()
                return Corrida("tiempo", out.decode("utf-8", "replace"), _mensajes(eventos.read()), f"superó el tiempo límite ({tiempo:g} s)")
            texto_eventos = eventos.read()
    salida = out.decode("utf-8", "replace")
    evs = [json.loads(l) for l in texto_eventos.splitlines() if l.strip()]
    mensajes = [e["texto"] for e in evs if e.get("tipo") == "mensaje"]
    fin = next((e for e in reversed(evs) if e.get("tipo") == "fin"), None)
    if fin is None:
        # El proceso murió sin avisar: una señal (CPU, memoria) o algo que lo cortó.
        if proc.returncode in (-9, -24, 137, 152):
            return Corrida("tiempo", salida, mensajes, "superó el tiempo de CPU")
        detalle = err.decode("utf-8", "replace").strip().splitlines()
        return Corrida("error", salida, mensajes, detalle[-1] if detalle else f"terminó con el código {proc.returncode}")
    return Corrida(fin["veredicto"], salida, mensajes, fin.get("error"), fin.get("linea"))


def _mensajes(texto: str) -> List[str]:
    out = []
    for l in texto.splitlines():
        try:
            e = json.loads(l)
        except ValueError:
            continue
        if e.get("tipo") == "mensaje":
            out.append(e["texto"])
    return out
