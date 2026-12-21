"""
Ventana de precarga y par de apriete de una rotula en doble cortadura.
Curso de Ingenieria FUSAL - capitulo 20.

Que hace
--------
1. Calcula la precarga MAXIMA que admite el apilamiento
   chapa - espaciador - esfera - espaciador - chapa: la menor entre la del
   tornillo, la del espaciador contra la esfera y la de la orejeta.
2. Calcula la precarga MINIMA: la que evita que se separen las caras con la
   componente axial de la carga y la que evita que la esfera gire sobre el
   tornillo.
3. Estrecha la ventana con la dispersion de la llave dinamometrica, elige una
   precarga y da el par, con la formula corta (K) y con la de la VDI 2230.
4. Comprueba el tornillo a cortadura y a flexion como si la precarga se
   hubiese perdido, que es el caso que de verdad lo carga.

Uso
---
    python precarga_rotula.py

No requiere nada fuera de la biblioteca estandar. La carga es la del brazo
delantero del trapecio inferior de cargas_esquina.py; las cotas de la rotula
son de catalogo (serie K) y las del apilamiento son GENERICAS: hay que
sustituirlas por las nuestras.
"""

from math import atan, cos, pi, radians, sin, sqrt, tan

# --- Carga --------------------------------------------------------------
F_BRAZO = 5164.0      # N, axial del brazo (envolvente, sin coeficiente)
PSI = 15.0            # grados entre el brazo y el plano normal al tornillo

# --- Tornillo M8 8.8 ----------------------------------------------------
D, PASO, D2, AT = 8.0, 1.25, 7.188, 36.6    # mm, mm, mm, mm2
SP, SY_TORNILLO = 600.0, 640.0              # MPa
FRACCION_SP = 0.75

# --- Rotula y apilamiento -----------------------------------------------
D_ESFERA, B_ESFERA = 15.875, 12.0           # mm, diametro y ancho
D_TALADRO = 8.2                             # mm, espaciador y orejeta
D_BASE_ESP = 14.0                           # mm, base ancha del espaciador
G_ESP = 4.0                                 # mm, longitud del espaciador
T_OREJETA = 3.0                             # mm
SY_OREJETA = 180.0                          # MPa, acero SOLDADO (T3.2.4)
D_ARANDELA, D_TAL_ARANDELA = 16.0, 8.4      # mm
D_CABEZA = 11.6                             # mm, apoyo sin arandela

ESPACIADORES = [("6082-T6", 250.0), ("7075-T6", 500.0),
                ("17-4PH H900", 1170.0)]    # limite elastico, MPa

# --- Rozamiento, coeficientes e incertidumbre ---------------------------
MU_ROTULA = 0.08      # forro de PTFE
MU_CARA = 0.15        # espaciador contra esfera, en seco
SF = 1.5              # aplastamiento
S_MIN = 1.5           # sobre la precarga minima
EPS = 0.25            # dispersion de la precarga a par controlado
K = 0.18              # tornilleria zincada
T_P = 1.5             # N.m, par de frenado medido (EJEMPLO: medirlo)
F_ELEGIDA = 7500.0    # N


def corona(dext, dint):
    return pi * (dext ** 2 - dint ** 2) / 4.0


def cara_plana(d_esfera, ancho):
    """Diametro de la cara plana de una esfera truncada a un ancho dado."""
    return sqrt(d_esfera ** 2 - ancho ** 2)


def precarga_maxima(sy_esp):
    dk = cara_plana(D_ESFERA, B_ESFERA)
    return {
        "tornillo": FRACCION_SP * SP * AT,
        "espaciador": sy_esp / SF * corona(dk, D_TALADRO),
        "orejeta (arandela)": SY_OREJETA / SF * corona(D_ARANDELA,
                                                       D_TAL_ARANDELA),
        "orejeta (espaciador)": SY_OREJETA / SF * corona(D_BASE_ESP,
                                                         D_TALADRO),
    }


def precarga_minima():
    dk = cara_plana(D_ESFERA, B_ESFERA)
    f_ax = F_BRAZO * sin(radians(PSI))
    f_rad = F_BRAZO * cos(radians(PSI))
    r_m = (dk + D_TALADRO) / 4.0
    return {
        "separacion": S_MIN * f_ax,
        "giro de la esfera": S_MIN * MU_ROTULA * f_rad * D_ESFERA
                             / (4.0 * MU_CARA * r_m),
    }


