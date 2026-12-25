"""
Simulacion de vuelta cuasi-estacionaria de masa puntual.
Curso de Ingenieria FUSAL - capitulos 13, 33, 47 y 52.

Que hace
--------
Calcula el tiempo de vuelta de un coche de masa puntual sobre un circuito
formado por rectas y curvas de radio constante, con el metodo clasico de tres
pasadas:
  1. velocidad limite en cada punto por agarre lateral (con carga
     aerodinamica): m v^2 / R = mu (m g + 1/2 rho ClA v^2);
  2. pasada hacia delante limitada por traccion (par motor, potencia, agarre
     del eje trasero y circulo de friccion);
  3. pasada hacia atras limitada por frenada (agarre de las cuatro ruedas y
     resistencia aerodinamica).
Ademas: diagrama GGV, prueba de aceleracion (75 m), skidpad, energia en la
rueda por vuelta y SENSIBILIDADES (segundos por kg, por m2 de ClA...).

Escribe en esta carpeta:
  vuelta_perfil.dat     s, v (km/h) del circuito de referencia
  vuelta_ggv.dat        ay maximo frente a v, con y sin aero
  vuelta_relacion.dat   barrido de relacion de transmision
  vuelta_aero.dat       barrido de ClA a eficiencia constante
  vuelta_relacion_pico.dat  el barrido de relacion con el par pico de la ficha
y compara las dos hipotesis de par, de agarre y de CdA que circulan por los
documentos del equipo (funcion comparar_datos).

Datos de entrada
----------------
Los del coche salen de la hoja Fusal calcs (TVSD 2026): 300 kg sin piloto,
piloto 75 kg, reparto 40/60, cdg 300 mm, batalla 1530 mm, motor 80 kW con
5600 rpm, cadena 14/55, rueda de 478 mm, aero 400 N de carga y 200 N de
resistencia a 80 km/h. EL COEFICIENTE DE AGARRE (1,4) ES UN VALOR SUPUESTO,
coherente con el skidpad del capitulo 9: no esta medido. El circuito es
SINTETICO, con proporciones de autocross de Formula Student.

Limitaciones
------------
Masa puntual: sin transferencia de carga lateral, sin dinamica de guinada,
sin neumatico (un solo mu constante), sin limitacion termica ni de bateria.
Da sensibilidades fiables y tiempos absolutos solo orientativos (cap. 13).

Uso
---
    python simulacion_vuelta.py

Requiere numpy.
"""

import math
import numpy as np

G = 9.81
RHO = 1.225

BASE = dict(
    m=300.0 + 75.0,      # kg, coche + piloto
    mu=1.4,              # SUPUESTO (cap. 9): skidpad pendiente de medir
    rr=0.60,             # fraccion de masa en el eje trasero
    hcg=0.300,           # m
    L=1.530,             # m, batalla
    ClA=1.32,            # m2  (400 N a 80 km/h)
    CdA=0.66,            # m2  (200 N a 80 km/h)
    aero_bal=0.45,       # fraccion de carga aero delante
    P=80e3,              # W, potencia pico
    T_mot=136.4,         # N m, par motor (80 kW a 5600 rpm)
    rpm_max=5600.0,
    i=55.0 / 14.0,       # relacion piñon-corona
    eta=0.95,            # rendimiento de la transmision
    r=0.239,             # m, radio de rueda
    crr=0.02,            # resistencia a la rodadura
)


# El 136,4 N m de la hoja es P / w_max: el par que queda a 5600 rpm, no el par
# maximo. La ficha del AXM2 (Beyond Motors) da 180 N m de pico y 120 N m en
# continuo; con 80 kW el par cae a partir de 4244 rpm. El HV-550 da 390 A rms
# de pico y el AXM2 de media tension pide 380 A para 180 N m, asi que la
# pareja llega, pero solo unos segundos. FALTA la curva medida en banco.
T_PICO_FICHA = 180.0


