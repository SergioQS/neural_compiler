############################################################
#
# Neural Compiler: Compiling scheme into composable and
#                  differentiable neural network representations
#
# demo_visualize.py: Draw every compiler stage for a set of example programs
#
# Sergio Quiroga Sandoval
# Universidad Nacional de Colombia
#
############################################################

"""Draw every compiler stage for a set of example programs.

For each program, writes into ``<output-dir>/<name>/``:

  1_ast.*           the parsed expression
  2_anf.*           after A-normal form conversion
  3_anf_tco.*       after tail-call optimization
  4_graph.*         the compute graph, with the value of every node
  5_instructions.txt  the slot instructions run by DirectModule

Usage:
    PYTHONPATH=. python examples/demo_visualize.py
    PYTHONPATH=. python examples/demo_visualize.py --output-dir out --formats txt,dot
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from neural_compiler.visualize import trace, write_pipeline

# name -> (source, inputs, what it shows)
PROGRAMS: dict[str, tuple[str, dict, str]] = {
    "figure2": (
        "(* (+ x 1) (- y 2))",
        {"x": 4.0, "y": 7.0},
        "The running example of the paper (Figure 2).",
    ),
    "gravitation": (
        "(/ (* G (* m1 m2)) (pow r 2))",
        {"G": 1.0, "m1": 2.0, "m2": 3.0, "r": 2.0},
        "Newton's law of gravitation, in normalized units.",
    ),
    "conditional": (
        "(if (> x 0) (sqrt x) (- 0 x))",
        {"x": 9.0},
        "A conditional: both branches become graph nodes.",
    ),
    "let_binding": (
        "(let ((a (+ x 1)) (b (* x 2))) (* a b))",
        {"x": 3.0},
        "Named intermediate values.",
    ),
    "vectors": (
        "(norm (cross u (vec 0 0 1)))",
        {"u": [1.0, 2.0, 3.0]},
        "Vector operations on a 3D input.",
    ),
    "factorial_tco": (
        "(letrec ((fact (lambda (n acc) (if (= n 0) acc (fact (- n 1) (* acc n))))))"
        " (fact 5 1))",
        {},
        "Tail recursion: letrec in the ANF, loop after TCO.",
    ),
    "fibonacci": (
        "(letrec ((fib (lambda (n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))))"
        " (fib x))",
        {"x": 7.0},
        "General recursion: stays a recursive function.",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="examples/visualize_demo")
    parser.add_argument("--formats", default=None,
                        help="comma-separated: txt,dot,svg,png,pdf "
                             "(default: txt,dot,svg if Graphviz is installed, else txt,dot)")
    args = parser.parse_args()

    if args.formats:
        formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    else:
        formats = ["txt", "dot"] + (["svg"] if shutil.which("dot") else [])

    out = Path(args.output_dir)
    for name, (source, inputs, about) in PROGRAMS.items():
        t = trace(source, inputs)
        result = "" if t.output is None else f" = {float(t.output):.6g}"
        print(f"{name}: {about}")
        print(f"  {source}{result}")
        write_pipeline(source, out / name, inputs, formats)
    print(f"\nWrote {len(PROGRAMS)} programs to {out}/ ({', '.join(formats)})")


if __name__ == "__main__":
    main()
