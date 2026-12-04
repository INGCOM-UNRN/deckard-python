# deckard-python

Ejercicios Python para [deckard](https://github.com/INGCOM-UNRN/deckard). Cumple para Python el papel que tiene [deckard-java](https://github.com/INGCOM-UNRN/deckard-java) para Java: deckard cura el banco y delega acá lo técnico del lenguaje. El análisis estático es de `ripley-py`, y la corrección, de dredd.

**Estado:** especificado, sin implementar. Ver [docs/especificacion.md](docs/especificacion.md).

| Pieza | Para qué |
| :- | :- |
| `deckard-python casos` | Corre la solución, o una entrega, contra los casos del ejercicio, aislada y con tope de tiempo y memoria. Usa la misma semántica que «Probar casos» de [hijitus](https://github.com/INGCOM-UNRN/hijitus). |
| `deckard-python estilo` | `ruff check` con las reglas del apunte de ingreso (`D_estilo.md`) y las del ejercicio. |
| `deckard-python ejecutar` | Una corrida aislada que separa los mensajes de `input()` de la salida. dredd la usa al corregir. |
| `deckard-python practica` | Una práctica como proyecto `uv` con pytest, para cursadas que trabajan fuera del navegador. |
| plugin de pytest | Cada caso del banco se corre como una prueba de pytest. |

Lo usan:

- **deckard**: `verify`, `lint` y `export html` para `lenguaje: python`.
- **El banco** [enunciados-python](https://github.com/INGCOM-UNRN/enunciados-python), en CI.
- **dredd**, que corrige las entregas: usa el ejecutor y la comparación de casos de acá.
