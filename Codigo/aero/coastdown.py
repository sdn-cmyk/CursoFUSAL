"""
Ensayo de deceleracion libre (coastdown): obtener CdA y la resistencia a la
rodadura a partir de la velocidad frente al tiempo.
Curso de Ingenieria FUSAL - capitulo 37.

Que hace
--------
El coche, en recta y sin traccion ni frenos, decelera por la resistencia
aerodinamica y la de rodadura:

    m_eq dv/dt = -(F0 + 1/2 rho CdA v^2)

donde m_eq incluye la inercia de las ruedas y de la transmision. Se ajusta
dv/dt frente a v^2 con una recta: la pendiente da CdA y la ordenada F0.
Sin fichero de entrada genera un ensayo SINTETICO con ruido (CdA 0,66 m2,
F0 = 0,02 m g) y lo vuelve a ajustar, para comprobar el metodo antes de ir a
pista. Escribe coastdown.dat (t, v medida, v ajustada).

Uso
---
    python coastdown.py                 # ensayo sintetico
    python coastdown.py fichero.csv     # columnas t (s), v (km/h)

Limitaciones
------------
Recta llana y sin viento: se hacen pasadas en los dos sentidos y se promedian.
La masa equivalente hay que conocerla (masa + inercia de ruedas y transmision
reducida a la rueda); aqui se toma un 3 % mayor que la masa. Requiere numpy.
"""

import sys
import numpy as np

RHO = 1.225
G = 9.81
M = 375.0
M_EQ = 1.03 * M


def sintetico(cda=0.66, crr=0.02, v0=100 / 3.6, dt=0.1, ruido=0.15):
    rng = np.random.default_rng(1)
    t, v = [0.0], [v0]
    while v[-1] > 20 / 3.6:
        a = -(crr * M * G + 0.5 * RHO * cda * v[-1] ** 2) / M_EQ
        v.append(v[-1] + a * dt)
        t.append(t[-1] + dt)
    t = np.array(t)
    v = np.array(v) + rng.normal(0, ruido / 3.6, len(v))
    return t, v


def ajustar(t, v, ventana=11):
    # suavizado de la velocidad antes de derivar (media movil centrada)
    k = np.ones(ventana) / ventana
    vs = np.convolve(v, k, mode='same')
    a = np.gradient(vs, t)
    sl = slice(ventana, len(t) - ventana)
    A = np.vstack([vs[sl] ** 2, np.ones_like(vs[sl])]).T
    m, c = np.linalg.lstsq(A, a[sl], rcond=None)[0]
    cda = -2 * m * M_EQ / RHO
    f0 = -c * M_EQ
    return cda, f0


def main():
    if len(sys.argv) > 1:
        d = np.loadtxt(sys.argv[1], delimiter=',', skiprows=1)
        t, v = d[:, 0], d[:, 1] / 3.6
    else:
        t, v = sintetico()
        print("Ensayo sintetico: CdA real 0,66 m2, F0 real {:.0f} N".format(0.02 * M * G))
    cda, f0 = ajustar(t, v)
    print("Ajuste: CdA = {:.3f} m2, F0 = {:.0f} N (Crr equivalente {:.3f})".format(
        cda, f0, f0 / (M * G)))
    # curva ajustada integrando con los parametros obtenidos
    va = [v[0]]
    for i in range(1, len(t)):
        a = -(f0 + 0.5 * RHO * cda * va[-1] ** 2) / M_EQ
        va.append(va[-1] + a * (t[i] - t[i - 1]))
    with open("coastdown.dat", "w") as f:
        f.write("t v va\n")
        for i in range(0, len(t), 2):
            f.write("{:.2f} {:.2f} {:.2f}\n".format(t[i], v[i] * 3.6, va[i] * 3.6))


if __name__ == "__main__":
    main()
