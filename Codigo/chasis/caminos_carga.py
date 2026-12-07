"""
Caminos de carga en un tubo de chasis: axil frente a flexion, pandeo frente a
plastificacion y efecto de una excentricidad en el nodo.
Curso de Ingenieria FUSAL - capitulo 27.

Que hace
--------
Para un tubo circular (D x t) de acero calcula:
  1. Rigidez axial EA/L frente a la rigidez a flexion transversal con extremos
     empotrados (192 E I / L^3) y articulados (48 E I / L^3).
  2. Carga critica de Euler (extremos articulados) frente a la carga de
     plastificacion A*sigma_y, para varias longitudes.
  3. Tension de flexion producida por una carga axial F aplicada con una
     excentricidad e respecto al eje del tubo, frente a la tension axial.

Limitaciones
------------
Tubo recto, material elastico lineal, sin imperfecciones iniciales ni zonas
afectadas por el calor de la soldadura. La carga de Euler es un LIMITE SUPERIOR:
un tubo real pandea antes. Sirve para ordenes de magnitud y para decidir donde
mirar con mas cuidado, no para dimensionar. Longitudes en mm, fuerzas en N,
tensiones en MPa.

Uso
---
    python caminos_carga.py

No requiere nada fuera de la biblioteca estandar.
"""

import math

E = 210000.0     # MPa, modulo de Young del acero
SIGY = 355.0     # MPa, limite elastico nominal del E355 (comprobar certificado)


def propiedades(D, t):
    """Area (mm2) e inercia (mm4) de un tubo circular D x t."""
    d = D - 2.0 * t
    return math.pi / 4.0 * (D**2 - d**2), math.pi / 64.0 * (D**4 - d**4)


def main():
    D, t = 25.4, 1.6
    A, I = propiedades(D, t)
    print("Tubo {:.1f} x {:.1f}: A = {:.1f} mm2, I = {:.0f} mm4\n".format(D, t, A, I))

    print("1) Rigidez axial frente a flexion transversal")
    print("{:>7} {:>12} {:>12} {:>12}".format("L [mm]", "ax/emp", "ax/art", "ax [N/mm]"))
    for L in (200.0, 400.0, 600.0, 800.0):
        kax = E * A / L
        kemp = 192.0 * E * I / L**3
        kart = 48.0 * E * I / L**3
        print("{:7.0f} {:12.1f} {:12.1f} {:12.0f}".format(L, kax / kemp, kax / kart, kax))

    print("\n2) Pandeo de Euler (articulado) frente a plastificacion")
    fy = A * SIGY
    print("   Carga de plastificacion A*sigma_y = {:.0f} N".format(fy))
    print("{:>7} {:>12} {:>16}".format("L [mm]", "Pcr [N]", "manda"))
    for L in (200.0, 400.0, 600.0, 800.0, 1000.0):
        pcr = math.pi**2 * E * I / L**2
        print("{:7.0f} {:12.0f} {:>16}".format(L, pcr, "plastificacion" if pcr > fy else "pandeo"))

    print("\n3) Excentricidad de una carga axial (por cada 1000 N)")
    F = 1000.0
    sax = F / A
    print("   Tension axial = {:.1f} MPa".format(sax))
    for e in (0.0, 5.0, 10.0, 20.0, 30.0):
        sb = F * e * (D / 2.0) / I
        print("   e = {:4.0f} mm  flexion = {:5.1f} MPa  total = {:5.1f} MPa  ({:.1f}x la axial)".format(
            e, sb, sax + sb, (sax + sb) / sax))


if __name__ == "__main__":
    main()
