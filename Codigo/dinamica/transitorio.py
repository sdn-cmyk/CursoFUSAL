"""
Respuesta transitoria del modelo bicicleta lineal (dos grados de libertad).
Curso de Ingenieria FUSAL - capitulo 12.

Que hace
--------
Con el modelo bicicleta lineal (deriva beta y velocidad de guinada r), calcula
para varias velocidades:
  - frecuencia natural y amortiguamiento de la guinada,
  - ganancia estacionaria de guinada r/delta y gradiente de subviraje,
  - respuesta a un escalon de volante (tiempo al 63 % y sobreoscilacion).
Escribe transitorio_escalon.dat (t, r/r_ss a 30, 60 y 90 km/h) y
transitorio_iz.dat (Iz frente a tiempo al 63 % a 60 km/h) para pgfplots.

    m V (beta' + r) = Fyf + Fyr
    Iz r'           = a Fyf - b Fyr
    Fyf = Cf (delta - beta - a r / V),   Fyr = Cr (-beta + b r / V)

Datos de entrada
----------------
Masa, reparto y batalla: hoja Fusal calcs (375 kg con piloto, 40/60, 1530 mm).
Rigidez de deriva por rueda: la de las curvas SINTETICAS del capitulo 8,
interpolada a la carga estatica de cada rueda. Momento de inercia de guinada:
estimado como Iz = m a b (indice dinamico 1), ILUSTRATIVO hasta medirlo.
Delta es el angulo de rueda, no el de volante.

Limitaciones
------------
Lineal: vale lejos del limite (aceleraciones laterales moderadas). Sin
transferencia de carga, sin elasticidades de suspension ni de direccion, sin
retraso del neumatico (longitud de relajacion).

Uso
---
    python transitorio.py

Requiere numpy.
"""

import math
import numpy as np

G = 9.81
M = 375.0
L = 1.530
FR_DEL = 0.40                 # fraccion de peso delante
A = (1 - FR_DEL) * L          # cdg -> eje delantero
B = FR_DEL * L                # cdg -> eje trasero
IZ = M * A * B                # ILUSTRATIVO

# rigidez de deriva por rueda (N/grado) de las curvas sinteticas del cap. 8
FZ_TAB = [500.0, 1000.0, 1500.0, 2000.0]
CA_TAB = [455.0, 784.0, 1009.0, 1148.0]


def c_rueda(fz):
    return float(np.interp(fz, FZ_TAB, CA_TAB)) * 180.0 / math.pi  # N/rad


FZ_F = M * G * FR_DEL / 2
FZ_R = M * G * (1 - FR_DEL) / 2
CF = 2 * c_rueda(FZ_F)       # N/rad por eje
CR = 2 * c_rueda(FZ_R)


def matrices(V, iz=IZ, cf=CF, cr=CR):
    a11 = -(cf + cr) / (M * V)
    a12 = -1 - (cf * A - cr * B) / (M * V * V)
    a21 = -(cf * A - cr * B) / iz
    a22 = -(cf * A * A + cr * B * B) / (iz * V)
    Am = np.array([[a11, a12], [a21, a22]])
    Bm = np.array([cf / (M * V), cf * A / iz])
    return Am, Bm


def escalon(V, iz=IZ, tmax=1.0, dt=1e-4):
    Am, Bm = matrices(V, iz)
    x = np.zeros(2)
    ts, rs = [], []
    t = 0.0
    while t <= tmax:
        ts.append(t); rs.append(x[1])
        # Runge-Kutta 4 con delta = 1 rad (lineal: se normaliza despues)
        k1 = Am @ x + Bm
        k2 = Am @ (x + 0.5 * dt * k1) + Bm
        k3 = Am @ (x + 0.5 * dt * k2) + Bm
        k4 = Am @ (x + dt * k3) + Bm
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += dt
    rss = -np.linalg.solve(Am, Bm)[1]
    return np.array(ts), np.array(rs) / rss, rss


def t63(ts, rn):
    i = int(np.argmax(rn >= 0.632))
    return ts[i]


def main():
    kus = (FZ_F * 2 / CF - FZ_R * 2 / CR)          # rad por g (W/C)
    print("Iz = {:.0f} kg m2 (estimado m a b)".format(IZ))
    print("Rigidez de eje: delante {:.0f} N/grado, detras {:.0f} N/grado".format(
        CF * math.pi / 180, CR * math.pi / 180))
    print("Gradiente de subviraje Kus = {:+.3f} grado/g".format(math.degrees(kus)))
    if kus < 0:
        vc = math.sqrt(G * L / -kus)
        print("  sobrevirador: velocidad critica {:.0f} km/h".format(vc * 3.6))
    print("\n  V      wn     zeta   r/delta   t63   sobreosc.")
    res = {}
    for vk in (30, 60, 90):
        V = vk / 3.6
        Am, _ = matrices(V)
        ev = np.linalg.eigvals(Am)
        wn = math.sqrt(abs(np.prod(ev).real))
        zeta = -np.sum(ev).real / (2 * wn)
        ts, rn, rss = escalon(V)
        res[vk] = rn
        print(" {:3d}  {:5.2f}Hz  {:5.2f}  {:6.2f} 1/s  {:4.0f}ms  {:4.1f} %".format(
            vk, wn / (2 * math.pi), zeta, rss, t63(ts, rn) * 1e3, (rn.max() - 1) * 100))
    with open("transitorio_escalon.dat", "w") as f:
        f.write("t r30 r60 r90\n")
        for k in range(0, len(ts), 50):
            f.write("{:.3f} {:.4f} {:.4f} {:.4f}\n".format(
                ts[k], res[30][k], res[60][k], res[90][k]))
    print("\nEfecto de Iz a 60 km/h:")
    with open("transitorio_iz.dat", "w") as f:
        f.write("iz t63\n")
        for fac in np.arange(0.6, 1.41, 0.1):
            ts, rn, _ = escalon(60 / 3.6, iz=IZ * fac)
            f.write("{:.0f} {:.1f}\n".format(IZ * fac, t63(ts, rn) * 1e3))
            if abs(fac - 0.8) < 1e-6 or abs(fac - 1.0) < 1e-6 or abs(fac - 1.2) < 1e-6:
                print("  Iz {:.0f}: t63 = {:.0f} ms".format(IZ * fac, t63(ts, rn) * 1e3))


if __name__ == "__main__":
    main()
