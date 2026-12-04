# 3.4 Ecuación del calor (Tabla 4, Figura 7)

- Comando: `PYTHONPATH=. python examples/pde_heat_equation.py --save-fig reproduccion/figuras/pde_heat_equation.png`
- Configuración: por defecto (2.000 épocas)
- Fecha y hora: 2026-12-03T12:40:00-05:00
- Equipo: Linux 6.18.44-fc-v1157 x86_64, 2 CPU, 7 GB RAM (entorno en la nube usado por Claude para Sergio; solo CPU)
- Versiones: Python 3.13.18 | torch 2.15.0+cu132 | numpy 2.5.5
- Semilla: fijada dentro del script (`torch.manual_seed`)
- Tiempo total: 708 s
- Resultado del artículo: Tabla 4 del artículo. Exp. 1: error en α 0,00 % (compilado y a mano), PINN 92,7 %; MSE interpolación 3,7e-15 (compilado), 7,6e-1 (PINN), 2,4e-2 (MLP); extrapolación 3,8e-15 (compilado), 5,5e-1 (PINN). Exp. 2: α aprendido 0,00958 (compilado), pérdida final del híbrido ≈1,2e-6.
- Comparación: Compilado y escrito a mano coinciden exactamente (3,61e-15 y 3,29e-15), como en el artículo. El PINN recupera α con 8,71 % de error, mucho mejor que el 92,7 % del artículo: el PINN es la parte más sensible a la semilla y a la inicialización. Exp. 2: α = 0,009711 (artículo 0,00958) y pérdida 1,26e-7, unas 200 veces menor que el MLP (2,69e-5); el artículo reporta unas 100 veces.

## Salida completa

```
======================================================================
1D HEAT EQUATION PDE — NEURAL COMPILER DEMO
  Grid: 10 points, dx=0.1111, dt=0.1
  True thermal diffusivity: alpha = 0.01
======================================================================

EXPERIMENT 1: Thermal Diffusivity Recovery
  Compiled:   u_new = u + dt*alpha*(L@u), learn alpha (from Scheme)
  Hand-coded: same equation as nn.Module (plain PyTorch)
  PINN:       MLP u(x,t) with PDE residual as soft loss
  MLP:        learns u -> u_next from scratch
--------------------------------------------------
  Epoch  500  compiled=2.99e-15  handcoded=2.99e-15  mlp=1.18e-04  alpha_c=0.010000  alpha_h=0.010000
  Epoch 1000  compiled=2.97e-15  handcoded=2.97e-15  mlp=3.57e-05  alpha_c=0.010000  alpha_h=0.010000
  Epoch 1500  compiled=2.99e-15  handcoded=2.99e-15  mlp=3.73e-05  alpha_c=0.010000  alpha_h=0.010000
  Epoch 2000  compiled=2.99e-15  handcoded=2.99e-15  mlp=1.34e-05  alpha_c=0.010000  alpha_h=0.010000

  Training PINN baseline...
  PINN Epoch  500  total=8.64e-01  data=8.63e-01  phys=9.32e-03  alpha=0.000734
  PINN Epoch 1000  total=8.28e-01  data=8.28e-01  phys=6.17e-03  alpha=0.007442
  PINN Epoch 1500  total=8.27e-01  data=8.26e-01  phys=1.98e-03  alpha=0.008695
  PINN Epoch 2000  total=8.26e-01  data=8.26e-01  phys=6.29e-04  alpha=0.009129

  Results (344.2s):
    Alpha recovery:
      Compiled:   0.010000  (error: 0.00%)
      Hand-coded: 0.010000  (error: 0.00%)
      PINN:       0.009129  (error: 8.71%)
    Parameters: compiled=1, hand-coded=1, PINN=8578, MLP=9674
    Interpolation MSE:
      Compiled: 3.61e-15  Hand-coded: 3.61e-15  PINN: 7.36e-01  MLP: 2.00e-02
    Extrapolation MSE:
      Compiled: 3.29e-15  Hand-coded: 3.29e-15  PINN: 4.93e-01  MLP: 6.62e-02

EXPERIMENT 2: Hybrid Diffusion + Source Term
  Compiled hybrid:   compiled diffusion + MLP source
  Hand-coded hybrid: hand-coded diffusion + MLP source
  MLP:               learns full dynamics from scratch
--------------------------------------------------
  Epoch  500  hybrid=1.15e-06  hc_hybrid=1.53e-06  mlp=1.36e-04  alpha_c=0.009584  alpha_h=0.009970
  Epoch 1000  hybrid=4.58e-07  hc_hybrid=5.18e-07  mlp=7.26e-05  alpha_c=0.009642  alpha_h=0.009951
  Epoch 1500  hybrid=2.49e-07  hc_hybrid=3.00e-07  mlp=1.29e-04  alpha_c=0.009683  alpha_h=0.009933
  Epoch 2000  hybrid=1.26e-07  hc_hybrid=1.96e-07  mlp=2.69e-05  alpha_c=0.009711  alpha_h=0.009917

  Results (359.8s):
    Alpha: compiled=0.009711  hand-coded=0.009917
    Final loss — compiled hybrid: 1.26e-07  hand-coded hybrid: 1.96e-07  MLP: 2.69e-05

  Plot data saved to reproduccion/figuras/pde_heat_equation_data.pkl

Plot saved to reproduccion/figuras/pde_heat_equation.png

======================================================================
SUMMARY
======================================================================
  Alpha recovery (compiled):      0.00% error
  Alpha recovery (hand-coded):    0.00% error
  Alpha recovery (PINN):          8.71% error
  Parameters: compiled=1, hand-coded=1, PINN=8578, MLP=9674

  Compiled vs hand-coded: numerically identical (both hard constraints)
  Compiler advantage: systematic generation from symbolic PDE specification
  PINN: soft physics constraints — worse alpha recovery, less extrapolation
  MLP: no physics — poor extrapolation to longer time horizons
```
