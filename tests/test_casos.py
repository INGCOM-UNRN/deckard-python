import json
from pathlib import Path

import pytest

from deckard_python.casos import cargar_casos, correr_caso, correr_casos, modo_del_ejercicio, Caso
from deckard_python.cli import main
from deckard_python.comparar import comparar, huella, lineas, normalizar
from deckard_python.ejecutor import ejecutar

CONFORMIDAD = json.loads((Path(__file__).parent / "conformidad" / "casos.json").read_text(encoding="utf-8"))["casos"]


@pytest.mark.parametrize("c", CONFORMIDAD, ids=[c["nombre"] for c in CONFORMIDAD])
def test_conformidad(c):
    tiempo = 1.0 if c["veredicto"] == "tiempo" else 5.0
    r = correr_caso(c["programa"], Caso(c["nombre"], c["entrada"], c["esperada"]), c["comparar"], tiempo)
    assert r.veredicto == c["veredicto"], r.corrida


def test_lineas():
    assert lineas("a  \nb\n\n\n") == ["a", "b"]
    assert lineas("a\r\nb") == ["a", "b"]
    assert comparar("1 2\n", "1.0 2.000000001\n", "numeros")
    assert not comparar("1 2\n", "1 2 3\n", "numeros")
    with pytest.raises(ValueError):
        comparar("", "", "otro")  # type: ignore[arg-type]


def test_ejecutor_separa_mensajes_y_marca_la_linea():
    c = ejecutar("x = input('X: ')\ny = input('Y: ')\nprint(int(x) // int(y))\n", "4\n0\n")
    assert c.veredicto == "error"
    assert c.mensajes == ["X: ", "Y: "]
    assert c.salida == ""
    assert c.linea == 3
    assert "ZeroDivisionError" in (c.error or "")


def test_ejecutor_no_hereda_el_directorio(tmp_path):
    c = ejecutar("import os\nprint(sorted(os.listdir('.')))\n")
    assert c.salida.strip() == "['programa.py']"


def _ejercicio(tmp_path: Path, solucion: str, casos: dict, yaml: str = "id: x\n") -> Path:
    d = tmp_path / "x"
    (d / "tests" / "ocultos").mkdir(parents=True)
    (d / "ejercicio.yaml").write_text(yaml)
    (d / "solucion.py").write_text(solucion)
    for nombre, (ent, sal) in casos.items():
        destino = d / "tests" / ("ocultos" if nombre.startswith("o") else "") / nombre
        if ent is not None:
            destino.with_suffix(".in").write_text(ent)
        destino.with_suffix(".out").write_text(sal)
    return d


def test_casos_de_un_ejercicio(tmp_path, capsys):
    d = _ejercicio(tmp_path, "n = int(input('n: '))\nprint(n % 2 == 0 and 'par' or 'impar')\n",
                   {"01_par": ("4\n", "par\n"), "02_impar": ("3\n", "impar\n"), "o1": ("6\n", "par\n")})
    assert [c.nombre for c in cargar_casos(d)] == ["01_par", "02_impar"]
    assert [c.nombre for c in cargar_casos(d, ocultos=True)] == ["01_par", "02_impar", "o1"]
    assert all(r.veredicto == "ok" for r in correr_casos(d, ocultos=True))
    assert main(["casos", str(d), "--json"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["schema_version"] == 1 and datos["ok"] and datos["total"] == 2
    # Una entrega que falla un caso.
    entrega = tmp_path / "entrega.py"
    entrega.write_text("input()\nprint('par')\n")
    assert main(["casos", str(d), "--programa", str(entrega), "--ocultos", "--json"]) == 1
    datos = json.loads(capsys.readouterr().out)
    assert [c["veredicto"] for c in datos["casos"]] == ["ok", "distinto", "ok"]
    assert "obtenida" not in datos["casos"][2]  # lo oculto no se muestra


def test_modo_del_ejercicio(tmp_path):
    d = _ejercicio(tmp_path, "print(0.1 + 0.2)\n", {"01": (None, "0.3\n")}, "id: x\ncomparar: numeros  # decimales\n")
    assert modo_del_ejercicio(d) == "numeros"
    assert correr_casos(d)[0].veredicto == "ok"
    (d / "ejercicio.yaml").write_text("comparar: aprox\n")
    with pytest.raises(ValueError):
        modo_del_ejercicio(d)


def test_sin_casos(tmp_path, capsys):
    d = _ejercicio(tmp_path, "print(1)\n", {})
    assert main(["casos", str(d)]) == 1
    assert "no tiene casos" in capsys.readouterr().out


def test_ejecutar_cli(tmp_path, capsys):
    p = tmp_path / "p.py"
    p.write_text("print(input('¿? ') * 2)\n")
    e = tmp_path / "e.in"
    e.write_text("ab\n")
    assert main(["ejecutar", str(p), "--entrada", str(e)]) == 0
    assert capsys.readouterr().out == "abab\n"


@pytest.mark.parametrize("c", CONFORMIDAD, ids=[c["nombre"] for c in CONFORMIDAD])
def test_conformidad_huella(c):
    assert huella(c["esperada"], c["comparar"]) == c["huella"]


HUELLAS = json.loads((Path(__file__).parent / "conformidad" / "casos.json").read_text(encoding="utf-8"))["huellas"]


@pytest.mark.parametrize("h", HUELLAS)
def test_huellas(h):
    assert normalizar(h["salida"], h["comparar"]) == h["normalizada"]
    assert huella(h["salida"], h["comparar"]) == h["huella"]


def test_numeros_cercanos_dan_la_misma_huella():
    assert huella("Promedio: 7\n", "numeros") == huella("Promedio: 7.0  \n\n", "numeros")
    assert huella("0.3\n", "numeros") == huella(f"{0.1 + 0.2}\n", "numeros")
    assert huella("3.1\n", "numeros") != huella("3.2\n", "numeros")


def test_verificacion(tmp_path):
    (tmp_path / "tests" / "verificacion").mkdir(parents=True)
    (tmp_path / "tests" / "01.in").write_text("1\n")
    (tmp_path / "tests" / "01.out").write_text("1\n")
    (tmp_path / "tests" / "verificacion" / "borde.in").write_text("0\n")
    (tmp_path / "tests" / "verificacion" / "borde.out").write_text("0\n")
    casos = cargar_casos(tmp_path)
    assert [(c.nombre, c.verificacion) for c in casos] == [("01", False), ("borde", True)]
    r = correr_caso("print(input())\n", casos[1]).a_dict()
    assert r["verificacion"] and r["veredicto"] == "ok" and "esperada" not in r
