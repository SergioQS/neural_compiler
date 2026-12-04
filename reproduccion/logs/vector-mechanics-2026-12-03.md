# 3.5 Mecánica vectorial 3D (Figura 8)

- Comando: `PYTHONPATH=. python examples/vector_mechanics.py --save-fig reproduccion/figuras/vector_mechanics.png`
- Configuración: por defecto (3.000 épocas)
- Fecha y hora: 2026-12-03T12:51:50-05:00
- Equipo: Linux 6.18.44-fc-v1157 x86_64, 2 CPU, 7 GB RAM (entorno en la nube usado por Claude para Sergio; solo CPU)
- Versiones: Python 3.13.18 | torch 2.15.0+cu132 | numpy 2.5.5
- Semilla: fijada dentro del script (`torch.manual_seed`)
- Tiempo total: 155 s
- Resultado del artículo: G recuperada 6,675 (real 6,674), error 0,02 %; MSE de prueba 1,7e-6 (compilado y a mano); MLP 4,16; diferencia de 2,5e6 veces.
- Comparación: Coincide con el artículo: G = 6,6751 (0,02 %), MSE 1,68e-6, MLP 4,21, mejora de 2,51e6 veces. En el caso con arrastre (Exp. 2) el artículo no da números; aquí el híbrido es 1,8 veces mejor que el MLP (5,77e1 frente a 1,03e2).

## Salida completa

```
======================================================================
EXPERIMENT 1: Gravitational Constant Recovery (3D Vector)
  Structure: F = -G*m1*m2/|r|^3 * r  (compiled Scheme)
  True G = 6.674
======================================================================
  Epoch  200  hybrid=12.717976  handcoded=12.717976  mlp=14.162150  G=4.7504
  Epoch  400  hybrid=2.261577  handcoded=2.261579  mlp=0.539440  G=5.8671
  Epoch  600  hybrid=0.249534  handcoded=0.249534  mlp=0.083554  G=6.4158
  Epoch  800  hybrid=0.031027  handcoded=0.031027  mlp=0.019869  G=6.6131
  Epoch 1000  hybrid=0.018167  handcoded=0.018167  mlp=0.005087  G=6.6643
  Epoch 1200  hybrid=0.017767  handcoded=0.017767  mlp=0.001741  G=6.6737
  Epoch 1400  hybrid=0.017761  handcoded=0.017761  mlp=0.000771  G=6.6750
  Epoch 1600  hybrid=0.017761  handcoded=0.017761  mlp=0.000666  G=6.6751
  Epoch 1800  hybrid=0.017761  handcoded=0.017761  mlp=0.000341  G=6.6751
  Epoch 2000  hybrid=0.017761  handcoded=0.017761  mlp=0.000156  G=6.6751
  Epoch 2200  hybrid=0.017761  handcoded=0.017761  mlp=0.000572  G=6.6751
  Epoch 2400  hybrid=0.017761  handcoded=0.017761  mlp=0.007269  G=6.6751
  Epoch 2600  hybrid=0.017761  handcoded=0.017761  mlp=0.000311  G=6.6751
  Epoch 2800  hybrid=0.017761  handcoded=0.017761  mlp=0.000875  G=6.6751
  Epoch 3000  hybrid=0.017761  handcoded=0.017761  mlp=0.000040  G=6.6751

  Results (34.3s):
    Learned G (compiled)   = 6.6751  (error: 0.02%)
    Learned G (hand-coded) = 6.6751
    Compiled test MSE:    1.68e-06
    Hand-coded test MSE:  1.68e-06
    MLP test MSE:         4.21e+00
    Parameters: compiled=1, hand-coded=1, MLP=8899

======================================================================
EXPERIMENT 2: Hybrid Gravity + Drag Correction
  Known: gravitational force structure (compiled)
  Learned: velocity-dependent drag (MLP residual)
======================================================================
  Epoch  500  hybrid=28.604584  handcoded=30.556623  mlp=0.106235  G=3.4592
  Epoch 1000  hybrid=13.933064  handcoded=13.427143  mlp=0.001732  G=3.7958
  Epoch 1500  hybrid=7.064167  handcoded=7.287237  mlp=0.004605  G=4.0562
  Epoch 2000  hybrid=3.448046  handcoded=4.090297  mlp=0.000056  G=4.2569
  Epoch 2500  hybrid=1.645985  handcoded=2.027695  mlp=0.000038  G=4.4078
  Epoch 3000  hybrid=0.686697  handcoded=0.963043  mlp=0.000644  G=4.5171

  Results (118.1s):
    Learned G (compiled)   = 4.5171
    Learned G (hand-coded) = 4.5619
    Hybrid test MSE:      5.77e+01
    Hand-coded test MSE:  5.67e+01
    MLP test MSE:         1.03e+02
Results saved to reproduccion/figuras/vector_mechanics_data.pkl

Plot saved to reproduccion/figuras/vector_mechanics.png

======================================================================
SUMMARY
======================================================================
  G recovery error (compiled):    0.02%
  Gravity compiled/MLP:           2512262.3x better
  Gravity hand-coded/MLP:         2513911.3x better
  Compiled vs hand-coded (grav):  1.68e-06 vs 1.68e-06
  Drag hybrid/MLP:                1.8x better
  Drag hand-coded/MLP:            1.8x better
  Compiled vs hand-coded (drag):  5.77e+01 vs 5.67e+01

  Key insight: Compiled and hand-coded models produce equivalent results,
  confirming the compiler introduces no numerical overhead for single equations.
```
