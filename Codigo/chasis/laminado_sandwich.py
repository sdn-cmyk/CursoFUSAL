"""
Laminado de fibra de carbono y panel sandwich: ordenes de magnitud.
Curso de Ingenieria FUSAL - capitulo 28.

Que hace
--------
1. Teoria clasica de laminados (minima): rigidez en el plano E_x de laminados
   unidireccional, cruzado y cuasi-isotropo a partir de las propiedades de una
   lamina, y rigidez especifica E/rho frente a acero y aluminio.
2. Panel sandwich de caras finas: rigidez a flexion por unidad de ancho
       D/b = Ef*tf*d^2/2 + Ef*tf^3/6     (se desprecia la flexion del nucleo)
   con d = hc + tf (distancia entre planos medios de las caras), masa por area,
   y ANCHO EQUIVALENTE: ancho de panel cuyo EI iguala el de un tubo de acero
   25,4 x 1,6 mm. Escribe sandwich_ei.dat (columnas: hc, b_eq_tf05, b_eq_tf10,
   m_tf05, m_tf10) que lee pgfplots en el curso.
3. Flecha en flexion en tres puntos con y sin cortante del nucleo:
       delta = F L^3/(48 EI) + F L/(4 S),     S = Gc*b*d

Datos de entrada
----------------
LAS PROPIEDADES DE LA LAMINA Y DEL NUCLEO SON VALORES TIPICOS ILUSTRATIVOS DE
LA BIBLIOGRAFIA. Sustituirlos por los de la ficha del proveedor y, sobre todo,
por los resultados de las probetas del equipo.

Limitaciones
------------
Laminas ortotropas en tension plana, sin interlaminar, sin criterios de fallo,
sin efecto de la temperatura ni de la humedad. El panel sandwich se trata como
viga de caras finas con nucleo que solo trabaja a cortante.

Uso
---
    python laminado_sandwich.py

Requiere numpy. Unidades: mm, N, MPa (salvo donde se indique).
"""

import math
import numpy as np

# --- Lamina unidireccional (TIPICO, ILUSTRATIVO) ---------------------------
E1, E2, G12, NU12 = 128000.0, 9000.0, 5000.0, 0.30   # MPa
RHO_LAM = 1.55e-6                                    # kg/mm3 (1550 kg/m3)
TPLY = 0.25                                          # mm por lamina curada

# --- Materiales de referencia ----------------------------------------------
E_ACERO, RHO_ACERO = 210000.0, 7.85e-6
E_AL, RHO_AL = 70000.0, 2.70e-6

# --- Nucleo (TIPICO, ILUSTRATIVO): panal de aluminio / Nomex ~ 50 kg/m3 -----
RHO_NUCLEO = 50e-9      # kg/mm3
GC = 40.0               # MPa, modulo de cortante del nucleo (ILUSTRATIVO)


def q_reducida():
    nu21 = NU12 * E2 / E1
    d = 1.0 - NU12 * nu21
    return np.array([[E1 / d, NU12 * E2 / d, 0.0],
                     [NU12 * E2 / d, E2 / d, 0.0],
                     [0.0, 0.0, G12]])


def q_girada(theta_deg):
    c, s = math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))
    T = np.array([[c * c, s * s, 2 * c * s],
                  [s * s, c * c, -2 * c * s],
                  [-c * s, c * s, c * c - s * s]])
    R = np.diag([1.0, 1.0, 2.0])
    Q = q_reducida()
    return np.linalg.inv(T) @ Q @ R @ T @ np.linalg.inv(R)


def ex_laminado(angulos):
    """Modulo en el plano E_x (MPa) de un laminado de laminas de espesor TPLY."""
    t = TPLY * len(angulos)
    A = sum(q_girada(a) * TPLY for a in angulos)
    return (A[0, 0] * A[1, 1] - A[0, 1] ** 2) / (A[1, 1] * t)


