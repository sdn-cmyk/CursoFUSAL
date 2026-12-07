"""
Chasis como muelle de torsion entre las dos suspensiones.
Curso de Ingenieria FUSAL - capitulo 26.

Que hace
--------
Modela el coche como dos mitades rigidas (delantera y trasera) unidas por el
chasis, que es un muelle de torsion de rigidez Kch. Cada mitad tiene su
rigidez a balanceo de suspension (Kf delante, Kr detras) y recibe su parte del
momento de balanceo (Mf, Mr, segun el reparto de masas).

    (Kf + Kch) phi_f -      Kch  phi_r = Mf
         -Kch  phi_f + (Kr + Kch) phi_r = Mr

Con ello calcula el reparto de transferencia de carga delantera real

    s = Kf phi_f / (Kf phi_f + Kr phi_r)

y lo compara con el reparto que daria un chasis infinitamente rigido,
p = Kf / (Kf + Kr). La diferencia s - p es proporcional a (m - p), con m la
fraccion de momento que recibe la mitad delantera, y el factor es 1 - eta:

    s = p + (1 - eta) (m - p),     eta = Kch / (Kch + Kf Kr / (Kf + Kr))

eta es la fraccion del reparto de balanceo disenado que sobrevive a la
flexibilidad del chasis. El programa comprueba la formula cerrada contra la
solucion del sistema y escribe eficacia_reparto.dat, que lee pgfplots.

Limitaciones
------------
Modelo de dos mitades rigidas: supone que todo el giro del chasis se concentra
en un tramo (en la practica, el habitaculo). No incluye la rigidez vertical
del neumatico ni barras estabilizadoras si no estan en Kf y Kr. Sirve para
decidir cuanta rigidez torsional hace falta, no para calcular el coche.

Uso
---
    python rigidez_modelo.py

Requiere numpy. Rigideces en N m/grado.
"""

import numpy as np

# =====================================================================
#  Datos del coche (hoja Fusal calcs, pestana Ride & Roll rates)
#  Rigidez de balanceo de los muelles, sin barras ni neumatico.
# =====================================================================
KF = 182.937        # delantera, N m/grado
KR = 395.144        # trasera, N m/grado
KCH = 1273.83       # chasis, FEA, N m/grado
M_DEL = 0.40        # fraccion de momento de balanceo en la mitad delantera


def reparto_real(kch, kf=KF, kr=KR, m=M_DEL):
    """Reparto delantero de transferencia de carga resolviendo el sistema."""
    A = np.array([[kf + kch, -kch], [-kch, kr + kch]])
    phi_f, phi_r = np.linalg.solve(A, np.array([m, 1.0 - m]))
    return kf * phi_f / (kf * phi_f + kr * phi_r)


def eficacia(kch, kf=KF, kr=KR):
    """Fraccion del reparto de balanceo disenado que sobrevive al chasis."""
    return kch / (kch + kf * kr / (kf + kr))


def main():
    p = KF / (KF + KR)
    kphi = KF + KR
    print("Kf = {:.1f}, Kr = {:.1f}, Kphi = {:.1f} N m/grado".format(KF, KR, kphi))
    print("p (chasis rigido) = {:.4f}; m = {:.2f}".format(p, M_DEL))

    # Comprobacion: la formula cerrada reproduce la solucion del sistema
    for kch in (300.0, 578.0, 1273.83, 5000.0):
        s = reparto_real(kch)
        eta = eficacia(kch)
        assert abs(s - (p + (1.0 - eta) * (M_DEL - p))) < 1e-9
    print("Comprobacion: s = p + (1 - eta)(m - p) coincide con el sistema.\n")

    print("{:>8} {:>10} {:>10} {:>10}".format("Kch/Kphi", "eta(0,5)", "eta(FUSAL)", "s"))
    for r in (0.5, 1.0, 2.0, KCH / kphi, 3.0, 5.0, 10.0):
        e05 = r / (r + 0.25)
        efu = eficacia(r * kphi)
        print("{:8.2f} {:10.3f} {:10.3f} {:10.4f}".format(r, e05, efu, reparto_real(r * kphi)))

    # Datos para la grafica del libro
    with open("eficacia_reparto.dat", "w") as f:
        f.write("r eta_p05 eta_fusal\n")
        for r in np.linspace(0.05, 8.0, 160):
            f.write("{:.3f} {:.4f} {:.4f}\n".format(r, r / (r + 0.25), eficacia(r * kphi)))
    print("\nEscrito eficacia_reparto.dat")
    print("FUSAL: Kch/Kphi = {:.2f}, eta = {:.3f}".format(KCH / kphi, eficacia(KCH)))


if __name__ == "__main__":
    main()