def comparar_datos(p):
    """Tiempos con cada combinacion de datos que aparece en los documentos."""
    casos = [
        ("hoja: 136,4 N m, mu 1,4, CdA 0,66", {}),
        ("ficha: 180 N m", dict(T_mot=T_PICO_FICHA)),
        ("ficha y 74 kW en el eje", dict(T_mot=T_PICO_FICHA, P=74e3)),
        ("ficha y CdA 1,2", dict(T_mot=T_PICO_FICHA, CdA=1.2)),
        ("hoja y CdA 1,2", dict(CdA=1.2)),
        ("ficha y mu 1,9", dict(T_mot=T_PICO_FICHA, mu=1.9)),
        ("hoja y mu 1,9", dict(mu=1.9)),
        ("ficha e i = 38/14", dict(T_mot=T_PICO_FICHA, i=38.0 / 14.0)),
        ("hoja e i = 38/14", dict(i=38.0 / 14.0)),
        ("ficha, sin aero", dict(T_mot=T_PICO_FICHA, ClA=0.0, CdA=0.40,
                                 m=p['m'] - 33.0)),
    ]
    print("\nComparacion de datos en conflicto:")
    for nombre, cambios in casos:
        q = dict(p, **cambios)
        t, E, Ltot = resolver(q)
        print("  {:36s} vuelta {:.2f} s, 75 m {:.2f} s, skidpad {:.2f} s, "
              "{:.0f} Wh/km".format(nombre, t, aceleracion_75(q)[0], skidpad(q),
                                    E / 3600 / (Ltot / 1000)))


def circuito():
    """Lista de tramos (longitud m, radio m; radio 0 = recta). Sintetico."""
    T = [
        (60, 0), (14, 9), (35, 0), (40, 22), (25, 0), (30, 15), (18, 0),
        (25, 12), (18, 0), (25, 12), (18, 0), (25, 12), (55, 0), (45, 30),
        (20, 0), (16, 9), (70, 0), (50, 25), (30, 0), (35, 18), (15, 0),
        (22, 10), (15, 0), (22, 10), (40, 0), (60, 40), (45, 0), (16, 9),
        (30, 0), (30, 20),
    ]
    return T


def malla(tramos, ds=0.5):
    s, R = [], []
    acc = 0.0
    for L, r in tramos:
        n = max(1, int(round(L / ds)))
        for k in range(n):
            s.append(acc + (k + 0.5) * L / n)
            R.append(r if r > 0 else 1e9)
        acc += L
    return np.array(s), np.array(R), acc


def fuerzas_aero(p, v):
    q = 0.5 * RHO * v * v
    return q * p['ClA'], q * p['CdA']


def v_curva(p, R):
    """Velocidad maxima en una curva de radio R con carga aero."""
    a = p['m'] / R - p['mu'] * 0.5 * RHO * p['ClA']
    if a <= 0:
        return 1e3
    return math.sqrt(p['mu'] * p['m'] * G / a)


def f_motor(p, v):
    """Fuerza en rueda disponible por el motor (N) y si hay limitador."""
    w_rueda = v / p['r']
    rpm = w_rueda * p['i'] * 60 / (2 * math.pi)
    if rpm >= p['rpm_max']:
        return 0.0
    F_par = p['T_mot'] * p['i'] * p['eta'] / p['r']
    F_pot = p['P'] * p['eta'] / max(v, 0.1)
    return min(F_par, F_pot)


