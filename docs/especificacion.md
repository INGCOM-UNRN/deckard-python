# deckard-python: especificación

- **Estado:** fase 1 implementada (`casos`, `ejecutar`, la comparación y `tests/conformidad/casos.json`), más `pruebas.yaml` (§3.5).
- **Ámbito:**
  - `deckard`: `lenguaje: python` en el núcleo, como se hizo con Java.
  - `deckard-python`: este proyecto.
  - `hijitus`: «Probar casos» y entregas.
  - El banco `enunciados-python`.
- **Visión general:** `hijitus/docs/banco-ejercicios.md`, con el recorrido completo: banco, sitio, entorno de trabajo, cuentas y entregas.

## 1. Reparto de responsabilidades

| | deckard (núcleo) | deckard-python | hijitus |
| :- | :- | :- | :- |
| Modelo | `lenguaje: python` en `LENGUAJES` (`.py`, lexer `python`, toolchain `python`). Carga `solucion.py`, `starter.py` y `tests/`. | — | — |
| Verificación | `verify` y `lint` llaman a `deckard-python … --json`. | Corre los casos y revisa el estilo. | «Probar casos» con los casos públicos. |
| Sitio | `.hijitus.md`, la ficha con los casos públicos y los botones «Abrir en hijitus» y «Ver en el repositorio». Los `.ripkg` se omiten. | — | Abre la consigna y el código inicial. |
| Diagramas | `exercise diagramas-dibu`: los SVG versionados de `flowchart` y `trace_table`. | — | Los muestra como imágenes. |
| Corrección | — (la hace **dredd**: ingesta de Moodle, `AdaptadorPython`, `ripley-py`, `moodle paquete`) | El ejecutor de casos que usa dredd (§4.1), para que la corrección compare igual que el banco y que hijitus. | Arma el zip de la guía para la tarea del campus. |

Es el mismo criterio que con Java: deckard no ejecuta código por su cuenta (AGENTS.md de deckard).

## 2. Un ejercicio Python en el banco

```
banco/condicionales/par-o-impar/
├── ejercicio.yaml
├── enunciado.md
├── starter.py          # opcional
├── solucion.py
├── diagramas/          # dibu-<hash>.svg versionados
└── tests/
    ├── 01.in  01.out   # casos de E/S públicos
    ├── verificacion/   # se publican sin la salida: el alumno ve si pasa (§3.4)
    ├── ocultos/        # solo los usa dredd al corregir: no se publican
    ├── pruebas.yaml    # opcional: E/S y funciones, opacas, ocultas y con mensajes (§3.5)
    └── test_funciones.py  # opcional: pruebas de funciones (pytest)
```

Campos nuevos o que cambian de sentido en `ejercicio.yaml`:

| Campo | Valores | Para qué |
| :- | :- | :- |
| `lenguaje` | `python` | Si falta, se infiere de `solucion.py`. |
| `familia` | `programacion`, `parsons`, `depuracion`, `escritorio`, `pseudocodigo`, `ia` | Zona del gimnasio (`hijitus/docs/banco-ejercicios.md` §2). |
| `hijitus` | `true` (por omisión) o `false` | Si el sitio muestra «Abrir en hijitus». `pseudocodigo` e `ia` llevan `false`. |
| `comparar` | `exacto`, `lineas` (por omisión), `numeros` | Cómo se compara la salida (§3.2). |
| `estilo` | lista de reglas del apunte (`0x0001h`…) | Las que `estilo` exige además de las comunes. |

## 3. Casos: una sola semántica para el banco, la corrección y hijitus

### 3.1 La ficha

`consignas/<tema>/<id>.json` gana un campo `casos`. Lo leen hijitus y `deckard-python`:

```json
{
  "formato": 2,
  "id": "par-o-impar",
  "comparar": "lineas",
  "casos": [
    {"nombre": "01", "entrada": "4\n", "salida": "par\n"},
    {"nombre": "02", "entrada": "-3\n", "salida": "impar\n"}
  ]
}
```

Los casos de `tests/verificacion/` van en `verificacion` sin la salida (§3.4). Los de `tests/ocultos/` no van nunca al sitio.

### 3.2 Comparación

- **Los mensajes de `input()` no cuentan.** En el ingreso se escribe `n = int(input("Número: "))`, y comparar esos mensajes rechazaría soluciones correctas.
  - Los dos ejecutores reemplazan `input` y guardan el mensaje aparte. hijitus ya lo hace: lo muestra en la consola, pero no lo manda a la salida.
