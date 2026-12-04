# deckard-python: especificación

- **Estado:** propuesta, sin implementar.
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
| Corrección | `exercise rubric --eval-results`: la planilla para Moodle. | `corregir`: casos ocultos, estilo y devolución. | Arma el zip de la guía para la tarea del campus. Con la parte remota, también las entregas y las devoluciones. |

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
    ├── ocultos/        # solo para corregir: no se publican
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

Los casos de `tests/ocultos/` no van nunca al sitio.

### 3.2 Comparación

- **Los mensajes de `input()` no cuentan.** En el ingreso se escribe `n = int(input("Número: "))`, y comparar esos mensajes rechazaría soluciones correctas.
  - Los dos ejecutores reemplazan `input` y guardan el mensaje aparte. hijitus ya lo hace: lo muestra en la consola, pero no lo manda a la salida.
- **`lineas`**: compara línea por línea, ignora los espacios al final de cada línea y las líneas en blanco del final.
- **`exacto`**: compara byte a byte.
- **`numeros`**: compara con tolerancia relativa de 1e-9 los elementos que se leen como `float`, y los demás como `lineas`.
- **El veredicto de cada caso** es uno de: `ok`, `distinto`, `error` (con la excepción), `tiempo` o `entrada` (pidió más líneas de las que había).

### 3.3 Conformidad

`tests/conformidad/` tiene casos con su veredicto esperado. Los corre `deckard-python` con CPython, y hijitus los corre en su suite e2e con Pyodide.

Si los dos ejecutores no coinciden, es un error. Es lo que evita que algo pase en el navegador y falle al corregir.

## 4. Comandos

```bash
deckard-python casos <ejercicio> [--programa archivo.py] [--ocultos] [--json]
deckard-python estilo <archivo.py> [--ejercicio <dir>] [--json]
deckard-python corregir --desde-zip <carpeta de entregas> --guia <guía> [--salida eval/]   # zips bajados de la tarea de Moodle
deckard-python corregir --remoto --curso <id> [--guia <guía>] [--desde <fecha>]            # plan: Supabase
deckard-python practica nueva <dir> --guia <guía>   # proyecto uv + pytest (cursadas sin navegador)
```

- **`--json`** sigue el formato del ecosistema: `schema_version`, `ok`, `error` y los resultados.
- **`corregir --desde-zip`** lee los zips que genera hijitus en «Entregar la guía» (`hijitus/docs/banco-ejercicios.md` §6). Usa `entrega.json` y los `<id>.py`, y verifica el `sha256` de cada archivo contra su cabecera.
- **`corregir`** escribe `eval/<alumno>/<ejercicio>/auditoria.json` y `hallazgos.json`, con la forma que ya lee `deckard exercise rubric --eval-results`. Así la planilla para Moodle sale sin cambios en deckard.
- **El plugin de pytest** (`pytest11`) convierte cada `tests/NN.in`/`.out` en una prueba.

## 5. Aislamiento

`casos` y `corregir` corren código que no es de la cátedra:

- **Un proceso por caso**, con `python -I -S`, un directorio temporal vacío, entorno mínimo y sin red.
- **Topes:** 5 s de CPU y 256 MB, con `resource` en Linux. Sin Linux, `bwrap` o un contenedor.
- **La entrega se trata como texto.** Nunca se importa en el proceso de `deckard-python`.

## 6. Fases

1. **Piloto:** `casos`, con la semántica de §3, y la conformidad compartida con hijitus. Con eso deckard ya puede verificar el banco.
2. **Revisión de estilo:** `estilo`, con las reglas de `D_estilo.md` llevadas a ruff.
3. **Corrección:** `corregir --desde-zip`. `--remoto`, contra Supabase, queda para la parte remota (`hijitus/docs/banco-ejercicios.md` §8) (`hijitus/docs/banco-ejercicios.md` §6).
4. **Fuera del navegador:** `practica` y el plugin de pytest.
