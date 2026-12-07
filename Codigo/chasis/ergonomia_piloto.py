"""
Ergonomia del piloto y anclajes del arnes: ordenes de magnitud.
Curso de Ingenieria FUSAL - capitulo 31.

Que hace
--------
1. Angulo de rodilla en funcion de la distancia cadera-tobillo, con la ley de los
   cosenos para un muslo de longitud l1 y una pierna de longitud l2:
       cos(theta) = (l1^2 + l2^2 - d^2) / (2 l1 l2)
   theta = 180 grados es la pierna totalmente extendida. Escribe angulo_rodilla.dat
   (columnas: d, theta) para pgfplots.
2. Efecto en la altura del centro de gravedad de bajar el centro de gravedad del
   piloto: dh = m_p / (m_c + m_p) * dz.
3. Anclaje del arnes: cortadura de una union de 2 tornillos M8 8.8 frente a los
   13 kN de T4.5.3, y tension en un tubo de 25,4 x 1,6 si la carga entra con una
   excentricidad e (axil mas flexion) frente al limite elastico del SES.

Datos de entrada
----------------
LAS LONGITUDES DE MUSLO Y PIERNA Y LA MASA DEL PILOTO SON ILUSTRATIVAS.
Sustituirlas por las medidas de los pilotos del equipo.

Limitaciones
------------
Modelo plano de dos segmentos; no incluye el pie, la flexion plantar ni la
postura del tronco. La comprobacion del arnes es de orden de magnitud: carga
axial, tornillo sin coeficiente de seguridad, sin efecto de la soldadura.

Uso
---
    python ergonomia_piloto.py

No requiere nada fuera de la biblioteca estandar. Unidades: mm, N, MPa, kg.
"""

import math

L1, L2 = 450.0, 450.0     # mm, muslo y pierna (ILUSTRATIVO)
M_COCHE = 300.0           # kg, sin piloto
M_PILOTO = 75.0           # kg (hoja 'Parameters' de FUSAL Calcs)

SU_88 = 800.0             # MPa, resistencia ultima de un tornillo 8.8
AS_M8 = 36.6              # mm2, area resistente de un M8
SY_SES = 305.0            # MPa, limite elastico sin soldar del SES (T3.2.4)
SY_SES_SOLDADO = 180.0    # MPa, soldado


def angulo_rodilla(d):
    c = (L1**2 + L2**2 - d**2) / (2.0 * L1 * L2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def propiedades(D, t):
    d = D - 2.0 * t
    return math.pi / 4.0 * (D**2 - d**2), math.pi / 64.0 * (D**4 - d**4)


def main():
    print("1) Angulo de rodilla (muslo {:.0f} mm, pierna {:.0f} mm)".format(L1, L2))
    with open("angulo_rodilla.dat", "w") as f:
        f.write("d theta\n")
        for d in range(500, 891, 10):
            th = angulo_rodilla(float(d))
            f.write("{} {:.2f}\n".format(d, th))
            if d in (600, 700, 800, 850, 880):
                print("   d = {} mm -> rodilla {:.1f} grados".format(d, th))
    print("   extension completa a d = {:.0f} mm".format(L1 + L2))

    print("\n2) Altura del centro de gravedad al bajar al piloto")
    for dz in (25.0, 50.0, 75.0):
        dh = M_PILOTO / (M_COCHE + M_PILOTO) * dz
        print("   dz = {:.0f} mm -> dh = {:.1f} mm".format(dz, dh))

    print("\n3) Anclaje del arnes, carga de 13 kN (T4.5.3)")
    F = 13000.0
    fs = 0.6 * SU_88 * AS_M8
    print("   cortadura por la rosca de un M8 8.8 = {:.1f} kN; dos tornillos = {:.1f} kN; "
          "relacion = {:.2f}".format(fs / 1e3, 2 * fs / 1e3, 2 * fs / F))
    A, I = propiedades(25.4, 1.6)
    sa = F / A
    print("   tension axial en el tubo 25,4 x 1,6 = {:.0f} MPa (SES: {:.0f} sin soldar, {:.0f} soldado)".format(
        sa, SY_SES, SY_SES_SOLDADO))
    for e in (0.0, 5.0, 10.0, 20.0):
        sb = F * e * 12.7 / I
        print("   e = {:4.0f} mm -> flexion {:5.0f} MPa, total {:5.0f} MPa".format(e, sb, sa + sb))


if __name__ == "__main__":
    main()
