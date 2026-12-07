"""
Plataforma aerodinamica: cuanto se mueve el coche por la carga aerodinamica y
por las transferencias de carga, y que significa para el alerón delantero.
Curso de Ingenieria FUSAL - capitulo 39.

Que hace
--------
Con las frecuencias de marcha de diseño (2,5 Hz delante, 3,0 Hz detras) y la
masa suspendida por rueda, calcula la rigidez en rueda Kw = (2 pi f)^2 m_s y:
  1. la compresion de cada eje por la carga aerodinamica frente a la velocidad
     (escribe plataforma_aero.dat: v, dz_del, dz_tra en mm);
  2. el hundimiento del morro en frenada y el levantamiento en aceleracion,
     sin geometria anti (anti-dive = 0), que es el peor caso.

Datos de entrada (Fusal calcs): masa suspendida 220 kg sin piloto + piloto
75 kg, reparto 40/60, cdg 300 mm, batalla 1530 mm, ClA 1,32 m2, balance 45 %.
La masa suspendida del piloto se reparte como la del coche (simplificacion).

Limitaciones
------------
Rigidez lineal sin topes (muelle en serie con el neumatico de 120 N/mm),
sin geometria anti. Requiere solo la biblioteca estandar.

Uso:  python plataforma.py
"""

import math

G = 9.81
RHO = 1.225
MS = 220.0 + 75.0          # masa suspendida con piloto
M = 300.0 + 75.0           # masa total con piloto
FR = 0.40
H = 0.300
L = 1.530
CLA = 1.32
BAL = 0.45
F_DEL, F_TRA = 2.5, 3.0

ms_del = MS * FR / 2
ms_tra = MS * (1 - FR) / 2
kw_del = (2 * math.pi * F_DEL) ** 2 * ms_del
kw_tra = (2 * math.pi * F_TRA) ** 2 * ms_tra
KT = 120e3                 # N/m, rigidez vertical del neumatico (hoja)
kr_del = 1 / (1 / kw_del + 1 / KT)   # rigidez de marcha (muelle + neumatico)
kr_tra = 1 / (1 / kw_tra + 1 / KT)


def main():
    print("Kw delante {:.0f} N/m, detras {:.0f} N/m; con neumatico {:.0f} y {:.0f} N/m".format(kw_del, kw_tra, kr_del, kr_tra))
    with open("plataforma_aero.dat", "w") as f:
        f.write("v dz_del dz_tra\n")
        for v in range(0, 131, 5):
            q = 0.5 * RHO * (v / 3.6) ** 2
            Lf, Lr = BAL * q * CLA, (1 - BAL) * q * CLA
            dzf = Lf / 2 / kr_del * 1000
            dzr = Lr / 2 / kr_tra * 1000
            f.write("{} {:.2f} {:.2f}\n".format(v, dzf, dzr))
            if v in (40, 80, 120):
                print("  {:3d} km/h: delante {:.1f} mm, detras {:.1f} mm".format(v, dzf, dzr))
    for ax in (1.5, -0.8):
        dF = M * ax * G * H / L        # transferencia longitudinal total
        dzf = dF / 2 / kr_del * 1000
        dzr = -dF / 2 / kr_tra * 1000
        print("  ax = {:+.1f} g: delante {:+.1f} mm, detras {:+.1f} mm (positivo = baja)".format(
            ax, dzf, dzr))


if __name__ == "__main__":
    main()
