"""`pruebas.yaml` (especificación §3.5): pruebas de E/S y de funciones, opacas u ocultas, con
mensajes para el alumno.

`cargar` valida el archivo y devuelve las pruebas en su forma normalizada, la misma que publica
la ficha y que valida hijitus (`tests/conformidad/pruebas.json`). `correr` las corre con el
ejecutor aislado.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from .comparar import MODOS, comparar, huella
from .ejecutor import TIEMPO, Corrida, ejecutar
from .funciones import Otro, de_json, desde_literal, desde_yaml, huella_valor, iguales, mostrar

ARCHIVO = "pruebas.yaml"
FORMATO = 1

_CAMPOS_ARCHIVO = {"formato", "comparar", "mensajes", "pruebas"}
_CAMPOS_PRUEBA = {
    "nombre", "entrada", "entrada_b64", "salida", "huella", "huella_salida", "funcion", "argumentos",
    "argumentos_py", "nombrados", "nombrados_py", "resultado", "resultado_py", "comparar", "opaca", "oculta", "mensajes",
}
_HUELLA = re.compile(r"^[0-9a-f]{64}$")


class ErrorPruebas(ValueError):
    """`pruebas.yaml` no es válido: el mensaje dice dónde."""


@dataclass
class Prueba:
    """Una prueba en su forma normalizada (`datos`, el dict de la ficha y de la conformidad)."""

    datos: Dict[str, Any]

    @property
    def nombre(self) -> str:
        return self.datos["nombre"]

    @property
    def funcion(self) -> bool:
        return self.datos["tipo"] == "funcion"

    @property
    def opaca(self) -> bool:
        return self.datos["opaca"]

    @property
    def oculta(self) -> bool:
        return self.datos["oculta"]


def _texto(v: Any, donde: str) -> str:
    if not isinstance(v, str):
        raise ErrorPruebas(f"{donde} tiene que ser un texto (entre comillas si es un número)")
    return v


def _mensajes(v: Any, donde: str) -> Dict[str, str]:
    if not isinstance(v, dict):
        raise ErrorPruebas(f"{donde}: «mensajes» tiene que tener «bien» y/o «mal»")
    sobra = set(v) - {"bien", "mal"}
    if sobra:
        raise ErrorPruebas(f"{donde}: «mensajes» solo admite «bien» y «mal» (sobra {', '.join(sorted(map(str, sobra)))})")
    return {k: _texto(v[k], f"{donde}: mensajes.{k}") for k in ("bien", "mal") if k in v}


def _bool(v: Any, donde: str) -> bool:
    if not isinstance(v, bool):
        raise ErrorPruebas(f"{donde} tiene que ser true o false")
    return v


def _modo(v: Any, donde: str) -> str:
    if v not in MODOS:
        raise ErrorPruebas(f"{donde}: «comparar» tiene que ser exacto, lineas o numeros")
    return v


def _json(v: Any, donde: str, campo: str) -> Any:
    try:
        return desde_yaml(v)
    except ValueError:
        raise ErrorPruebas(f"{donde}: «{campo}» tiene un valor que no es null, booleano, número, texto, lista ni mapa (usá «{campo}_py»)") from None


def _identificador(v: Any) -> bool:
    return isinstance(v, str) and v.isidentifier()


def normalizar(datos: Any, comparar_defecto: str = "lineas") -> List[Prueba]:
    """Valida un `pruebas.yaml` ya leído y devuelve sus pruebas normalizadas."""
    if not isinstance(datos, dict):
        raise ErrorPruebas("el archivo tiene que ser un mapa con «formato» y «pruebas»")
    sobra = set(datos) - _CAMPOS_ARCHIVO
    if sobra:
        raise ErrorPruebas(f"campo desconocido: {', '.join(sorted(map(str, sobra)))}")
    if datos.get("formato") != FORMATO:
        raise ErrorPruebas(f"«formato» tiene que ser {FORMATO}")
    modo = _modo(datos["comparar"], "el archivo") if "comparar" in datos else _modo(comparar_defecto, "el ejercicio")
    generales = _mensajes(datos["mensajes"], "el archivo") if "mensajes" in datos else {}
    lista = datos.get("pruebas")
    if not isinstance(lista, list):
        raise ErrorPruebas("«pruebas» tiene que ser una lista")
    return [_prueba(p, i, modo, generales) for i, p in enumerate(lista, 1)]


def _prueba(p: Any, i: int, modo: str, generales: Dict[str, str]) -> Prueba:
    donde = f"prueba {i}"
    if not isinstance(p, dict):
        raise ErrorPruebas(f"{donde}: tiene que ser un mapa")
    sobra = set(p) - _CAMPOS_PRUEBA
    if sobra:
        raise ErrorPruebas(f"{donde}: campo desconocido: {', '.join(sorted(map(str, sobra)))}")
    nombre = _texto(p["nombre"], f"{donde}: «nombre»") if "nombre" in p else f"prueba {i}"
    if not nombre.strip():
        raise ErrorPruebas(f"{donde}: «nombre» está vacío")
    if "entrada" in p and "entrada_b64" in p:
        raise ErrorPruebas(f"{donde}: «entrada» o «entrada_b64», no las dos")
    entrada = _texto(p.get("entrada", ""), f"{donde}: «entrada»")
    if "entrada_b64" in p:
        try:
            entrada = base64.b64decode(_texto(p["entrada_b64"], f"{donde}: «entrada_b64»"), validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise ErrorPruebas(f"{donde}: «entrada_b64» no es base64 de un texto UTF-8") from None
    for h in ("huella", "huella_salida"):
        if h in p and not (isinstance(p[h], str) and _HUELLA.match(p[h])):
            raise ErrorPruebas(f"{donde}: «{h}» tiene que ser un sha256 en hexadecimal (64 caracteres)")
    d: Dict[str, Any] = {"nombre": nombre, "tipo": "funcion" if "funcion" in p else "es", "entrada": entrada}
    d["comparar"] = _modo(p["comparar"], donde) if "comparar" in p else modo
    if "salida" in p and "huella_salida" in p:
        raise ErrorPruebas(f"{donde}: «salida» o «huella_salida», no las dos")
    if d["tipo"] == "es":
        for c in ("argumentos", "argumentos_py", "nombrados", "nombrados_py", "resultado", "resultado_py", "huella_salida"):
            if c in p:
                raise ErrorPruebas(f"{donde}: «{c}» es de las pruebas de función (falta «funcion»)")
        if ("salida" in p) == ("huella" in p):
            raise ErrorPruebas(f"{donde}: una prueba de E/S lleva «salida» o «huella» (una de las dos)")
        if "salida" in p:
            d["salida"] = _texto(p["salida"], f"{donde}: «salida»")
        else:
            d["huella"] = p["huella"]
    else:
        if not _identificador(p["funcion"]):
            raise ErrorPruebas(f"{donde}: «funcion» tiene que ser el nombre de una función")
        d["funcion"] = p["funcion"]
        if "argumentos" in p and "argumentos_py" in p:
            raise ErrorPruebas(f"{donde}: «argumentos» o «argumentos_py», no los dos")
        if "argumentos" in p:
            if not isinstance(p["argumentos"], list):
                raise ErrorPruebas(f"{donde}: «argumentos» tiene que ser una lista")
            d["argumentos"] = _json(p["argumentos"], donde, "argumentos")
        elif "argumentos_py" in p:
            d["argumentos_py"] = _texto(p["argumentos_py"], f"{donde}: «argumentos_py»")
        else:
            d["argumentos"] = []
        if "nombrados" in p and "nombrados_py" in p:
            raise ErrorPruebas(f"{donde}: «nombrados» o «nombrados_py», no los dos")
        if "nombrados_py" in p:
            d["nombrados_py"] = _texto(p["nombrados_py"], f"{donde}: «nombrados_py»")
        if "nombrados" in p:
            n = p["nombrados"]
            if not isinstance(n, dict) or not all(_identificador(k) for k in n):
                raise ErrorPruebas(f"{donde}: «nombrados» tiene que ser un mapa de nombre a valor")
            d["nombrados"] = _json(n, donde, "nombrados")
        esperados = [c for c in ("resultado", "resultado_py", "huella") if c in p]
        if len(esperados) > 1:
            raise ErrorPruebas(f"{donde}: «resultado», «resultado_py» o «huella», uno solo")
        if not esperados and "salida" not in p and "huella_salida" not in p:
            raise ErrorPruebas(f"{donde}: falta lo esperado («resultado», «resultado_py», «huella» o «salida»)")
        if "resultado" in p:
            d["resultado"] = _json(p["resultado"], donde, "resultado")
        elif "resultado_py" in p:
            d["resultado_py"] = _texto(p["resultado_py"], f"{donde}: «resultado_py»")
        elif "huella" in p:
            d["huella"] = p["huella"]
        if "salida" in p:
            d["salida"] = _texto(p["salida"], f"{donde}: «salida»")
        elif "huella_salida" in p:
            d["huella_salida"] = p["huella_salida"]
    d["opaca"] = _bool(p["opaca"], f"{donde}: «opaca»") if "opaca" in p else False
    # Una prueba con huella es opaca: no hay valores que mostrar.
    if any(h in d for h in ("huella", "huella_salida")):
        d["opaca"] = True
    d["oculta"] = _bool(p["oculta"], f"{donde}: «oculta»") if "oculta" in p else False
    d["mensajes"] = {**generales, **(_mensajes(p["mensajes"], donde) if "mensajes" in p else {})}
    return Prueba(d)


def leer_yaml(texto: str) -> Any:
    try:
        return yaml.safe_load(texto)
    except yaml.YAMLError as exc:
        raise ErrorPruebas(f"no es YAML válido: {exc}") from None


def cargar(ruta: Path, comparar_defecto: str = "lineas") -> List[Prueba]:
    return normalizar(leer_yaml(Path(ruta).read_text(encoding="utf-8")), comparar_defecto)


def cargar_del_ejercicio(dir_ejercicio: Path, comparar_defecto: str = "lineas") -> List[Prueba]:
    """Las pruebas de `tests/pruebas.yaml`, o ninguna si no está."""
    ruta = Path(dir_ejercicio) / "tests" / ARCHIVO
    return cargar(ruta, comparar_defecto) if ruta.is_file() else []


# ------------------------------------------------------------------ publicar

def _literal(v: Any) -> Optional[str]:
    """El valor como literal de Python, si `ast.literal_eval` lo lee igual (no `nan` ni `inf`)."""
    r = repr(v)
    try:
        return r if iguales(desde_literal(r), v) else None
    except (ValueError, SyntaxError):
        return None


def _a_literales(d: Dict[str, Any]) -> None:
    """Los valores YAML de una prueba de función como literales: en JSON, `2.0` llegaría como `2`."""
    if "argumentos" in d:
        lit = _literal(tuple(d["argumentos"]))
        if lit is not None:
            d["argumentos_py"] = lit
            del d["argumentos"]
    if "nombrados" in d:
        lit = _literal(d["nombrados"])
        if lit is not None:
            d["nombrados_py"] = lit
            del d["nombrados"]
    if "resultado" in d:
        lit = _literal(d["resultado"])
        if lit is not None:
            d["resultado_py"] = lit
            del d["resultado"]


def publicada(p: Prueba) -> Dict[str, Any]:
    """La prueba como la publica la ficha: los valores de las funciones como literales de Python,
    y las opacas con huellas en lugar de los valores y la entrada en base64. No se llama con una
    oculta."""
    d = dict(p.datos)
    if p.funcion:
        _a_literales(d)
    if not p.opaca:
        return d
    if p.funcion:
        if "resultado" in d or "resultado_py" in d:
            v = desde_yaml(d.pop("resultado")) if "resultado" in d else desde_literal(d.pop("resultado_py"))
            d["huella"] = huella_valor(v)
        if "salida" in d:
            d["huella_salida"] = huella(d.pop("salida"), d["comparar"])
    elif "salida" in d:
        d["huella"] = huella(d.pop("salida"), d["comparar"])
    d["entrada_b64"] = base64.b64encode(d.pop("entrada").encode("utf-8")).decode("ascii")
    return d


def publicar(pruebas: List[Prueba]) -> List[Dict[str, Any]]:
    """Las pruebas que van al sitio: sin las ocultas y con las opacas en huellas."""
    return [publicada(p) for p in pruebas if not p.oculta]


# ------------------------------------------------------------------ correr

@dataclass
class ResultadoPrueba:
    prueba: Prueba
    veredicto: str
    corrida: Corrida
    #: Lo esperado y lo obtenido, para mostrar (prueba de función).
    esperado: Optional[str] = None
    obtenido: Optional[str] = None
    detalles: List[str] = field(default_factory=list)

    @property
    def mensaje(self) -> Optional[str]:
        return self.prueba.datos["mensajes"].get("bien" if self.veredicto == "ok" else "mal")

    def a_dict(self) -> dict:
        p = self.prueba
        d = {"nombre": p.nombre, "tipo": p.datos["tipo"], "oculto": p.oculta, "verificacion": False, "opaca": p.opaca,
             "veredicto": self.veredicto, "error": self.corrida.error, "linea": self.corrida.linea, "mensaje": self.mensaje}
        if not (p.opaca or p.oculta):
            if p.funcion:
                d.update(entrada=llamada_texto(p), esperada=self.esperado or "", obtenida=self.obtenido or "")
                if "salida" in p.datos:
                    d.update(salida_esperada=p.datos["salida"], salida_obtenida=self.corrida.impresa or "")
            else:
                d.update(entrada=p.datos["entrada"], esperada=p.datos["salida"], obtenida=self.corrida.salida)
        return d


def llamada_texto(p: Prueba) -> str:
    """La llamada como se escribiría en Python: `dividir(7, 2)`."""
    d = p.datos
    if "argumentos_py" in d:
        a = d["argumentos_py"].strip()
        args = a[1:-1].strip().rstrip(",") if a.startswith("(") and a.endswith(")") else a
    else:
        args = ", ".join(repr(x) for x in d.get("argumentos", []))
    try:
        nombrados = desde_literal(d["nombrados_py"]) if "nombrados_py" in d else d.get("nombrados", {})
    except (ValueError, SyntaxError):
        nombrados = {}
    kw = ", ".join(f"{k}={v!r}" for k, v in nombrados.items()) if isinstance(nombrados, dict) else ""
    return f"{d['funcion']}({', '.join(x for x in (args, kw) if x)})"


def _esperado(d: Dict[str, Any]) -> Any:
    if "resultado" in d:
        return desde_yaml(d["resultado"])
    return desde_literal(d["resultado_py"])


def correr(programa: str, p: Prueba, tiempo: float = TIEMPO) -> ResultadoPrueba:
    d = p.datos
    if not p.funcion:
        c = ejecutar(programa, d["entrada"], tiempo=tiempo)
        if c.veredicto != "ok":
            return ResultadoPrueba(p, c.veredicto, c)
        ok = huella(c.salida, d["comparar"]) == d["huella"] if "huella" in d else comparar(d["salida"], c.salida, d["comparar"])
        return ResultadoPrueba(p, "ok" if ok else "distinto", c)
    llamada: Dict[str, Any] = {k: d[k] for k in ("funcion", "argumentos", "argumentos_py", "nombrados", "nombrados_py") if k in d}
    c = ejecutar(programa, d["entrada"], tiempo=tiempo, llamada=llamada)
    if c.veredicto != "ok":
        return ResultadoPrueba(p, c.veredicto, c)
    obtenido = de_json(c.valor)
    r = ResultadoPrueba(p, "ok", c, obtenido=mostrar(obtenido))
    if "resultado" in d or "resultado_py" in d:
        try:
            esperado = _esperado(d)
        except (ValueError, SyntaxError, TypeError):
            c.error = "«resultado_py» no es un literal de Python válido (es un error de la prueba)"
            r.veredicto = "error"
            return r
        r.esperado = mostrar(esperado)
        if not iguales(esperado, obtenido):
            r.veredicto = "distinto"
    elif "huella" in d and (isinstance(obtenido, Otro) or huella_valor(obtenido) != d["huella"]):
        r.veredicto = "distinto"
    impresa = c.impresa or ""
    if "salida" in d and not comparar(d["salida"], impresa, d["comparar"]):
        r.veredicto = "distinto"
    if "huella_salida" in d and huella(impresa, d["comparar"]) != d["huella_salida"]:
        r.veredicto = "distinto"
    return r


def correr_todas(programa: str, pruebas: List[Prueba], ocultas: bool = False, tiempo: float = TIEMPO) -> List[ResultadoPrueba]:
    return [correr(programa, p, tiempo) for p in pruebas if ocultas or not p.oculta]
