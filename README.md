# deckard-python

Ejercicios Python para [deckard](https://github.com/INGCOM-UNRN/deckard). Cumple para Python el papel que tiene [deckard-java](https://github.com/INGCOM-UNRN/deckard-java) para Java: deckard cura el banco y delega acá lo técnico del lenguaje. El análisis estático es de `ripley-py`, y la corrección, de dredd.

**Estado:** fase 1 (`casos` y `ejecutar`, con la conformidad compartida con hijitus) y `pruebas.yaml`. `estilo`, `practica` y el plugin de pytest siguen especificados. Ver [docs/especificacion.md](docs/especificacion.md).

```bash
deckard-python casos banco/condicionales/par-o-impar            # la solución contra tests/
deckard-python casos <ejercicio> --programa entrega.py --ocultos --json
deckard-python ejecutar programa.py --entrada 01.in             # la salida, sin los mensajes de input()
deckard-python pruebas pruebas.yaml --programa entrega.py       # pruebas de E/S y de funciones (§3.5)
deckard-python pruebas pruebas.yaml --publicar                  # sin las ocultas y con las opacas como huellas
uv run --group dev pytest                                       # pruebas, con tests/conformidad/casos.json
```

| Pieza | Para qué |
| :- | :- |
| `deckard-python casos` | Corre la solución, o una entrega, contra los casos del ejercicio, aislada y con tope de tiempo y memoria. Usa la misma semántica que «Probar casos» de [hijitus](https://github.com/INGCOM-UNRN/hijitus). |
| `deckard-python estilo` | `ruff check` con las reglas del apunte de ingreso (`D_estilo.md`) y las del ejercicio. |
| `pruebas.yaml` | Opcional, en `tests/` de un ejercicio o en un proyecto de hijitus: pruebas de E/S y de funciones, opacas u ocultas, con un mensaje para cuando salen bien y otro para cuando salen mal (§3.5). `casos` las suma a las de `tests/*.in`. |
| `deckard-python ejecutar` | Una corrida aislada que separa los mensajes de `input()` de la salida. dredd la usa al corregir. |
| `deckard-python practica` | Una práctica como proyecto `uv` con pytest, para cursadas que trabajan fuera del navegador. |
| plugin de pytest | Cada caso del banco se corre como una prueba de pytest. |

Lo usan:

- **deckard**: `verify`, `lint` y `export html` para `lenguaje: python`.
- **El banco** [enunciados-python](https://github.com/INGCOM-UNRN/enunciados-python), en CI.
- **dredd**, que corrige las entregas: usa el ejecutor y la comparación de casos de acá.