def ei_por_ancho(ef, tf, hc):
    """Rigidez a flexion por unidad de ancho, N mm2/mm (caras finas)."""
    d = hc + tf
    return ef * tf * d * d / 2.0 + ef * tf**3 / 6.0


def main():
    print("1) Rigidez en el plano y rigidez especifica")
    lams = [("Unidireccional [0]4", [0, 0, 0, 0]),
            ("Cruzado [0/90]s", [0, 90, 90, 0]),
            ("Cuasi-isotropo [0/45/-45/90]s", [0, 45, -45, 90, 90, -45, 45, 0])]
    print("{:32s} {:>8} {:>10}".format("material", "E [GPa]", "E/rho"))
    print("{:32s} {:8.0f} {:10.1f}".format("Acero", E_ACERO / 1e3, E_ACERO / RHO_ACERO / 1e9))
    print("{:32s} {:8.0f} {:10.1f}".format("Aluminio", E_AL / 1e3, E_AL / RHO_AL / 1e9))
    ex_qi = None
    for nombre, ang in lams:
        ex = ex_laminado(ang)
        if "Cuasi" in nombre:
            ex_qi = ex
        print("{:32s} {:8.1f} {:10.1f}".format(nombre, ex / 1e3, ex / RHO_LAM / 1e9))
    print("   (E/rho en MN m/kg)\n")

    print("2) Panel sandwich: ancho equivalente a un tubo 25,4 x 1,6")
    D, t = 25.4, 1.6
    I_tubo = math.pi / 64.0 * (D**4 - (D - 2 * t) ** 4)
    EI_tubo = E_ACERO * I_tubo
    print("   EI tubo = {:.3e} N mm2 = {:.0f} N m2".format(EI_tubo, EI_tubo / 1e6))
    print("   E_x laminado cuasi-isotropo = {:.1f} GPa".format(ex_qi / 1e3))
    caras = [0.5, 1.0]   # mm de espesor de cada cara (2 y 4 laminas)
    with open("sandwich_ei.dat", "w") as f:
        f.write("hc b_eq_tf05 b_eq_tf10 m_tf05 m_tf10\n")
        print("{:>6} {:>12} {:>12} {:>10} {:>10}".format("hc", "b_eq(0,5)", "b_eq(1,0)", "m(0,5)", "m(1,0)"))
        for hc in [x * 0.5 for x in range(0, 41)]:
            fila = [hc]
            ms = []
            for tf in caras:
                beq = EI_tubo / ei_por_ancho(ex_qi, tf, hc)
                fila.append(beq)
                ms.append(2 * tf * RHO_LAM * 1e6 + hc * RHO_NUCLEO * 1e6)  # kg/m2
            f.write("{:.2f} {:.2f} {:.2f} {:.3f} {:.3f}\n".format(fila[0], fila[1], fila[2], ms[0], ms[1]))
            if hc in (0.0, 5.0, 10.0, 15.0, 20.0):
                print("{:6.1f} {:12.1f} {:12.1f} {:10.2f} {:10.2f}".format(hc, fila[1], fila[2], ms[0], ms[1]))

    print("\n3) Flexion en tres puntos: peso del cortante (hc = 10, tf = 0,5, b = 275, L = 400)")
    hc, tf, b, L = 10.0, 0.5, 275.0, 400.0
    d = hc + tf
    EI = b * ei_por_ancho(ex_qi, tf, hc)
    S = GC * b * d
    db = L**3 / (48.0 * EI)      # mm/N
    ds = L / (4.0 * S)           # mm/N
    print("   EI = {:.3e} N mm2, S = {:.0f} N".format(EI, S))
    print("   flecha por flexion = {:.5f} mm/N, por cortante = {:.5f} mm/N, cortante = {:.1f} %".format(
        db, ds, 100.0 * ds / (db + ds)))
    print("   EI aparente si se ignora el cortante = {:.3e} ({:.0f} % del real)".format(
        L**3 / (48.0 * (db + ds)), 100.0 * db / (db + ds)))


if __name__ == "__main__":
    main()
