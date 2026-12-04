# El visualizador del compilador

Este es el aporte propio del proyecto: `neural_compiler/visualize.py` dibuja
cada forma intermedia por la que pasa un programa dentro del compilador. Sirve
para entender el compilador y para mostrarlo en el video.

## Qué dibuja

El compilador hace `parse → to_anf → optimize_tco → build_graph → DirectModule`
(ver `neural_compiler/compiler.py`). El visualizador repite exactamente esos
pasos en `trace()`, guarda cada resultado y dibuja cada uno:

| Etapa | Función del compilador | Función del visualizador | Forma |
| --- | --- | --- | --- |
| AST | `parse` | `ast_diagram` | árbol |
| ANF | `to_anf` | `anf_diagram`, `anf_source` | árbol y texto `let … in` |
| ANF tras TCO | `optimize_tco` | `anf_diagram`, `anf_source` | árbol y texto |
| Grafo | `build_graph` | `graph_diagram`, `graph_values` | DAG con valores |
| Instrucciones | `DirectModule` | `instruction_listing` | listado de slots |

## Cómo está organizado el código

El archivo tiene cinco partes, en este orden:

1. **Modelo intermedio** (`VizNode`, `VizEdge`, `VizCluster`, `Diagram`).
   Cada etapa se traduce primero a este modelo, que no sabe nada de
   Graphviz. Así los dibujantes (`to_text`, `to_dot`) son uno solo para
   todas las etapas.
2. **Una función por etapa** que recorre la estructura del compilador y
   llena un `Diagram`:
   - `ast_diagram` y `anf_diagram` recorren el árbol en preorden con una
     función recursiva `visit`, igual que `dump_with_types` del lab 3.
   - `graph_diagram` recorre los nodos del grafo en orden de id. Los
     cuerpos de ciclos (`graph.loops`) y las funciones recursivas
     (`graph.functions`) se dibujan como grupos aparte.
3. **Valores** (`graph_values`): ejecuta el flujo de instrucciones del propio
   `DirectModule` y guarda el valor de cada slot. Los valores son, por
   construcción, los mismos que calcula el módulo compilado.
4. **Dibujantes**: `to_text` (árbol con `├──` o listado), `to_dot` (código
   Graphviz) y `render` (llama al programa `dot` para hacer SVG, PNG o PDF).
5. **Tubería completa y línea de comandos**: `trace`, `write_pipeline` y
   `main`.

## Por qué es determinista

Determinista quiere decir que el mismo programa siempre produce exactamente
los mismos archivos. Hubo que cuidar cuatro cosas:

- **Identificadores**: los nodos se numeran en un recorrido fijo (`n0`, `n1`…
  en los árboles; `g0`, `g1`… en el grafo, con el id que les dio el
  compilador).
- **Nombres internos**: el compilador nombra algunos nodos con `id()` de
  Python, por ejemplo `__const_140289957884496`, que cambia en cada
  ejecución. Esos nombres nunca se muestran (`_stable_name`). Los temporales
  del ANF (`__arg0`, `__cond2`) sí son estables y sí se muestran.
- **Números**: siempre con 6 cifras significativas (`format_value`), con
  `-0` normalizado a `0`.
- **DOT**: los atributos se escriben en orden alfabético.

La prueba `test_output_is_deterministic` lo verifica para siete programas, y
`test_no_unstable_names_are_shown` verifica que no se filtre ningún nombre
con dirección de memoria.

## Decisiones de dibujo

- **Direcciones de las aristas**: en los árboles van de padre a hijo; en el
  grafo van del nodo que produce un valor al que lo usa, como en el artículo.
- **Nada ambiguo**: los argumentos de operaciones no conmutativas van
  numerados (en `(- y 2)` se ve cuál es el 1 y cuál el 2); las ramas de `if`
  dicen `test`, `then`, `else`; las entradas de `loop`, `recur` y `call`
  llevan el nombre del parámetro.
- **Mismos colores en todas las etapas**: entradas y variables en azul,
  constantes en gris, operaciones en amarillo, control en verde, `let` del
  ANF en rosado, llamadas en morado. La salida lleva doble borde.
- **Entradas automáticas**: `free_variables` encuentra las variables libres
  del programa para declararlas como entradas, así se puede dibujar el grafo
  aunque no se den valores.

## Hallazgo con el visualizador

El compilador calcula en float32. La ley de gravitación con valores reales en
unidades SI (`m1 = 5,97e24`, `m2 = 7,35e22`) se desborda: el nodo
`(* m1 m2)` ya vale `inf`, porque el máximo de float32 es cerca de 3,4e38.
Con el visualizador se ve exactamente en qué nodo ocurre. Por eso la demo usa
unidades normalizadas.

## Cómo usarlo

```bash
# Todas las etapas en texto
PYTHONPATH=. python -m neural_compiler.visualize "(* (+ x 1) (- y 2))" -i x=4 -i y=7

# Una sola etapa en DOT
PYTHONPATH=. python -m neural_compiler.visualize "(+ x 1)" --stage ast -f dot

# Todas las etapas en texto, DOT y SVG en una carpeta
PYTHONPATH=. python -m neural_compiler.visualize "(* (+ x 1) (- y 2))" -i x=4 -i y=7 \
    --output-dir salida -f txt,dot,svg

# Entradas vectoriales
PYTHONPATH=. python -m neural_compiler.visualize "(norm v)" -i v=[3,4,0]

# Siete programas de ejemplo
PYTHONPATH=. python examples/demo_visualize.py

# Pruebas
PYTHONPATH=. pytest tests/unit/test_visualize.py
```

Para SVG, PNG y PDF hace falta Graphviz (`brew install graphviz` en macOS).
Sin Graphviz funcionan el texto y el DOT.
