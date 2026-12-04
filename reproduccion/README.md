# Reproducción de *The Neural Compiler*

Proyecto final de Compiladores, Universidad Nacional de Colombia.
Sergio Quiroga Sandoval y Pablo Bueno.

Reproducimos el artículo *The Neural Compiler: Program-to-Network Translation
for Hybrid Scientific Machine Learning* (L. Sheneman, arXiv:2605.22498, 2026)
a partir de su código original (este repositorio es un fork de
[sheneman/neural_compiler](https://github.com/sheneman/neural_compiler),
licencia MIT). El aporte propio es un visualizador del AST.

## Entorno

Python 3.10 o superior.

```bash
git clone https://github.com/SergioQS/neural_compiler.git
cd neural_compiler
git checkout reproduccion
python3 -m venv .venv
source .venv/bin/activate
pip install torch numpy matplotlib pandas pytest torchdiffeq
```

`pip install -e .` **no funciona**: el `pyproject.toml` original declara un
backend de setuptools que no existe (`setuptools.backends._legacy`). Por eso
todos los scripts se corren desde la raíz del repositorio con `PYTHONPATH=.`:

```bash
PYTHONPATH=. python examples/ode_lotka_volterra.py --help
```

Comprobación del entorno:

```bash
pytest tests/
```

Debe dar **570 pruebas que pasan y 19 omitidas**.

Versiones con las que se verificó (2 de diciembre de 2026):

| Paquete | Versión |
| --- | --- |
| Python | 3.13 |
| torch | 2.15.0 |
| numpy | 2.5.5 |
| matplotlib | 3.11.2 |
| pandas | 3.1.2 |
| pytest | 9.2.0 |

## Organización

| Carpeta o archivo | Qué contiene |
| --- | --- |
| `reproduccion/resultados.md` | Nuestros números frente a los del artículo |
| `reproduccion/figura2.py` | La Figura 2 del artículo, fase por fase |
| `reproduccion/visualizador.md` | Cómo funciona el visualizador (`neural_compiler/visualize.py`) |
| `reproduccion/plantilla_log.md` | Plantilla para registrar cada corrida |
| `reproduccion/logs/` | Un log por corrida |
| `reproduccion/figuras/` | Figuras generadas por nosotros |
| `notas/` | Notas de estudio de cada fase del compilador |
| `video/` | Guion y material del video |

El código original (`neural_compiler/`, `examples/`, `benchmarks/`, `tests/`)
no se modifica. El aporte son archivos nuevos: `neural_compiler/visualize.py`,
`tests/unit/test_visualize.py` y `examples/demo_visualize.py`, más una sección
en el README principal.

## Ramas

- `main`: el código original.
- `reproduccion`: todo nuestro trabajo de reproducción. Cada tarea sale de aquí
  en su propia rama (`pablo/lotka-pendulo`, `pablo/benchmarks`,
  `pablo/diferencias`, `visualizador-ast`…) y vuelve con un pull request.

## Reparto

| Parte | Responsable |
| --- | --- |
| Entorno, recorrido del compilador, `figura2.py` | Sergio |
| Experimentos 3.1 (Feynman), 3.4 (calor), 3.5 (vectorial), 3.6 (composición) | Sergio |
| Visualizador del AST | Sergio |
| Experimentos 3.2 (Lotka-Volterra) y 3.3 (péndulo amortiguado) | Pablo |
| Costo computacional (sección 4) | Pablo |
| `diferencias.py`: diferencias entre el código y el artículo | Pablo |