- **`lineas`**: compara línea por línea, ignora los espacios al final de cada línea y las líneas en blanco del final.
- **`exacto`**: compara byte a byte.
- **`numeros`**: compara con tolerancia relativa de 1e-9 los elementos que se leen como `float`, y los demás como `lineas`.
- **El veredicto de cada caso** es uno de: `ok`, `distinto`, `error` (con la excepción), `tiempo` o `entrada` (pidió más líneas de las que había).

### 3.3 Conformidad

`tests/conformidad/casos.json` tiene casos (programa, entrada, salida esperada, modo) con su veredicto esperado. Los corre `deckard-python` con CPython, y hijitus los corre en su suite e2e con Pyodide.

Si los dos ejecutores no coinciden, es un error. Es lo que evita que algo pase en el navegador y falle al corregir.


### 3.4 Casos de verificación

Un caso de verificación le dice al alumno si su programa pasa, sin mostrarle la salida esperada.
Sirven para que no ajuste el programa a lo que ve: por ejemplo, un borde que la consigna no
detalla.

- **En la ficha** van en `verificacion`, con la entrada en base64 y la huella de la salida:

  ```json
  "verificacion": [
    {"nombre": "borde", "entrada_b64": "MAo=", "huella": "9f2c…"}
  ]
  ```

- **La huella** es `huella(salida, comparar)` de `comparar.py`: el sha256 de
  `"hijitus-verificacion\0<modo>\0<salida normalizada>"`.
  - `exacto`: la salida tal cual.
  - `lineas`: las líneas de `lineas()`, unidas con `\n`.
  - `numeros`: además, cada elemento que se lee como número se escribe con 9 cifras
    significativas (`7` y `7.0` dan `7e0`). Es una aproximación de la tolerancia: dos números
    a ambos lados de un límite de redondeo dan huellas distintas.
- **No es secreto.** La entrada está en la página, y una salida corta se adivina probando huellas.
  Lo que se protege de verdad va en `tests/ocultos/`.
- **La conformidad** (`tests/conformidad/casos.json`) trae la huella de la salida esperada de
  cada caso, y hijitus la recalcula.

### 3.5 Pruebas en YAML (`pruebas.yaml`)

Un archivo opcional describe pruebas de entrada y salida y pruebas de funciones, con mensajes
para el alumno. Es el mismo formato en un ejercicio del banco (`tests/pruebas.yaml`) y en un
proyecto de hijitus (el editor del panel Pruebas). Lo leen `deckard-python`, deckard (para la
ficha) y hijitus. Ninguno lo exige: un ejercicio sin `pruebas.yaml` sigue con sus `tests/*.in`.

```yaml
formato: 1
comparar: lineas              # para las pruebas de E/S; por omisión, el del ejercicio
mensajes:                     # por omisión, para todas las pruebas
  bien: ¡Bien!
  mal: Revisá la consigna y volvé a probar.
pruebas:
  - nombre: suma de dos positivos
    entrada: "2\n3\n"
    salida: "5\n"
  - nombre: con el cero
    entrada: "0\n0\n"
    salida: "0\n"
    opaca: true               # el alumno ve si pasa, no los valores
    mensajes:
      mal: ¿Qué pasa si los dos números son cero?
  - nombre: es_par con un par
    funcion: es_par
    argumentos: [4]
    resultado: true
  - funcion: dividir
    argumentos_py: "(7, 2)"   # un literal de Python: tuplas, conjuntos, claves no textuales
    resultado_py: "(3, 1)"
  - funcion: es_par
    argumentos: [7]
    huella: 5d1f…             # opaca sin el valor (ver «Huellas»)
  - nombre: la del parcial
    entrada: "10\n"
    salida: "55\n"
    oculta: true              # solo la corrección: no se publica ni se muestra
```

**El archivo:**

| Campo | Valor | Por omisión |
| :- | :- | :- |
| `formato` | `1` | obligatorio |
| `comparar` | `exacto`, `lineas` o `numeros` (§3.2), para las pruebas de E/S | el `comparar` del ejercicio, o `lineas` |
| `mensajes` | `bien` y `mal`, textos | sin mensaje |
| `pruebas` | la lista | obligatorio (puede ser vacía) |

**Cada prueba.** Es de E/S si no tiene `funcion`, y de función si la tiene.

