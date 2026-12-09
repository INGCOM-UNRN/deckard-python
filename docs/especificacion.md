# deckard-python: especificación

- **Estado:** fase 1 implementada (`casos`, `ejecutar`, la comparación y `tests/conformidad/casos.json`).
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

## 4. Comandos

```bash
deckard-python casos <ejercicio> [--programa archivo.py] [--ocultos] [--json]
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
