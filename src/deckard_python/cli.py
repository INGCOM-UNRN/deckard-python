"""`deckard-python`: casos y corridas aisladas (especificación §4). Con `--json`, la salida sigue el
formato del ecosistema: `schema_version`, `ok`, `error` y los resultados."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .casos import correr_casos, modo_del_ejercicio
from .comparar import MODOS
from .ejecutor import TIEMPO, ejecutar
from .pruebas import ErrorPruebas, cargar, cargar_del_ejercicio, correr_todas, publicar

SCHEMA = 1


def _json(datos: dict) -> None:
    print(json.dumps({"schema_version": SCHEMA, **datos}, ensure_ascii=False, indent=2))


def _cmd_casos(a: argparse.Namespace) -> int:
    dir_ej = Path(a.ejercicio)
    try:
        programa = Path(a.programa) if a.programa else None
        resultados: list = list(correr_casos(dir_ej, programa, a.ocultos, a.comparar, a.tiempo))
        # tests/pruebas.yaml (§3.5): E/S y funciones, después de los casos de tests/*.in.
        pruebas = cargar_del_ejercicio(dir_ej, a.comparar or modo_del_ejercicio(dir_ej))
        if pruebas:
            texto = (programa or dir_ej / "solucion.py").read_text(encoding="utf-8")
            resultados += correr_todas(texto, pruebas, a.ocultos, a.tiempo)
    except ErrorPruebas as exc:
        motivo = f"tests/pruebas.yaml: {exc}"
        if a.json:
            _json({"ok": False, "error": motivo, "casos": []})
        else:
            print(f"✗ {motivo}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        if a.json:
            _json({"ok": False, "error": str(exc), "casos": []})
        else:
            print(f"✗ {exc}", file=sys.stderr)
        return 2
    ok = bool(resultados) and all(r.veredicto == "ok" for r in resultados)
    error = None if resultados else "el ejercicio no tiene casos (tests/*.out ni tests/pruebas.yaml)"
    _informar(a.json, resultados, error, ejercicio=dir_ej.name)
    return 0 if ok else 1


def _informar(como_json: bool, resultados: list, error: Optional[str], **extra) -> None:
    """Los resultados de casos (`casos.Resultado`) y de pruebas (`pruebas.ResultadoPrueba`)."""
    dicts = [r.a_dict() for r in resultados]
    if como_json:
        _json({"ok": bool(resultados) and all(d["veredicto"] == "ok" for d in dicts), "error": error, **extra,
               "total": len(dicts), "bien": sum(d["veredicto"] == "ok" for d in dicts), "casos": dicts})
        return
    for d in dicts:
        marca = "✓" if d["veredicto"] == "ok" else "✗"
        detalle = "" if d["veredicto"] == "ok" else f": {d['veredicto']}" + (f" ({d['error']})" if d["error"] else "")
        tipo = " (oculto)" if d["oculto"] else " (verificación)" if d["verificacion"] else " (opaca)" if d.get("opaca") else ""
        print(f"{marca} {d['nombre']}{tipo}{detalle}")
        if d["veredicto"] == "distinto" and "esperada" in d:
            print(f"    esperada: {d['esperada']!r}\n    obtenida: {d['obtenida']!r}")
        if d.get("mensaje"):
            print(f"    {d['mensaje']}")
    print(error or f"{sum(d['veredicto'] == 'ok' for d in dicts)}/{len(dicts)} casos bien")


def _cmd_pruebas(a: argparse.Namespace) -> int:
    """Valida un pruebas.yaml; con --programa lo corre y con --publicar lo escribe sin las respuestas."""
    try:
        pruebas = cargar(Path(a.archivo), a.comparar or "lineas")
        if a.publicar:
            import yaml

            datos = {"formato": 1, "pruebas": publicar(pruebas)}
            if a.json:
                _json({"ok": True, "error": None, **datos})
            else:
                print(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), end="")
            return 0
        if not a.programa:
            if a.json:
                _json({"ok": True, "error": None, "pruebas": [p.datos for p in pruebas]})
            else:
                print(f"✓ {len(pruebas)} pruebas válidas")
            return 0
        resultados = correr_todas(Path(a.programa).read_text(encoding="utf-8"), pruebas, a.ocultos, a.tiempo)
    except (OSError, ValueError) as exc:
        if a.json:
            _json({"ok": False, "error": str(exc), "casos": []})
        else:
            print(f"✗ {exc}", file=sys.stderr)
        return 2
    _informar(a.json, resultados, None if resultados else "no hay pruebas para correr")
    return 0 if resultados and all(r.veredicto == "ok" for r in resultados) else 1


def _cmd_ejecutar(a: argparse.Namespace) -> int:
    try:
        programa = Path(a.programa).read_text(encoding="utf-8")
        entrada = Path(a.entrada).read_text(encoding="utf-8") if a.entrada else ""
    except OSError as exc:
        if a.json:
            _json({"ok": False, "error": str(exc)})
        else:
            print(f"✗ {exc}", file=sys.stderr)
        return 2
    c = ejecutar(programa, entrada, tiempo=a.tiempo)
    if a.json:
        _json({"ok": c.veredicto == "ok", "error": c.error, **c.a_dict()})
    else:
        sys.stdout.write(c.salida)
        if c.veredicto != "ok":
            print(f"✗ {c.veredicto}" + (f": {c.error}" if c.error else ""), file=sys.stderr)
    return 0 if c.veredicto == "ok" else 1


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="deckard-python", description="Ejercicios Python para deckard: casos y corridas aisladas.")
    p.add_argument("--version", action="version", version=f"deckard-python {__version__}")
    sub = p.add_subparsers(dest="comando", required=True)

    c = sub.add_parser("casos", help="Corre la solución (o --programa) contra los casos del ejercicio.")
    c.add_argument("ejercicio", help="Directorio del ejercicio (con tests/).")
    c.add_argument("--programa", help="Otro programa en lugar de solucion.py (una entrega).")
    c.add_argument("--ocultos", action="store_true", help="Sumar los casos de tests/ocultos/.")
    c.add_argument("--comparar", choices=MODOS, help="Modo de comparación (por omisión, el de ejercicio.yaml o lineas).")
    c.add_argument("--tiempo", type=float, default=TIEMPO, help="Segundos por caso.")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=_cmd_casos)

    q = sub.add_parser("pruebas", help="Valida un pruebas.yaml (§3.5), lo corre contra un programa o lo publica.")
    q.add_argument("archivo", help="El pruebas.yaml.")
    q.add_argument("--programa", help="Correr las pruebas contra este programa.")
    q.add_argument("--ocultos", action="store_true", help="Sumar las pruebas ocultas.")
    q.add_argument("--publicar", action="store_true", help="Escribirlo sin las ocultas y con las opacas como huellas.")
    q.add_argument("--comparar", choices=MODOS, help="Modo por omisión de las pruebas de E/S (si el archivo no lo dice).")
    q.add_argument("--tiempo", type=float, default=TIEMPO, help="Segundos por prueba.")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=_cmd_pruebas)

    e = sub.add_parser("ejecutar", help="Una corrida aislada: la salida sin los mensajes de input().")
    e.add_argument("programa")
    e.add_argument("--entrada", help="Archivo con la entrada.")
    e.add_argument("--tiempo", type=float, default=TIEMPO)
    e.add_argument("--json", action="store_true")
    e.set_defaults(func=_cmd_ejecutar)

    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