| Campo | Para qué |
| :- | :- |
| `nombre` | Lo que ve el alumno. Por omisión, `prueba N` (N desde 1, en el orden del archivo). |
| `entrada` / `entrada_b64` | La entrada, una línea por `input()`, en texto o en base64. En una prueba de función, la que lee el programa al cargarse o durante la llamada. Por omisión, vacía. |
| `salida` | E/S: la salida esperada, sin los mensajes de `input()`. Función: lo que imprime la llamada (opcional). |
| `funcion` | El nombre de la función a llamar (un identificador). |
| `argumentos` / `argumentos_py` | Los argumentos posicionales: una lista YAML o un literal de Python que da una tupla (o un solo valor, que es un argumento). Por omisión, ninguno. |
| `nombrados` / `nombrados_py` | Argumentos por nombre: un mapa YAML de nombre a valor, o un literal de Python que da un diccionario. |
| `resultado` / `resultado_py` | Lo que tiene que devolver: un valor YAML o un literal de Python. |
| `huella` | En lugar de `salida` (E/S) o de `resultado` (función): la prueba es opaca sin el valor. |
| `huella_salida` | En una prueba de función, en lugar de `salida`. |
| `comparar` | El modo de esta prueba de E/S, si no es el del archivo. |
| `opaca` | `true`: el alumno ve si pasa y el tipo de error, pero no la entrada, los argumentos ni los valores. |
| `oculta` | `true`: solo la usa la corrección (`casos --ocultos`). El sitio y hijitus no la ven. |
| `mensajes` | `bien` y `mal` de esta prueba, que reemplazan los del archivo. |

- **Un campo desconocido es un error**, igual que un tipo equivocado o una prueba de función sin
  `resultado`, `resultado_py`, `huella` ni `salida`. Un archivo inválido no se usa a medias: se
  informa el error con el número de prueba.
- **El YAML es 1.1**, como lo lee PyYAML (`safe_load`): `yes` es `true` y `1e3`, sin punto, es un
  texto. hijitus lo lee igual, y la conformidad trae esos casos.
- **Los valores YAML** se leen como en JSON (`null`, booleanos, números, textos, listas y mapas
  con claves de texto). Una fecha es un error. Lo demás va con `_py`, que se lee con
  `ast.literal_eval` al correr la prueba, no al validarla.
- **Una prueba con `huella`** es opaca aunque no diga `opaca: true`.
- **Los mensajes** son texto plano: hijitus los muestra con `textContent`, nunca como HTML.

**Cómo corre una prueba de función:**

- El programa se carga con `__name__ == "programa"`: lo que está bajo
  `if __name__ == "__main__":` no corre, y el resto del nivel superior sí, con `entrada` como
  entrada.
- Después se llama `funcion(*argumentos, **nombrados)`, capturando lo que imprime.
- **Veredictos:** los de §3.2. `error` también cuando la función no existe o no se puede llamar.
- El tope de tiempo cubre la carga y la llamada.

**Comparación de valores** (`funciones.py`, que hijitus y deckard copian):

- El valor que devuelve el alumno se convierte primero a los tipos básicos (`a_json` y
  `de_json`): una subclase de `int` con un `__eq__` propio no puede pasar por igual.
- Las reglas de igualdad:
  - Un `bool` es igual solo a otro `bool`.
  - Los números (`int` y `float`) se comparan con tolerancia relativa de 1e-9 y absoluta de
    1e-12, como en `numeros`. `nan` es igual a `nan`.
  - Los textos se comparan exactos.
  - Una lista es igual solo a otra lista, y una tupla solo a otra tupla, elemento por elemento.
  - Los diccionarios tienen que tener las mismas claves, y valores iguales.
  - Los conjuntos se comparan exactos.
  - `None` es igual solo a `None`.
  - Cualquier otro tipo no es igual a nada.

**Huellas:**

- **E/S:** la de §3.4, con el modo de la prueba.
- **Función:** el sha256 de `"hijitus-funcion\0" + canon(valor)`.
  - `canon` escribe cada número con 9 cifras significativas, como `numeros` en §3.4.
  - Ordena los conjuntos y las claves de los diccionarios.
  - Usa `repr` para los textos.
- `deckard-python pruebas <archivo.yaml> --publicar` reemplaza los valores de las pruebas
  opacas por su huella, para entregar un `pruebas.yaml` sin las respuestas.

**La forma normalizada.** `pruebas.cargar` devuelve cada prueba con todos sus campos resueltos:

- `nombre`, `tipo` (`es` o `funcion`), `entrada`, `comparar`, `opaca`, `oculta`, y `mensajes`
  (los del archivo con los de la prueba encima).
