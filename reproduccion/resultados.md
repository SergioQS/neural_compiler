# Resultados de la reproducción

Cada sección compara nuestros números con los del artículo
([arXiv:2605.22498](https://arxiv.org/abs/2605.22498)). Los detalles de cada
corrida (comando, equipo, semilla y salida completa) están en `logs/`. Las
figuras están en `figuras/`.

Resumen de lo que hizo Sergio:

| Experimento | ¿Se reproduce? | Nota |
| --- | --- | --- |
| Pruebas del repositorio | Sí | 570 pasan y 19 omitidas |
| Figura 2 | Sí | Mismo AST, ANF, grafo e instrucciones |
| 3.1 Feynman | Sí, pero solo con la configuración por defecto del código | Con la configuración que describe el artículo, no |
| 3.4 Calor | Sí | El PINN sale mucho mejor que en el artículo |
| 3.5 Vectorial | Sí | Coincide casi dígito por dígito |
| 3.6 Composición | Sí | Compilado con error exactamente 0 |

## Pruebas del repositorio

`pytest tests/`: 570 pasan y 19 omitidas, igual que el README original. Con
las pruebas nuevas del visualizador (`tests/unit/test_visualize.py`) son 622
que pasan y 19 omitidas.

## Figura 2: el compilador paso a paso

Responsable: Sergio. Se reproduce. Script: `figura2.py`. Dibujos:
`figuras/figura2/`.

Para `(* (+ x 1) (- y 2))` con x = 4 e y = 7:

| Fase | Artículo | Nuestro resultado |
| --- | --- | --- |
| ANF | dos temporales y una operación por `let` | `let __arg0 = (+ x 1) in let __arg1 = (- y 2) in (* __arg0 __arg1)` |
| Grafo | 2 entradas, 2 constantes, 3 operaciones | 7 nodos, igual |
| Instrucciones | 7 instrucciones sobre slots | `slot[0] = x` … `slot[6] = slot[3] * slot[5]`, igual |
| Resultado | — | 25 |

Única diferencia: el artículo llama a los temporales `__t0` y `__t1`, y el
código los llama `__arg0` y `__arg1`.

## 3.1 Ecuaciones de Feynman (Tabla 1, Figura 3)

Responsable: Sergio. Se reproduce, pero **solo con la configuración por
defecto del script**, no con la que describe el artículo. Logs:
`logs/feynman-2026-12-03.md` y `logs/feynman-defaults-2026-12-03.md`.

El artículo dice que entrenó 3.000 épocas con 2 % de ruido. El script trae
por defecto 5.000 épocas y 1 % de ruido. Corrimos las dos:

| Medida | Artículo | 3.000 épocas, 2 % (lo que dice el artículo) | 5.000 épocas, 1 % (defecto del código) |
| --- | --- | --- | --- |
| Constantes con error < 1 % | 13 de 15 | 8 de 15 | 13 de 15 |
| Coulomb, error en k_e | 0,804 % | 16,2 % | 0,78 % |
| Lorentz, error en c | 19,8 % | 30,6 % | 19,7 % |
| Oscilador | falla (> 95 %) | falla | falla |
| Mejora mediana frente al MLP (dentro del rango) | 4.463× | 3,4× | 5.100× |
| Mejora mediana frente al MLP (5× extrapolación) | 1,43e8× | 1,49e5× | 1,34e8× |
| Compilado frente a escrito a mano | idénticos | idénticos | idénticos |

Con la configuración por defecto los números coinciden con la Tabla 1: las
mismas dos ecuaciones fallan y Coulomb y Lorentz tienen casi el mismo error.
Con la configuración del texto, varias constantes quedan lejos (Planck 4,3 %,
gravedad 4,8 %). Concluimos que la Tabla 1 se generó con la configuración
por defecto del código.

Además, las ecuaciones del script no son exactamente las de la Tabla 7 del
artículo; esto lo documenta `diferencias.py`.

## 3.2 Lotka-Volterra (Tabla 2, Figuras 4 y 5)

Responsable: Pablo. Pendiente.

## 3.3 Péndulo amortiguado (Tabla 3, Figura 6)

Responsable: Pablo. Pendiente.

## 3.4 Ecuación del calor (Tabla 4, Figura 7)

Responsable: Sergio. Se reproduce. Log: `logs/pde-heat-equation-2026-12-03.md`.

Experimento 1, recuperar la difusividad α = 0,01:

| Modelo | Parámetros | Error en α (artículo / nuestro) | MSE interpolación (artículo / nuestro) | MSE extrapolación (artículo / nuestro) |
| --- | --- | --- | --- | --- |
| Compilado | 1 | 0,00 % / 0,00 % | 3,7e-15 / 3,6e-15 | 3,8e-15 / 3,3e-15 |
| Escrito a mano | 1 | 0,00 % / 0,00 % | 3,7e-15 / 3,6e-15 | 3,8e-15 / 3,3e-15 |
| PINN | 8.578 | 92,7 % / 8,7 % | 7,6e-1 / 7,4e-1 | 5,5e-1 / 4,9e-1 |
| MLP | 9.674 | — | 2,4e-2 / 2,0e-2 | — / 6,6e-2 |

Experimento 2, difusión compilada más una red que aprende la fuente: α =
0,009711 (artículo 0,00958). La pérdida final del híbrido compilado es 1,26e-7,
unas 200 veces menor que la del MLP (2,69e-5); el artículo dice unas 100
veces.

El compilado y el escrito a mano son idénticos, como en el artículo. La
diferencia grande está en el PINN: aquí recupera α con 8,7 % de error,
contra 92,7 % en el artículo. Su MSE es parecido, así que el PINN ajusta los
datos igual de mal en ambos casos, pero el valor de α que aprende depende
mucho del entrenamiento. La conclusión del artículo (el PINN es mucho peor
que el compilado) se mantiene.

## 3.5 Mecánica vectorial 3D (Figura 8)

Responsable: Sergio. Se reproduce. Log: `logs/vector-mechanics-2026-12-03.md`.

| Medida | Artículo | Nuestro |
| --- | --- | --- |
| G aprendida (real 6,674) | 6,675 (0,02 %) | 6,6751 (0,02 %) |
| MSE de prueba, compilado y escrito a mano | 1,7e-6 | 1,68e-6 |
| MSE de prueba, MLP (8.899 parámetros) | 4,16 | 4,21 |
| Mejora del compilado frente al MLP | 2,5e6× | 2,51e6× |

Para gravedad más arrastre el artículo no da números. Aquí el híbrido es 1,8
veces mejor que el MLP (MSE 57,7 frente a 103).

## 3.6 Composición (Tabla 5, Figura 9)

Responsable: Sergio. Se reproduce. Log:
`logs/compositional-generalization-2026-12-03.md`.

El compilado y el escrito a mano tienen MSE exactamente 0 en las 9 cadenas,
dentro del rango y con 4× de extrapolación, como en el artículo. Las redes
neuronales acumulan error:

| Cadena | Profundidad | Red, dentro (artículo / nuestro) | Red, 4× (artículo / nuestro) |
| --- | --- | --- | --- |
| square → add_one | 2 | 1,2e0 / 8,8e-2 | 7,7e2 / 6,9e2 |
| sin → square | 2 | 3,2e-1 / 4,1e-4 | 9,0e-1 / 1,4e-1 |
| square → add_one → cube | 3 | 1,4e3 / 1,1e3 | 5,9e9 / 5,9e9 |
| exp → negate → add_one | 3 | 2,8e0 / 1,2e0 | 2,8e5 / 2,8e5 |
| sin → square → add_one → sqrt_abs | 4 | 3,0e-1 / 1,8e-3 | 2,3e-1 / 1,4e-1 |
| square → double → sin → add_one | 4 | 1,3e0 / 4,5e-1 | 1,7e0 / 6,7e-1 |
| sin → exp → negate → add_one → square | 5 | 9,3e-1 / 1,1e-1 | 1,1e0 / 8,4e-1 |
| square → add_one → cube → negate → add_one | 5 | 1,5e3 / 1,4e3 | 5,9e9 / 5,9e9 |
| negate → add_one → square → double → sin → add_one | 6 | 1,3e0 / 4,3e-1 | 1,8e0 / 6,8e-1 |

Los valores grandes (las cadenas con cube) coinciden; los pequeños varían
con el entrenamiento de las redes. La cadena de profundidad 6 sale mal
impresa en el artículo; el script muestra que es la de la última fila.

## 4 Costo computacional (Tablas 6 y 9)

Responsable: Pablo. Pendiente. Detalle en `benchmarks.md`.

## Diferencias entre el código y el artículo

Responsable: Pablo. Pendiente. Se demuestran con `diferencias.py`.

## Hallazgo del visualizador: desbordamiento en float32

Responsable: Sergio. El compilador calcula en float32, cuyo máximo es cerca
de 3,4e38. La ley de gravitación con valores reales en unidades SI se
desborda en un nodo intermedio:

```
PYTHONPATH=. python -m neural_compiler.visualize "(/ (* G (* m1 m2)) (pow r 2))" \
    -i G=6.674e-11 -i m1=5.97e24 -i m2=7.35e22 -i r=3.84e8 --stage graph
```

El nodo `(* m1 m2)` vale `inf`, aunque el resultado final (unos 2e20 N) sí
cabe en float32. El artículo no lo menciona; sus experimentos usan valores
normalizados, donde no pasa.
