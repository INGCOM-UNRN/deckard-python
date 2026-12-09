"""pruebas.yaml (especificación §3.5): la conformidad compartida con hijitus y deckard, la
publicación y la integración con `casos`."""

import base64
import json
from pathlib import Path

import pytest
import yaml

from deckard_python.cli import main
from deckard_python.funciones import a_json, basico, de_json, huella_valor, iguales
from deckard_python.pruebas import ErrorPruebas, Prueba, correr, leer_yaml, normalizar, publicar

CONF = json.loads((Path(__file__).parent / "conformidad" / "pruebas.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("c", CONF["validacion"], ids=lambda c: c["nombre"])
def test_validacion(c):
    if c.get("error"):
        with pytest.raises(ErrorPruebas):
            normalizar(leer_yaml(c["yaml"]), c["comparar"])
    else:
        assert [p.datos for p in normalizar(leer_yaml(c["yaml"]), c["comparar"])] == c["pruebas"]


@pytest.mark.parametrize("c", CONF["iguales"], ids=lambda c: f"{c['a_py']} {c['b_py']}")
def test_iguales(c):
    a, b = eval(c["a_py"]), eval(c["b_py"])  # noqa: S307 - literales de la conformidad
    assert iguales(a, b) is c["iguales"]
    assert iguales(b, a) is c["iguales"]


@pytest.mark.parametrize("c", CONF["huellas"], ids=lambda c: c["valor_py"])
def test_huellas(c):
    assert huella_valor(eval(c["valor_py"])) == c["huella"]  # noqa: S307


@pytest.mark.parametrize("c", CONF["funciones"], ids=lambda c: c["nombre"])
def test_funciones(c):
    r = correr(c["programa"], Prueba(c["prueba"]))
    assert r.veredicto == c["veredicto"], r.corrida


def test_ida_y_vuelta_neutraliza_subclases():
    class Raro(int):
        def __eq__(self, o):
            return True

    v = basico([Raro(3), (1, {"a": {2}})])
    assert v == [3, (1, {"a": {2}})] and type(v[0]) is int
    assert de_json(a_json(object())).__class__.__name__ == "Otro"


def test_publicar_quita_ocultas_y_esconde_las_opacas():
    ps = normalizar(leer_yaml("""formato: 1
pruebas:
  - {entrada: "1\\n", salida: "2\\n"}
  - {entrada: "0\\n", salida: "0\\n", opaca: true}
  - {funcion: f, argumentos: [1], resultado_py: "(1, 2)", salida: "x\\n", opaca: true}
  - {entrada: "9\\n", salida: "9\\n", oculta: true}
"""))
    pub = publicar(ps)
    assert len(pub) == 3
    assert pub[0] == ps[0].datos
    assert "salida" not in pub[1] and "entrada" not in pub[1]
    assert base64.b64decode(pub[1]["entrada_b64"]) == b"0\n"
    assert "resultado_py" not in pub[2] and pub[2]["huella"] == huella_valor((1, 2))
    # Lo publicado vuelve a ser un pruebas.yaml válido, con las mismas pruebas.
    vuelta = normalizar({"formato": 1, "pruebas": [{k: v for k, v in p.items() if k not in ("tipo",)} for p in pub]})
    assert [p.opaca for p in vuelta] == [False, True, True]


def _ejercicio(tmp_path: Path) -> Path:
    ej = tmp_path / "par"
    (ej / "tests").mkdir(parents=True)
    (ej / "solucion.py").write_text("def es_par(n):\n    return n % 2 == 0\n\nif __name__ == '__main__':\n    print('par' if es_par(int(input('n: '))) else 'impar')\n")
    (ej / "tests" / "01.in").write_text("4\n")
    (ej / "tests" / "01.out").write_text("par\n")
    (ej / "tests" / "pruebas.yaml").write_text("""formato: 1
mensajes: {bien: "Bien", mal: "Mirá el resto de dividir por 2"}
pruebas:
  - {nombre: un impar, entrada: "7\\n", salida: "impar\\n"}
  - {nombre: función, funcion: es_par, argumentos: [10], resultado: true}
  - {nombre: borde, funcion: es_par, argumentos: [0], resultado: true, opaca: true}
  - {nombre: la oculta, funcion: es_par, argumentos: [-3], resultado: false, oculta: true}
""")
    return ej


def test_casos_incluye_pruebas_yaml(tmp_path, capsys):
    ej = _ejercicio(tmp_path)
    assert main(["casos", str(ej), "--json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert [(c["nombre"], c["veredicto"]) for c in d["casos"]] == [("01", "ok"), ("un impar", "ok"), ("función", "ok"), ("borde", "ok")]
    assert d["casos"][2]["entrada"] == "es_par(10)" and d["casos"][2]["esperada"] == "True" and d["casos"][2]["mensaje"] == "Bien"
    assert "entrada" not in d["casos"][3] and d["casos"][3]["opaca"] is True
    assert main(["casos", str(ej), "--ocultos", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["total"] == 5
    # Una entrega que falla: el mensaje de «mal».
    malo = tmp_path / "malo.py"
    malo.write_text("def es_par(n):\n    return n % 2 == 1\n")
    assert main(["casos", str(ej), "--programa", str(malo), "--json"]) == 1
    d = json.loads(capsys.readouterr().out)
    f = next(c for c in d["casos"] if c["nombre"] == "función")
    assert f["veredicto"] == "distinto" and f["mensaje"] == "Mirá el resto de dividir por 2" and f["obtenida"] == "False"


def test_casos_con_pruebas_yaml_invalido(tmp_path, capsys):
    ej = _ejercicio(tmp_path)
    (ej / "tests" / "pruebas.yaml").write_text("formato: 1\npruebas:\n  - salida: 5\n")
    assert main(["casos", str(ej), "--json"]) == 2
    assert "tests/pruebas.yaml: prueba 1" in json.loads(capsys.readouterr().out)["error"]


def test_cli_pruebas(tmp_path, capsys):
    ej = _ejercicio(tmp_path)
    archivo = ej / "tests" / "pruebas.yaml"
    assert main(["pruebas", str(archivo)]) == 0
    assert "4 pruebas válidas" in capsys.readouterr().out
    assert main(["pruebas", str(archivo), "--programa", str(ej / "solucion.py")]) == 0
    assert "3/3 casos bien" in capsys.readouterr().out
    assert main(["pruebas", str(archivo), "--publicar"]) == 0
    pub = yaml.safe_load(capsys.readouterr().out)
    assert len(pub["pruebas"]) == 3 and "huella" in pub["pruebas"][2]
    # El publicado se puede volver a cargar y corre igual.
    (tmp_path / "pub.yaml").write_text(yaml.safe_dump({"formato": 1, "pruebas": [{k: v for k, v in p.items() if k != "tipo"} for p in pub["pruebas"]]}, allow_unicode=True))
    assert main(["pruebas", str(tmp_path / "pub.yaml"), "--programa", str(ej / "solucion.py")]) == 0


def test_publicar_pasa_los_valores_a_literales():
    """En JSON, 2.0 llegaría como 2: la ficha lleva los valores de las funciones como literales."""
    [p] = normalizar(leer_yaml("formato: 1\npruebas:\n  - {funcion: f, argumentos: [2.0, [1]], nombrados: {b: 3.5}, resultado: 4.0}\n"))
    [pub] = publicar([p])
    assert pub["argumentos_py"] == "(2.0, [1])" and pub["nombrados_py"] == "{'b': 3.5}" and pub["resultado_py"] == "4.0"
    assert "argumentos" not in pub and "resultado" not in pub
    r = correr("def f(a, l, b=0):\n    return a * 2 if type(a) is float else 0\n", Prueba(pub))
    assert r.veredicto == "ok"