- Los demás campos, como en el archivo.

**La ficha.** El sitio publica las pruebas en `pruebas` (§3.1), en la forma normalizada
(`pruebas.publicar`):

- **Lo que va:** las públicas, con sus valores, y las opacas, con `huella` o `huella_salida` en
  lugar de los valores y `entrada_b64` en lugar de `entrada`.
- **Los valores de las funciones** (`argumentos`, `nombrados` y `resultado`) viajan como literales
  de Python (`_py`). En JSON, `2.0` llegaría como `2`. Un valor que `ast.literal_eval` no lee
  igual (`nan`, `inf`) queda en YAML.
- **Lo que no va:** las ocultas.

**Conformidad:** `tests/conformidad/pruebas.json` tiene cuatro grupos:

- `validacion`: archivos YAML con su forma normalizada, o `error: true`.
- `iguales`: pares de valores con el resultado de `iguales`.
- `huellas`: valores con su huella.
- `funciones`: programas con una prueba de función y su veredicto.

hijitus corre la validación en Node, y las funciones en Pyodide.

**Límite conocido:** la función corre en el mismo proceso que el código que la mide. Un programa
hecho para engañar al ejecutor puede lograrlo. Con la E/S no puede, porque solo cuenta lo que
imprime, pero el código de una entrega se revisa igual (`ripley-py`, la lectura del docente).

## 4. Comandos

```bash
deckard-python casos <ejercicio> [--programa archivo.py] [--ocultos] [--json]   # tests/*.in y tests/pruebas.yaml
deckard-python pruebas <pruebas.yaml> [--programa archivo.py] [--ocultos] [--publicar] [--json]
deckard-python estilo <archivo.py> [--ejercicio <dir>] [--json]
deckard-python ejecutar <programa.py> --entrada caso.in [--json]   # una corrida aislada: salida sin los mensajes de input()
deckard-python practica nueva <dir> --guia <guía>   # proyecto uv + pytest (cursadas sin navegador)
```

- **`--json`** sigue el formato del ecosistema: `schema_version`, `ok`, `error` y los resultados.
- **`casos`** sobre una solución es lo que llama `deckard verify`. Sobre una entrega, sirve para probar a mano.
- **El plugin de pytest** (`pytest11`) convierte cada `tests/NN.in`/`.out` en una prueba.

### 4.1 La corrección es de dredd

`deckard-python` no corrige. dredd ya ingiere las entregas de Moodle, corre Python en su sandbox (`AdaptadorPython`), analiza con `ripley-py` y lleva las notas al calificador de Moodle. Lo que pone `deckard-python` es la semántica de los casos:

- **Biblioteca `deckard_python.casos`:** `comparar(esperada, obtenida, modo)` y los veredictos de §3.2.
- **Ejecutor `deckard-python ejecutar`:** corre un programa con su entrada, reemplaza `input` y devuelve la salida sin los mensajes. dredd lo invoca dentro de su propio sandbox (`execute_sandboxed`), en lugar de `python programa.py`.
- **Lo que cambia en dredd:** está en `hijitus/docs/banco-ejercicios.md` §6.1.
  - `AdaptadorPython` usa el ejecutor y la comparación.
  - Una guía con varios `<id>.py` se corrige por ejercicio.
  - `entrega.json` aparece como evidencia en el informe.

## 5. Aislamiento

`casos` y `ejecutar` pueden correr código que no es de la cátedra. Cuando los llama dredd, el aislamiento es el de dredd (nostromo o bubblewrap); cuando se usan solos:

- **Un proceso por caso**, con `python -I -S`, un directorio temporal vacío, entorno mínimo y sin red.
- **Topes:** 5 s de CPU y 512 MB de memoria virtual (`RLIMIT_AS`), con `resource` en Linux. Algunos CPython reservan más de 256 MB solo para arrancar. Sin Linux, `bwrap` o un contenedor.
- **La entrega se trata como texto.** Nunca se importa en el proceso de `deckard-python`.

## 6. Fases

1. **Piloto:** `casos`, con la semántica de §3, y la conformidad compartida con hijitus. Con eso deckard ya puede verificar el banco.
2. **Revisión de estilo:** `estilo`, con las reglas de `D_estilo.md` llevadas a ruff.
3. **Corrección (en dredd):** `ejecutar` y la biblioteca de comparación; los cambios de dredd de `hijitus/docs/banco-ejercicios.md` §6.1.
4. **Fuera del navegador:** `practica` y el plugin de pytest.
