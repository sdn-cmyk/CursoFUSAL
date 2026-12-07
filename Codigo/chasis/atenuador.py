"""
Atenuador de impacto: balance de energia, carrera necesaria y pulso de
deceleracion con densificacion.
Curso de Ingenieria FUSAL - capitulo 30.

Que hace
--------
1. Balance de energia del ensayo de T3.19.1 (300 kg a 7 m/s): energia, fuerza
   media a 20 g y carrera minima con eficiencia de carrera del 100 %.
2. Para una seccion A = 100 x 200 mm, la resistencia a aplastamiento maxima que
   cumple los 20 g de media, y la longitud necesaria segun la eficiencia de
   carrera (fraccion de la longitud que se aplasta antes de densificar).
3. Simulacion 1D del impacto contra barrera rigida: un atenuador con meseta de
   fuerza F_pl hasta la carrera util y una rampa de densificacion de rigidez
   K_DENS despues. Compara dos longitudes y escribe atenuador_pulso.dat
   (columnas: t en ms, a_A y a_B en g) para pgfplots.

Datos de entrada
----------------
LA FUERZA DE MESETA, LA EFICIENCIA Y LA RIGIDEZ DE DENSIFICACION SON VALORES
ILUSTRATIVOS. Sustituirlos por los del ensayo (cuasi-estatico o dinamico) del
material real.

Limitaciones
------------
Masa puntual contra barrera rigida; sin pico inicial, sin oscilacion de la
carroceria ni del chasis, sin sensibilidad a la velocidad de deformacion. La
deceleracion media se calcula hasta que el coche se detiene, sobre datos sin
filtrar (T3.19.6). Es un modelo de decision, no de certificacion: el ensayo
dinamico en un banco autorizado es lo que cuenta (T3.19.5).

Uso
---
    python atenuador.py

No requiere nada fuera de la biblioteca estandar. Unidades SI salvo donde se diga.
"""

import math

G = 9.81
M = 300.0            # kg, masa del ensayo (T3.19.1)
V0 = 7.0             # m/s
AREA = 100.0 * 200.0  # mm2, seccion minima del volumen del IA (T3.17.2)

# Atenuador de ejemplo (ILUSTRATIVO)
F_PL = 48e3          # N, fuerza de meseta
EFIC = 0.75          # eficiencia de carrera
K_DENS = 3.0e7       # N/m, rigidez al densificar
L_A = 0.230          # m, longitud del diseno A (suficiente)
L_B = 0.150          # m, longitud del diseno B (corto: toca fondo)


def simular(longitud, dt=2e-6):
    """Devuelve (t [s], a [g]) hasta que el coche se detiene."""
    s_util = EFIC * longitud
    v, s, t = V0, 0.0, 0.0
    ts, As = [], []
    while v > 0.0:
        f = F_PL if s <= s_util else F_PL + K_DENS * (s - s_util)
        a = f / M
        v -= a * dt
        s += max(v, 0.0) * dt
        t += dt
        ts.append(t)
        As.append(a / G)
    return ts, As


def resumen(nombre, ts, As, longitud):
    pico = max(As)
    media = sum(As) / len(As)   # paso de tiempo constante -> media temporal
    print("   {:s}: L = {:.0f} mm, pico = {:.1f} g, media = {:.1f} g, duracion = {:.1f} ms".format(
        nombre, longitud * 1e3, pico, media, ts[-1] * 1e3))


def main():
    E = 0.5 * M * V0**2
    print("1) Balance de energia")
    print("   E = 1/2 m v^2 = {:.0f} J (el reglamento pide >= 7350 J)".format(E))
    F20 = M * 20 * G
    print("   Fuerza media a 20 g = {:.1f} kN".format(F20 / 1e3))
    print("   Carrera minima (100 % eficiente) a 20 g = {:.0f} mm".format(E / F20 * 1e3))
    F40 = M * 40 * G
    print("   Fuerza a 40 g = {:.1f} kN (T3.19.3 usa 120 kN)".format(F40 / 1e3))

    print("\n2) Seccion de 100 x 200 mm")
    sig = F20 / AREA
    print("   Resistencia a aplastamiento maxima para 20 g de media: {:.2f} MPa".format(sig))
    for g in (12, 15, 18):
        F = M * g * G
        stroke = E / F
        print("   objetivo {:2d} g: F = {:5.1f} kN, sigma = {:.2f} MPa, carrera = {:4.0f} mm, "
              "longitud con eficiencia {:.2f} = {:4.0f} mm".format(
                  g, F / 1e3, F / AREA, stroke * 1e3, EFIC, stroke / EFIC * 1e3))

    print("\n3) Pulso de deceleracion (F_pl = {:.0f} kN, eficiencia {:.2f})".format(F_PL / 1e3, EFIC))
    tA, aA = simular(L_A)
    tB, aB = simular(L_B)
    resumen("A", tA, aA, L_A)
    resumen("B", tB, aB, L_B)
    n = max(len(tA), len(tB))
    paso = 500   # un punto cada 1 ms
    with open("atenuador_pulso.dat", "w") as f:
        f.write("t_ms a_A a_B\n")
        for i in range(0, n, paso):
            a1 = aA[i] if i < len(aA) else 0.0
            a2 = aB[i] if i < len(aB) else 0.0
            tt = (i + 1) * 2e-6 * 1e3
            f.write("{:.2f} {:.2f} {:.2f}\n".format(tt, a1, a2))


if __name__ == "__main__":
    main()
