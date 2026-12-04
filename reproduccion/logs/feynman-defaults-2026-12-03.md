# 3.1 Ecuaciones de Feynman (Tabla 1, Figura 3), configuración por defecto del script

- Comando: `PYTHONPATH=. python examples/feynman_coefficient_learning.py --save-fig reproduccion/figuras/feynman_coefficient_learning_defaults.png`
- Configuración: por defecto (5.000 épocas, 1 % de ruido)
- Fecha y hora: 2026-12-03T12:58:17-05:00
- Equipo: Linux 6.18.44-fc-v1157 x86_64, 2 CPU, 7 GB RAM (entorno en la nube usado por Claude para Sergio; solo CPU)
- Versiones: Python 3.13.18 | torch 2.15.0+cu132 | numpy 2.5.5
- Semilla: 42 (la del script)
- Tiempo total: 223 s
- Resultado del artículo: Igual que arriba: 13 de 15 con error < 1 %, Coulomb 0,804 %, Lorentz 19,8 %, oscilador > 95 %; mejora mediana 4.463× y 1,43e8×.
- Comparación: SÍ se reproduce: 13 de 15 con error < 1 % (Coulomb 0,78 %, Lorentz 19,7 %, oscilador falla), mejora mediana 5.100× dentro del rango y 1,34e8× en extrapolación. Conclusión: la Tabla 1 corresponde a la configuración por defecto del código, no a la de 3.000 épocas y 2 % de ruido que dice el texto.

## Salida completa

