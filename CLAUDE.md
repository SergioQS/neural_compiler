# Contexto del proyecto (para Claude Code)

Este repositorio es un fork de `sheneman/neural_compiler`, usado para el
proyecto final de Compiladores (UNAL) de Sergio Quiroga Sandoval y Pablo
Bueno: reproducir el artículo *The Neural Compiler* (arXiv:2605.22498) y
agregar un visualizador del AST. Lee `reproduccion/README.md` antes de empezar.

## Reglas

- No modificar el código original: `neural_compiler/`, `examples/`,
  `benchmarks/` y `tests/`. La única excepción es el archivo nuevo
  `neural_compiler/visualize.py` y sus pruebas.
- Todo el trabajo de reproducción va en `reproduccion/`. Los logs van en
  `reproduccion/logs/` con la plantilla `reproduccion/plantilla_log.md`, y las
  figuras en `reproduccion/figuras/`.
- Los scripts se corren desde la raíz con `PYTHONPATH=.`, porque
  `pip install -e .` falla con el `pyproject.toml` original.
- Los números de `resultados.md` salen de corridas hechas en el equipo de
  quien trabaja. Nunca se copian de los CSV del repositorio original ni del
  artículo como si fueran propios, y nunca se inventan.
- Al guardar figuras, usar `--save-fig reproduccion/figuras/<nombre>.png` para
  no sobrescribir archivos del repositorio original.
- Ramas: cada tarea sale de `reproduccion` en su propia rama y vuelve con un
  pull request hacia `reproduccion`.
- Mensajes de commit en español e imperativo (por ejemplo «Agrega log de
  Lotka-Volterra»).
- La persona que trabaja debe entender lo que se hace, porque lo explicará en
  un video: explicar cada paso y cada resultado, no solo ejecutarlo.