def resolver(p, tramos=None, devolver_perfil=False):
    tramos = tramos or circuito()
    s, R, Ltot = malla(tramos)
    ds = s[1] - s[0]
    n = len(s)
    vlim = np.array([v_curva(p, r) for r in R])
    v_tope = p['rpm_max'] * 2 * math.pi / 60 / p['i'] * p['r']
    vlim = np.minimum(vlim, v_tope)
    # pasada hacia delante (vuelta lanzada: dos vueltas para coger velocidad)
    vf = np.zeros(n)
    v = vlim.min()
    for _ in range(2):
        for k in range(n):
            v = min(v, vlim[k])
            vf[k] = v
            L, D = fuerzas_aero(p, v)
            Fz = p['m'] * G + L
            ay = v * v / R[k]
            fy_usado = min(1.0, (p['m'] * ay) / (p['mu'] * Fz))
            Fx_agarre = p['mu'] * (p['rr'] * p['m'] * G + (1 - p['aero_bal']) * L) \
                * math.sqrt(max(0.0, 1 - fy_usado ** 2))
            Fx = min(f_motor(p, v), Fx_agarre) - D - p['crr'] * Fz
            a = Fx / p['m']
            v = math.sqrt(max(0.0, v * v + 2 * a * ds))
    # pasada hacia atras
    vb = np.zeros(n)
    v = vf[-1]
    for _ in range(2):
        for k in range(n - 1, -1, -1):
            v = min(v, vf[k])
            vb[k] = v
            L, D = fuerzas_aero(p, v)
            Fz = p['m'] * G + L
            ay = v * v / R[k]
            fy_usado = min(1.0, (p['m'] * ay) / (p['mu'] * Fz))
            Fx = p['mu'] * Fz * math.sqrt(max(0.0, 1 - fy_usado ** 2)) + D
            a = Fx / p['m']
            v = math.sqrt(v * v + 2 * a * ds)
    vv = np.minimum(vf, vb)
    t = float(np.sum(ds / np.maximum(vv, 0.5)))
    # energia mecanica de traccion en rueda (solo tramos que aceleran)
    E = 0.0
    for k in range(n - 1):
        v0, v1 = vv[k], vv[k + 1]
        L, D = fuerzas_aero(p, 0.5 * (v0 + v1))
        Fz = p['m'] * G + L
        F = p['m'] * (v1 * v1 - v0 * v0) / (2 * ds) + D + p['crr'] * Fz
        if F > 0:
            E += F * ds / p['eta']
    if devolver_perfil:
        return t, E, Ltot, s, vv
    return t, E, Ltot


def aceleracion_75(p):
    v, x, t, dt = 0.0, 0.0, 0.0, 1e-3
    while x < 75.0:
        L, D = fuerzas_aero(p, v)
        Fz_r = p['rr'] * p['m'] * G + (1 - p['aero_bal']) * L
        # transferencia longitudinal aproximada con la aceleracion del paso anterior
        F = min(f_motor(p, v), p['mu'] * Fz_r) - D - p['crr'] * (p['m'] * G + L)
        a = F / p['m']
        # correccion por transferencia: carga extra en el eje trasero m a h / L
        Fz_r += p['m'] * a * p['hcg'] / p['L']
        F = min(f_motor(p, v), p['mu'] * Fz_r) - D - p['crr'] * (p['m'] * G + L)
        a = F / p['m']
        v += a * dt
        x += v * dt
        t += dt
    return t, v


def skidpad(p, R=9.125):
    """Tiempo de una vuelta en un circulo de radio R (linea media del skidpad)."""
    v = v_curva(p, R)
    return 2 * math.pi * R / v