```
Feynman Equation Coefficient Learning
  Equations: 15
  Epochs: 5000, Batch: 1024, LR: 0.003
  Noise: 1%, Seed: 42

[1/15] Planck E=hf: E = h * f
  Scheme: (* h f)
  Constants: {'h': 6.626}
  Hybrid:     1 params, MSE=5.37e-06 (in), 3.68e-05 (5x)
  Hand-coded: 1 params, MSE=5.37e-06 (in), 3.68e-05 (5x)
  MLP:        12673 params, MSE=1.68e-02 (in), 2.32e+03 (5x)
  Improvement vs MLP: 3132.9x (in-dist), 63137490.6x (5x)
  Learned (compiled):   {'h': 6.625601291656494}
  Learned (hand-coded): {'h': 6.625601291656494}
  Time: 13.8s

[2/15] Hooke F=-kx: F = -k * x
  Scheme: (* neg_k x)
  Constants: {'neg_k': -2.5}
  Hybrid:     1 params, MSE=1.05e-09 (in), 2.61e-08 (5x)
  Hand-coded: 1 params, MSE=1.05e-09 (in), 2.61e-08 (5x)
  MLP:        12673 params, MSE=1.08e-04 (in), 4.20e-02 (5x)
  Improvement vs MLP: 103612.5x (in-dist), 1607076.5x (5x)
  Learned (compiled):   {'neg_k': -2.49998140335083}
  Learned (hand-coded): {'neg_k': -2.49998140335083}
  Time: 12.5s

[3/15] Kinetic energy: KE = alpha * m * v^2
  Scheme: (* alpha (* m (pow v 2)))
  Constants: {'alpha': 0.5}
  Hybrid:     1 params, MSE=1.12e-06 (in), 3.83e-03 (5x)
  Hand-coded: 1 params, MSE=1.12e-06 (in), 3.83e-03 (5x)
  MLP:        12737 params, MSE=2.49e-04 (in), 9.18e+04 (5x)
  Improvement vs MLP: 221.5x (in-dist), 23994857.9x (5x)
  Learned (compiled):   {'alpha': 0.5000854134559631}
  Learned (hand-coded): {'alpha': 0.5000854134559631}
  Time: 15.3s

[4/15] Ideal gas P=nkT/V: P = n * kB * T / V
  Scheme: (/ (* n (* kB T)) V)
  Constants: {'kB': 1.381}
  Hybrid:     1 params, MSE=2.62e-06 (in), 2.18e-03 (5x)
  Hand-coded: 1 params, MSE=2.62e-06 (in), 2.18e-03 (5x)
  MLP:        12801 params, MSE=1.34e-02 (in), 4.68e+05 (5x)
  Improvement vs MLP: 5099.8x (in-dist), 215025859.9x (5x)
  Learned (compiled):   {'kB': 1.3811358213424683}
  Learned (hand-coded): {'kB': 1.3811358213424683}
  Time: 14.1s

[5/15] Gravity F=Gmm/r^2: F = G * m1 * m2 / r^2
  Scheme: (/ (* G (* m1 m2)) (pow r 2))
  Constants: {'G': 6.674}
  Hybrid:     1 params, MSE=2.30e-05 (in), 1.12e+02 (5x)
  Hand-coded: 1 params, MSE=2.30e-05 (in), 1.12e+02 (5x)
  MLP:        12801 params, MSE=1.28e-01 (in), 1.13e+10 (5x)
  Improvement vs MLP: 5564.9x (in-dist), 100762462.6x (5x)
  Learned (compiled):   {'G': 6.67333459854126}
  Learned (hand-coded): {'G': 6.67333459854126}
  Time: 14.3s

[6/15] Coulomb F=kqq/r^2: F = ke * q1 * q2 / r^2
  Scheme: (/ (* ke (* q1 q2)) (pow r 2))
  Constants: {'ke': 8.988}
  Hybrid:     1 params, MSE=2.54e-01 (in), 1.24e+06 (5x)
  Hand-coded: 1 params, MSE=2.54e-01 (in), 1.24e+06 (5x)
  MLP:        12801 params, MSE=2.11e-01 (in), 2.05e+10 (5x)
  Improvement vs MLP: 0.8x (in-dist), 16521.2x (5x)
  Learned (compiled):   {'ke': 8.918018341064453}
  Learned (hand-coded): {'ke': 8.918018341064453}
  Time: 14.3s

[7/15] E-field energy: u = coeff * E^2
  Scheme: (* coeff (pow Ef 2))
  Constants: {'coeff': 4.427}
  Hybrid:     1 params, MSE=2.75e-07 (in), 1.41e-05 (5x)
  Hand-coded: 1 params, MSE=2.75e-07 (in), 1.41e-05 (5x)
  MLP:        12673 params, MSE=4.86e-03 (in), 3.04e+04 (5x)
  Improvement vs MLP: 17664.8x (in-dist), 2155932206.8x (5x)
  Learned (compiled):   {'coeff': 4.427046298980713}
  Learned (hand-coded): {'coeff': 4.427046298980713}
  Time: 12.9s

[8/15] Heat conduction: Q = kappa * (T2 - T1) * A / d
  Scheme: (/ (* kappa (* (- T2 T1) A)) d)
  Constants: {'kappa': 1.5}
  Hybrid:     1 params, MSE=1.57e-06 (in), 7.94e-04 (5x)
  Hand-coded: 1 params, MSE=1.57e-06 (in), 7.93e-04 (5x)
  MLP:        12865 params, MSE=4.54e-01 (in), 1.61e+07 (5x)
  Improvement vs MLP: 288601.1x (in-dist), 20213168209.1x (5x)
  Learned (compiled):   {'kappa': 1.5000358819961548}
  Learned (hand-coded): {'kappa': 1.5000358819961548}
  Time: 15.0s

[9/15] Speed of sound: v_s = sqrt(gamma * p / rho)
  Scheme: (sqrt (/ (* gamma pr) rho))
  Constants: {'gamma': 1.4}
  Hybrid:     1 params, MSE=1.38e-08 (in), 3.01e-08 (5x)
  Hand-coded: 1 params, MSE=1.38e-08 (in), nan (5x)
  MLP:        12737 params, MSE=3.20e-05 (in), 1.62e+02 (5x)
  Improvement vs MLP: 2312.0x (in-dist), 5386764061.2x (5x)
  Learned (compiled):   {'gamma': 1.4001659154891968}
  Learned (hand-coded): {'gamma': 1.4001659154891968}
  Time: 13.2s

[10/15] Pendulum period: T = two_pi * sqrt(L / g)
  Scheme: (* two_pi (sqrt (/ L g)))
  Constants: {'two_pi': 6.283}
  Hybrid:     1 params, MSE=2.10e-08 (in), 7.50e-08 (5x)
  Hand-coded: 1 params, MSE=2.10e-08 (in), nan (5x)
  MLP:        12737 params, MSE=7.39e-04 (in), 4.23e+01 (5x)
  Improvement vs MLP: 35173.5x (in-dist), 564045070.5x (5x)
  Learned (compiled):   {'two_pi': 6.282736301422119}
  Learned (hand-coded): {'two_pi': 6.282736301422119}
  Time: 13.6s

[11/15] Lorentz factor: gamma = m0 / sqrt(1 - v^2/c^2)
  Scheme: (/ m0 (sqrt (- 1 (pow (/ v c) 2))))
  Constants: {'c': 3.0}
  Hybrid:     1 params, MSE=1.71e-03 (in), 1.33e+08 (5x)
  Hand-coded: 1 params, MSE=1.71e-03 (in), nan (5x)
  MLP:        12737 params, MSE=2.47e-05 (in), 1.57e+01 (5x)
  Improvement vs MLP: 0.0x (in-dist), 0.0x (5x)
  Learned (compiled):   {'c': 2.4077699184417725}
  Learned (hand-coded): {'c': 2.4077699184417725}
  Time: 16.4s

[12/15] Relativistic energy: E = m * c^2 / sqrt(1 - v^2/c^2)
  Scheme: (/ (* m (pow c 2)) (sqrt (- 1 (pow (/ v c) 2))))
  Constants: {'c': 3.0}
  Hybrid:     1 params, MSE=1.45e-06 (in), 6.86e-06 (5x)
  Hand-coded: 1 params, MSE=1.46e-06 (in), 6.90e-06 (5x)
  MLP:        12737 params, MSE=6.92e-03 (in), 1.15e+03 (5x)
  Improvement vs MLP: 4771.1x (in-dist), 167134899.9x (5x)
  Learned (compiled):   {'c': 3.000066041946411}
  Learned (hand-coded): {'c': 3.000066041946411}
  Time: 18.4s

[13/15] Harmonic oscillator: x = A * sin(omega * t + phi)
  Scheme: (* A (sin (+ (* omega t) phi)))
  Constants: {'A': 2.0, 'omega': 3.0, 'phi': 0.5}
  Hybrid:     3 params, MSE=1.94e+00 (in), 3.70e+00 (5x)
  Hand-coded: 3 params, MSE=1.94e+00 (in), 3.70e+00 (5x)
  MLP:        12673 params, MSE=7.10e-04 (in), 8.02e+01 (5x)
  Improvement vs MLP: 0.0x (in-dist), 21.7x (5x)
  Learned (compiled):   {'A': 1.6795473098754883, 'omega': 0.12978503108024597, 'phi': 2.7603704929351807}
  Learned (hand-coded): {'A': 1.6795473098754883, 'omega': 0.12978503108024597, 'phi': 2.7603704929351807}
  Time: 15.7s

[14/15] Gaussian: f = exp(-theta^2 / (2 * sigma^2))
  Scheme: (exp (/ (- 0 (pow theta 2)) (* 2 (pow sigma 2))))
  Constants: {'sigma': 2.0}
  Hybrid:     1 params, MSE=6.33e-11 (in), 1.30e-11 (5x)
  Hand-coded: 1 params, MSE=6.33e-11 (in), 1.30e-11 (5x)
  MLP:        12673 params, MSE=8.71e-06 (in), 1.97e-02 (5x)
  Improvement vs MLP: 137652.8x (in-dist), 1517193788.4x (5x)
  Learned (compiled):   {'sigma': 1.9999686479568481}
  Learned (hand-coded): {'sigma': 1.9999686479568481}
  Time: 14.8s

[15/15] Barometric formula: n = n0 * exp(-m*g*x / (kB*T))
  Scheme: (* n0 (exp (/ (* (- 0 m) (* g x)) (* kB T))))
  Constants: {'n0': 5.0, 'kB': 1.381}
  Hybrid:     2 params, MSE=3.45e-09 (in), nan (5x)
  Hand-coded: 2 params, MSE=3.45e-09 (in), nan (5x)
  MLP:        12865 params, MSE=8.87e-04 (in), inf (5x)
  Improvement vs MLP: 256760.5x (in-dist), nanx (5x)
  Learned (compiled):   {'kB': 1.3811225891113281, 'n0': 4.999825477600098}
  Learned (hand-coded): {'kB': 1.3811225891113281, 'n0': 4.999825477600098}
  Time: 14.8s


================================================================================================================================================================
FEYNMAN EQUATION COEFFICIENT LEARNING — RESULTS SUMMARY
================================================================================================================================================================
Equation                  Cat             #C H-par HC-par MLP-par  H-MSE(in)  HC-MSE(in)  M-MSE(in) M/H Ratio  H-MSE(5x)  HC-MSE(5x)  M-MSE(5x) M/H Ratio
----------------------------------------------------------------------------------------------------------------------------------------------------------------
Planck E=hf               Quantum          1     1      1   12673   5.37e-06    5.37e-06   1.68e-02    3132.9x   3.68e-05    3.68e-05   2.32e+03 63137490.6x
Hooke F=-kx               Mechanics        1     1      1   12673   1.05e-09    1.05e-09   1.08e-04  103612.5x   2.61e-08    2.61e-08   4.20e-02 1607076.5x
Kinetic energy            Mechanics        1     1      1   12737   1.12e-06    1.12e-06   2.49e-04     221.5x   3.83e-03    3.83e-03   9.18e+04 23994857.9x
Ideal gas P=nkT/V         Thermodynamics   1     1      1   12801   2.62e-06    2.62e-06   1.34e-02    5099.8x   2.18e-03    2.18e-03   4.68e+05 215025859.9x
Gravity F=Gmm/r^2         Mechanics        1     1      1   12801   2.30e-05    2.30e-05   1.28e-01    5564.9x   1.12e+02    1.12e+02   1.13e+10 100762462.6x
Coulomb F=kqq/r^2         Electromagnetism   1     1      1   12801   2.54e-01    2.54e-01   2.11e-01       0.8x   1.24e+06    1.24e+06   2.05e+10   16521.2x
E-field energy            Electromagnetism   1     1      1   12673   2.75e-07    2.75e-07   4.86e-03   17664.8x   1.41e-05    1.41e-05   3.04e+04 2155932206.8x
Heat conduction           Thermodynamics   1     1      1   12865   1.57e-06    1.57e-06   4.54e-01  288601.1x   7.94e-04    7.93e-04   1.61e+07 20213168209.1x
Speed of sound            Thermodynamics   1     1      1   12737   1.38e-08    1.38e-08   3.20e-05    2312.0x   3.01e-08         nan   1.62e+02 5386764061.2x
Pendulum period           Mechanics        1     1      1   12737   2.10e-08    2.10e-08   7.39e-04   35173.5x   7.50e-08         nan   4.23e+01 564045070.5x
Lorentz factor            Relativity       1     1      1   12737   1.71e-03    1.71e-03   2.47e-05       0.0x   1.33e+08         nan   1.57e+01       0.0x
Relativistic energy       Relativity       1     1      1   12737   1.45e-06    1.46e-06   6.92e-03    4771.1x   6.86e-06    6.90e-06   1.15e+03 167134899.9x
Harmonic oscillator       Mechanics        3     3      3   12673   1.94e+00    1.94e+00   7.10e-04       0.0x   3.70e+00    3.70e+00   8.02e+01      21.7x
Gaussian                  Statistics       1     1      1   12673   6.33e-11    6.33e-11   8.71e-06  137652.8x   1.30e-11    1.30e-11   1.97e-02 1517193788.4x
Barometric formula        Thermodynamics   2     2      2   12865   3.45e-09    3.45e-09   8.87e-04  256760.5x        nan         nan        inf       nanx
----------------------------------------------------------------------------------------------------------------------------------------------------------------

Hybrid wins vs MLP (in-dist): 12/15
Hybrid wins vs MLP (extrap):  13/15
Median improvement vs MLP (in-dist): 5099.8x
Median improvement vs MLP (extrap):  133948681.2x

Compiled vs Hand-coded (same equations, same params):
  Mean |MSE difference| (in-dist): 6.47e-09
  Mean |MSE difference| (extrap):  nan

COEFFICIENT RECOVERY:
Equation                  Constant         True    Learned   RelError Status
--------------------------------------------------------------------------------
Planck E=hf               h              6.6260     6.6256   0.000060 EXACT
Hooke F=-kx               neg_k         -2.5000    -2.5000   0.000007 EXACT
Kinetic energy            alpha          0.5000     0.5001   0.000171 EXACT
Ideal gas P=nkT/V         kB             1.3810     1.3811   0.000098 EXACT
Gravity F=Gmm/r^2         G              6.6740     6.6733   0.000100 EXACT
Coulomb F=kqq/r^2         ke             8.9880     8.9180   0.007786 GOOD
E-field energy            coeff          4.4270     4.4270   0.000010 EXACT
Heat conduction           kappa          1.5000     1.5000   0.000024 EXACT
Speed of sound            gamma          1.4000     1.4002   0.000119 EXACT
Pendulum period           two_pi         6.2830     6.2827   0.000042 EXACT
Lorentz factor            c              3.0000     2.4078   0.197410 POOR
Relativistic energy       c              3.0000     3.0001   0.000022 EXACT
Harmonic oscillator       A              2.0000     1.6795   0.160226 POOR
Harmonic oscillator       omega          3.0000     0.1298   0.956738 POOR
Harmonic oscillator       phi            0.5000     2.7604   4.520741 POOR
Gaussian                  sigma          2.0000     2.0000   0.000016 EXACT
Barometric formula        n0             5.0000     4.9998   0.000035 EXACT
Barometric formula        kB             1.3810     1.3811   0.000089 EXACT
Results saved to reproduccion/figuras/feynman_coefficient_learning_defaults_data.pkl
/home/claude/proyecto/.venv/lib/python3.13/site-packages/matplotlib/transforms.py:2496: RuntimeWarning: invalid value encountered in dot
  return Affine2D(np.dot(self._b.get_affine().get_matrix(),
/home/claude/proyecto/.venv/lib/python3.13/site-packages/matplotlib/transforms.py:2496: RuntimeWarning: invalid value encountered in dot
  return Affine2D(np.dot(self._b.get_affine().get_matrix(),

Figure saved to reproduccion/figuras/feynman_coefficient_learning_defaults.png
```
