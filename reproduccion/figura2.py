"""Reproducción de la Figura 2 del artículo: el compilador paso a paso.

La Figura 2 sigue la expresión (* (+ x 1) (- y 2)) por todas las fases:
AST, ANF, grafo de cómputo y secuencia de instrucciones del DirectModule.
Este script recorre las mismas fases con el visualizador
(neural_compiler/visualize.py), imprime cada una, guarda los dibujos en
reproduccion/figuras/figura2/ y comprueba que coinciden con la figura.

Uso (desde la raíz del repositorio):
    PYTHONPATH=. python reproduccion/figura2.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

from neural_compiler.visualize import anf_source, to_text, trace, write_pipeline

FUENTE = "(* (+ x 1) (- y 2))"
ENTRADAS = {"x": 4.0, "y": 7.0}
SALIDA = Path("reproduccion/figuras/figura2")

# Lo que muestra la Figura 2 del artículo. El artículo llama __t0 y __t1 a
# los temporales; el código genera __arg0 y __arg1 (diferencia anotada en
# resultados.md), así que aquí se usan los nombres del código.
ANF_ESPERADO = (
    "let __arg0 = (+ x 1) in\n"
    "let __arg1 = (- y 2) in\n"
    "(* __arg0 __arg1)"
)
INSTRUCCIONES_ESPERADAS = [
    "slot[0] = x",
    "slot[1] = y",
    "slot[2] = 1",
    "slot[3] = slot[0] + slot[2]",
    "slot[4] = 2",
    "slot[5] = slot[1] - slot[4]",
    "slot[6] = slot[3] * slot[5]",
]


def titulo(texto: str) -> None:
    print("\n" + texto + "\n" + "=" * len(texto))


def main() -> None:
    t = trace(FUENTE, ENTRADAS)

    titulo("Fuente")
    print(FUENTE, " con ", ENTRADAS)

    titulo("1. AST")
    print(to_text(t.ast_diagram), end="")

    titulo("2. ANF")
    print(anf_source(t.anf))

    titulo("3. Grafo de cómputo (con el valor de cada nodo)")
    print(to_text(t.graph_diagram), end="")

    titulo("4. Instrucciones del DirectModule")
    print(t.instruction_listing, end="")

    # Comprobaciones contra la Figura 2.
    titulo("Comprobación contra la Figura 2")
    anf_ok = anf_source(t.anf) == ANF_ESPERADO
    instrucciones = [l.split(";")[0].rstrip()
                     for l in t.instruction_listing.splitlines()[1:]]
    inst_ok = instrucciones == INSTRUCCIONES_ESPERADAS
    nodos = len(t.graph.nodes)
    grafo_ok = nodos == 7  # 2 entradas, 2 constantes, 3 operaciones
    salida_ok = float(t.output) == (4 + 1) * (7 - 2)
    for nombre, ok in [
        ("ANF con dos temporales y una operación por let", anf_ok),
        ("Grafo con 7 nodos (2 entradas, 2 constantes, 3 operaciones)", grafo_ok),
        ("Secuencia de 7 instrucciones sobre slots", inst_ok),
        ("Resultado (4 + 1) * (7 - 2) = 25", salida_ok),
    ]:
        print(("OK    " if ok else "FALLA ") + nombre)

    formatos = ["txt", "dot"] + (["svg", "png"] if shutil.which("dot") else [])
    rutas = write_pipeline(FUENTE, SALIDA, ENTRADAS, formatos)
    print(f"\nDibujos guardados en {SALIDA}/ ({len(rutas)} archivos)")

    if not (anf_ok and inst_ok and grafo_ok and salida_ok):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
