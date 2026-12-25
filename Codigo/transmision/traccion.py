# -*- coding: utf-8 -*-
"""
traccion.py - Curva de fuerza de traccion frente a velocidad y comprobacion
de cadena y palier.

Que hace:
    Calcula, para la relacion de cadena del coche, la fuerza en rueda que
    limita cada cosa: el par del motor, la potencia, el agarre del eje
    trasero (con transferencia longitudinal) y el agarre tal como lo calcula
    la hoja del equipo (mu = 1,9 y reparto estatico). Compara ademas la
    traccion con distintas relaciones y comprueba cadena y palier.

Datos:
    Hoja 'Parameters' y 'Tractive system' de FUSAL Calcs (2026): masa 375 kg,
    reparto trasero 0,6, hcg 300 mm, batalla 1530 mm, piñon 14 / corona 55,
    paso 15,875 mm, rotura de cadena 26,5 kN, rendimiento 0,9506, radio
    0,239 m, par 136,4 N m (= 80 kW / 5600 rpm), palier tubo 30 x 2 mm.
    mu = 1,4 es el agarre supuesto en pista (ILUSTRATIVO, sin medir).

Limitaciones:
    Sin aerodinamica en el agarre (es la zona de baja velocidad la que
    importa), sin dinamica de rueda ni deslizamiento. El par de 136,4 N m es
    el de la hoja, no la curva real del motor.

Uso:
    python3 traccion.py   ->  traccion.dat  (v F_par F_pot F_agarre F_hoja)
"""
import math

M, G, RR, HCG, L = 375.0, 9.81, 0.6, 0.300, 1.530
R, ETA = 0.239, 0.9506
T_MOT, RPM_MAX, P = 136.4, 5600.0, 80e3
Z1, Z2, PASO, F_ROT = 14, 55, 15.875e-3, 26.5e3
MU_PISTA, MU_HOJA = 1.4, 1.9
I = Z2 / Z1
T_FICHA = 180.0   # N m, par pico de la ficha del AXM2 (Beyond Motors)


def f_agarre(mu):
    """Fuerza maxima del eje trasero con transferencia longitudinal."""
    return mu * M * G * RR / (1.0 - mu * HCG / L)


def f_motor(v, i=I, t=T_MOT):
    """Fuerza en rueda por par y por potencia; 0 por encima del limitador."""
    v_max = RPM_MAX * 2 * math.pi / 60 / i * R
    if v > v_max:
        return 0.0, 0.0
    f_par = t * i * ETA / R
    f_pot = P * ETA / max(v, 0.1)
    return f_par, f_pot


def main():
    fa = f_agarre(MU_PISTA)
    fh = MU_HOJA * M * G * RR
    with open("traccion.dat", "w") as f:
        f.write("v F_par F_pot F_agarre F_hoja\n")
        for k in range(1, 131):
            v = k / 3.6
            fp, fw = f_motor(v)
            f.write("{:d} {:.0f} {:.0f} {:.0f} {:.0f}\n".format(
                k, fp, min(fw, 9000), fa, min(fh, P * ETA / v)))
    t_nec = fa * R / (I * ETA)
    print("relacion {:.3f}".format(I))
    print("fuerza por par {:.0f} N | agarre mu 1,4 con transferencia {:.0f} N"
          " | hoja (mu 1,9 estatico) {:.0f} N".format(f_motor(1)[0], fa, fh))
    print("par motor necesario para llegar al agarre: {:.0f} N m".format(t_nec))
    fp = f_motor(1, t=T_FICHA)[0]
    print("con los {:.0f} N m de pico de la ficha: {:.0f} N en rueda, {:.0f} N m"
          " en el eje; 80 kW desde {:.0f} rpm".format(
              T_FICHA, fp, T_FICHA * I, P / T_FICHA * 30 / math.pi))
    # cadena
    dp = PASO / math.sin(math.pi / Z1)
    dc = PASO / math.sin(math.pi / Z2)
    fc = T_MOT / (dp / 2)
    print("diametros primitivos: pinon {:.2f} mm, corona {:.2f} mm".format(
        dp * 1e3, dc * 1e3))
    print("  (aprox. z p / pi: {:.2f} y {:.2f} mm)".format(
        Z1 * PASO / math.pi * 1e3, Z2 * PASO / math.pi * 1e3))
    print("tiro de cadena {:.0f} N -> coef. seguridad a rotura {:.1f}".format(
        fc, F_ROT / fc))
    print("  con {:.0f} N m: tiro {:.0f} N -> coef. {:.1f}".format(
        T_FICHA, T_FICHA / (dp / 2), F_ROT / (T_FICHA / (dp / 2))))
    v_cad = RPM_MAX * math.pi * dp / 60
    print("velocidad de cadena a 5600 rpm {:.1f} m/s; efecto poligonal"
          " {:.1f} %".format(v_cad, 100 * (1 - math.cos(math.pi / Z1))))
    # palier: tubo 30 x 2
    D, d = 30.0, 26.0
    wt = math.pi * (D ** 4 - d ** 4) / (16 * D)
    for nombre, t in [("par total de eje (hoja)", T_MOT * I),
                      ("par total de eje (ficha, 180 N m)", T_FICHA * I),
                      ("mitad (diferencial abierto)", T_MOT * I / 2),
                      ("agarre de una rueda, mu 1,4", fa / 2 * R)]:
        tau = t * 1e3 / wt
        print("palier, {}: {:.0f} N m -> tau {:.0f} MPa -> CS {:.2f}".format(
            nombre, t, tau, 0.577 * 750 / tau))


if __name__ == "__main__":
    main()
