# 3.6 Composición (Tabla 5, Figura 9)

- Comando: `PYTHONPATH=. python examples/compositional_generalization.py --save-fig reproduccion/figuras/compositional_generalization.png`
- Configuración: por defecto
- Fecha y hora: 2026-12-03T12:54:27-05:00
- Equipo: Linux 6.18.44-fc-v1157 x86_64, 2 CPU, 7 GB RAM (entorno en la nube usado por Claude para Sergio; solo CPU)
- Versiones: Python 3.13.18 | torch 2.15.0+cu132 | numpy 2.5.5
- Semilla: 42 (la del script)
- Tiempo total: 75 s
- Resultado del artículo: Compilado y a mano: MSE 0 en todas las cadenas, dentro y fuera del rango. Red neuronal: hasta 1,5e3 dentro del rango y 5,9e9 con 4× de extrapolación en las cadenas con cube.
- Comparación: Se reproduce: MSE exactamente 0 para el compilado en las 9 cadenas. Los errores de la red coinciden en orden de magnitud y los máximos son iguales (5,91e9 en extrapolación para las dos cadenas con cube). La cadena de profundidad 6, cuyo nombre sale mal impreso en el artículo, es negate → add_one → square → double → sin → add_one.

## Salida completa

```
Compositional Generalization Experiment
  Train range: [-2.0, 2.0]
  Neural: 32h × 2L, 5000 epochs

Compiling modules as frozen compiled modules...
  square: (* x x) → 2 nodes
  cube: (let ((x2 (* x x))) (* x x2)) → 3 nodes
  sin: (sin x) → 2 nodes
  exp: (exp x) → 2 nodes
  add_one: (+ x 1) → 3 nodes
  negate: (- 0 x) → 3 nodes
  double: (* 2 x) → 3 nodes
  sqrt_abs: (sqrt (+ (* x x) 0.01)) → 5 nodes

Training neural approximations...
  square: final MSE = 1.13e-05
  cube: final MSE = 1.03e-03
  sin: final MSE = 1.19e-04
  exp: final MSE = 4.18e-04
  add_one: final MSE = 9.84e-05
  negate: final MSE = 2.08e-06
  double: final MSE = 5.75e-05
  sqrt_abs: final MSE = 8.23e-04

Verifying compiled module exactness...
  square: max error = 0.00e+00
  cube: max error = 0.00e+00
  sin: max error = 0.00e+00
  exp: max error = 0.00e+00
  add_one: max error = 0.00e+00
  negate: max error = 0.00e+00
  double: max error = 0.00e+00
  sqrt_abs: max error = 0.00e+00

Evaluating composition chains...
================================================================================
  [2-stage] square -> add_one
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=8.79e-02, max=1.11e+00
    Neural/Compiled ratio: 8.8e+14x

  [2-stage] sin -> square
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=4.07e-04, max=9.44e-02
    Neural/Compiled ratio: 4.1e+12x

  [3-stage] square -> add_one -> cube
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=1.11e+03, max=1.14e+02
    Neural/Compiled ratio: 1.1e+19x

  [3-stage] exp -> negate -> add_one
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=1.23e+00, max=4.42e+00
    Neural/Compiled ratio: 1.2e+16x

  [4-stage] sin -> square -> add_one -> sqrt_abs
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=1.83e-03, max=8.78e-02
    Neural/Compiled ratio: 1.8e+13x

  [4-stage] square -> double -> sin -> add_one
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=4.50e-01, max=1.57e+00
    Neural/Compiled ratio: 4.5e+15x

  [5-stage] sin -> exp -> negate -> add_one -> square
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=1.06e-01, max=8.66e-01
    Neural/Compiled ratio: 1.1e+15x

  [5-stage] square -> add_one -> cube -> negate -> add_one
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=1.41e+03, max=1.22e+02
    Neural/Compiled ratio: 1.4e+19x

  [6-stage] negate -> add_one -> square -> double -> sin -> add_one
    Compiled:   MSE=0.00e+00, max=0.00e+00
    Hand-coded: MSE=0.00e+00, max=0.00e+00
    Neural:     MSE=4.32e-01, max=1.58e+00
    Neural/Compiled ratio: 4.3e+15x

================================================================================
COMPOSITIONAL GENERALIZATION — RESULTS SUMMARY
================================================================================
Chain                                              Depth   Compiled MSE     Neural MSE        Ratio
-----------------------------------------------------------------------------------------------
square -> add_one                                      2       0.00e+00       8.79e-02      8.8e+14
sin -> square                                          2       0.00e+00       4.07e-04      4.1e+12
square -> add_one -> cube                              3       0.00e+00       1.11e+03      1.1e+19
exp -> negate -> add_one                               3       0.00e+00       1.23e+00      1.2e+16
sin -> square -> add_one -> sqrt_abs                   4       0.00e+00       1.83e-03      1.8e+13
square -> double -> sin -> add_one                     4       0.00e+00       4.50e-01      4.5e+15
sin -> exp -> negate -> add_one -> square              5       0.00e+00       1.06e-01      1.1e+15
square -> add_one -> cube -> negate -> add_one         5       0.00e+00       1.41e+03      1.4e+19
negate -> add_one -> square -> double -> sin -> add_one     6       0.00e+00       4.32e-01      4.3e+15

EXTRAPOLATION (4×):
Chain                                              Depth   Compiled MSE     Neural MSE        Ratio
-----------------------------------------------------------------------------------------------
square -> add_one                                      2       0.00e+00       6.95e+02      7.0e+18
sin -> square                                          2       0.00e+00       1.44e-01      1.4e+15
square -> add_one -> cube                              3       0.00e+00       5.91e+09      5.9e+25
exp -> negate -> add_one                               3       0.00e+00       2.77e+05      2.8e+21
sin -> square -> add_one -> sqrt_abs                   4       0.00e+00       1.37e-01      1.4e+15
square -> double -> sin -> add_one                     4       0.00e+00       6.69e-01      6.7e+15
sin -> exp -> negate -> add_one -> square              5       0.00e+00       8.41e-01      8.4e+15
square -> add_one -> cube -> negate -> add_one         5       0.00e+00       5.91e+09      5.9e+25
negate -> add_one -> square -> double -> sin -> add_one     6       0.00e+00       6.81e-01      6.8e+15

ERROR GROWTH BY DEPTH:
  Depth 2: compiled_avg=0.00e+00, neural_avg=4.41e-02, extrap_compiled=0.00e+00, extrap_neural=3.48e+02
  Depth 3: compiled_avg=0.00e+00, neural_avg=5.57e+02, extrap_compiled=0.00e+00, extrap_neural=2.95e+09
  Depth 4: compiled_avg=0.00e+00, neural_avg=2.26e-01, extrap_compiled=0.00e+00, extrap_neural=4.03e-01
  Depth 5: compiled_avg=0.00e+00, neural_avg=7.04e+02, extrap_compiled=0.00e+00, extrap_neural=2.95e+09
  Depth 6: compiled_avg=0.00e+00, neural_avg=4.32e-01, extrap_compiled=0.00e+00, extrap_neural=6.81e-01

Plot data saved to reproduccion/figuras/compositional_generalization_data.pkl
  (re-run with --plot-only to regenerate figures without re-training)

Figure saved to reproduccion/figuras/compositional_generalization.png
```