def main():
    p = dict(BASE)
    t, E, Ltot, s, vv = resolver(p, devolver_perfil=True)
    ta, va = aceleracion_75(p)
    tsk = skidpad(p)
    print("Caso base: vuelta {:.0f} m en {:.2f} s ({:.1f} km/h media)".format(
        Ltot, t, Ltot / t * 3.6))
    print("  energia en rueda por vuelta {:.0f} Wh ({:.0f} Wh/km)".format(
        E / 3600, E / 3600 / (Ltot / 1000)))
    print("  aceleracion 75 m: {:.2f} s (llega a {:.0f} km/h)".format(ta, va * 3.6))
    print("  skidpad (R = 9,125 m): {:.2f} s".format(tsk))
    v_tope = p['rpm_max'] * 2 * math.pi / 60 / p['i'] * p['r'] * 3.6
    print("  velocidad punta por limitador: {:.1f} km/h".format(v_tope))
    with open("vuelta_perfil.dat", "w") as f:
        f.write("s v\n")
        for k in range(0, len(s), 4):
            f.write("{:.1f} {:.2f}\n".format(s[k], vv[k] * 3.6))

    print("\nSensibilidades (dt de vuelta por cambio unitario):")
    sens = [
        ("masa", "m", 10.0, "s/kg"),
        ("ClA", "ClA", 0.2, "s/m2"),
        ("CdA", "CdA", 0.1, "s/m2"),
        ("mu", "mu", 0.05, "s/0,1 de mu"),
        ("par motor", "T_mot", 10.0, "s/(N m)"),
    ]
    for nombre, k, d, ud in sens:
        q = dict(p); q[k] = p[k] + d
        t2 = resolver(q)[0]
        dt = (t2 - t) / d
        if k == "mu":
            dt *= 0.1
        print("  {:18s} {:+.4f} {}".format(nombre, dt, ud))
    q = dict(p); q['P'] = 60e3
    print("  potencia 80 -> 60 kW: vuelta {:+.3f} s (con el par de la hoja, la"
          " potencia casi nunca limita)".format(resolver(q)[0] - t))

    # GGV simplificado: ay max frente a v, con y sin aero
    with open("vuelta_ggv.dat", "w") as f:
        f.write("v ay_aero ay_sin\n")
        for vk in range(10, 131, 5):
            v = vk / 3.6
            L, _ = fuerzas_aero(p, v)
            ay = p['mu'] * (p['m'] * G + L) / p['m'] / G
            f.write("{} {:.3f} {:.3f}\n".format(vk, ay, p['mu']))

    # barrido de relacion de transmision
    print("\nBarrido de relacion (cadena):")
    with open("vuelta_relacion.dat", "w") as f:
        f.write("i t_vuelta t_acel v_max\n")
        for i in np.arange(3.0, 5.51, 0.1):
            q = dict(p); q['i'] = float(i)
            tv = resolver(q)[0]
            tac = aceleracion_75(q)[0]
            vmax = q['rpm_max'] * 2 * math.pi / 60 / q['i'] * q['r'] * 3.6
            f.write("{:.2f} {:.3f} {:.3f} {:.1f}\n".format(i, tv, tac, vmax))
            if abs(i * 10 - round(i * 10)) < 1e-6 and round(i * 10) % 5 == 0:
                print("  i = {:.1f}: vuelta {:.2f} s, 75 m {:.2f} s, vmax {:.0f} km/h".format(
                    i, tv, tac, vmax))

    with open("vuelta_relacion_pico.dat", "w") as f:
        f.write("i t_vuelta t_acel\n")
        for i in np.arange(3.0, 5.51, 0.1):
            q = dict(p, i=float(i), T_mot=T_PICO_FICHA)
            tv, tac = resolver(q)[0], aceleracion_75(q)[0]
            f.write("{:.2f} {:.3f} {:.3f}\n".format(i, tv, tac))
            if round(i * 10) % 5 == 0:
                print("  180 N m, i = {:.1f}: vuelta {:.2f} s, 75 m {:.2f} s".format(i, tv, tac))

    comparar_datos(p)

    # barrido de ClA a eficiencia constante L/D = 2, sumando masa al paquete
    print("\nPaquete aero (L/D = 2, 25 kg por m2 de ClA, ilustrativo):")
    with open("vuelta_aero.dat", "w") as f:
        f.write("ClA t_vuelta\n")
        for cla in np.arange(0.0, 3.01, 0.25):
            q = dict(p)
            q['ClA'] = float(cla)
            q['CdA'] = 0.40 + cla / 2.0 * 0.5     # ILUSTRATIVO: coche base 0,40 m2
            q['m'] = 300.0 - 33.0 + 75.0 + 25.0 * cla
            tv = resolver(q)[0]
            f.write("{:.2f} {:.3f}\n".format(cla, tv))
            print("  ClA {:.2f}: vuelta {:.2f} s".format(cla, tv))


if __name__ == "__main__":
    main()