def par_corto(f_i, k=K):
    return k * f_i * D / 1000.0 + T_P


def par_vdi(f_i, mu_g, mu_k):
    d_km = (D_CABEZA + D_TAL_ARANDELA) / 2.0
    brazo = (PASO / (2 * pi), 0.577 * D2 * mu_g, d_km / 2 * mu_k)
    return [f_i * b / 1000.0 for b in brazo], sum(brazo) / D


def main():
    dk = cara_plana(D_ESFERA, B_ESFERA)
    print(f"cara plana de la esfera d_k = {dk:.2f} mm, "
          f"contacto = {corona(dk, D_TALADRO):.1f} mm2")
    minimos = precarga_minima()
    f_min = max(minimos.values())
    for nombre, valor in minimos.items():
        print(f"  minima, {nombre:20s}: {valor:7.0f} N")

    for nombre, sy in ESPACIADORES:
        maximos = precarga_maxima(sy)
        f_max = min(maximos.values())
        limita = min(maximos, key=maximos.get)
        abajo, arriba = f_min / (1 - EPS), f_max / (1 + EPS)
        estado = "VALE" if arriba >= abajo else "NO HAY VENTANA"
        print(f"\nespaciador {nombre}: limita {limita}")
        for n, v in maximos.items():
            print(f"  maxima, {n:20s}: {v:7.0f} N")
        print(f"  ventana ideal    {f_min:7.0f} a {f_max:7.0f} N")
        print(f"  con dispersion   {abajo:7.0f} a {arriba:7.0f} N  {estado}")

    print(f"\nprecarga elegida {F_ELEGIDA:.0f} N")
    print(f"  par (K = {K}) : {par_corto(F_ELEGIDA):5.1f} N.m "
          f"(incluye {T_P} de frenado)")
    for mu in (0.08, 0.10, 0.12, 0.14, 0.16):
        partes, k_eq = par_vdi(F_ELEGIDA, mu, mu)
        total = sum(partes)
        print(f"  VDI mu = {mu:.2f} : {total + T_P:5.1f} N.m, "
              f"K equivalente {k_eq:.3f}, reparto "
              + " / ".join(f"{100*p/total:.0f} %" for p in partes))
    # comprobacion: K = tan(...) exacta para la rosca, sin linealizar
    mu = 0.12
    phi, rho = atan(PASO / (pi * D2)), atan(mu / cos(radians(30)))
    exacto = (D2 / 2 * tan(phi + rho)
              + (D_CABEZA + D_TAL_ARANDELA) / 4 * mu) / D
    print(f"  K exacta con mu = 0.12: {exacto:.3f}")

    par_tabla = 0.20 * FRACCION_SP * SP * AT * D / 1000
    print(f"  par de tabla M8 8.8 en seco: {par_tabla:.1f} N.m, presion en "
          f"el espaciador {FRACCION_SP*SP*AT/corona(dk, D_TALADRO):.0f} MPa")

    f_rad = F_BRAZO * cos(radians(PSI))
    tau = f_rad / 2 / (pi * D ** 2 / 4)
    m = f_rad / 2 * (T_OREJETA / 2 + G_ESP + B_ESFERA / 4)
    sigma = m / (pi * D ** 3 / 32)
    print("\ntornillo sin precarga")
    print(f"  cortadura {tau:5.0f} MPa, n = {0.577*SY_TORNILLO/tau:.1f}")
    print(f"  flexion   {sigma:5.0f} MPa, n = {SY_TORNILLO/sigma:.2f}")

    print("\nprecarga maxima por metrica (N): tornillo, y espaciador por material")
    for nom, d, at, desf, b, dt in (("M6", 6, 20.1, 12.7, 9.0, 6.2),
                                    ("M8", 8, 36.6, 15.875, 12.0, 8.2),
                                    ("M10", 10, 58.0, 19.05, 14.0, 10.2)):
        c = cara_plana(desf, b)
        a = corona(c, dt)
        print(f"  {nom:4s} dk={c:5.2f} A={a:5.1f}  {0.75*SP*at:6.0f}  "
              + "  ".join(f"{sy/SF*a:6.0f}" for _, sy in ESPACIADORES))


if __name__ == "__main__":
    main()
