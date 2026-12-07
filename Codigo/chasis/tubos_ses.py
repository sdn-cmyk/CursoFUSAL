"""
Tubos de chasis frente a la tabla de minimos del reglamento.
Curso de Ingenieria FUSAL - capitulo 24.

Que hace
--------
Para cada tubo candidato (diametro exterior D y espesor t) calcula el area A,
el momento de inercia I y la masa por metro, y comprueba si cumple las tres
condiciones de cada fila de la tabla de tubos minimos del reglamento
(FS Rules 2026, T3.2.1): espesor minimo, area minima e inercia minima.

    A = pi/4 (D^2 - d^2)        I = pi/64 (D^4 - d^4)        d = D - 2 t

Tambien comprueba que los tubos de referencia (25,4 x 1,6 y 25,4 x 1,2)
reproducen exactamente los minimos de las filas segunda y tercera.

Limitaciones
------------
Solo comprueba la tabla de tubos. No comprueba nada de geometria (angulos de
arcos, alturas del impacto lateral...), que se verifica en el CAD, ni las
propiedades del material, que salen del certificado del proveedor.
Los valores de la tabla son los de la edicion 2026: ACTUALIZAR cada temporada.

Uso
---
    python tubos_ses.py

No requiere nada fuera de la biblioteca estandar. Longitudes en mm.
"""

import math

RHO = 7850.0  # kg/m3, acero

# Filas de la tabla 4 del reglamento: (nombre, espesor min mm, area min mm2,
# inercia min mm4)
FILAS = [
    ("Arcos",    2.0, 173.0, 11320.0),
    ("Impacto",  1.2, 119.0,  8509.0),
    ("Soporte",  1.2,  91.0,  6695.0),
]

# Tubos candidatos (D, t) en mm. Anade aqui los que tenga el proveedor.
CANDIDATOS = [
    (25.4, 1.2), (25.4, 1.6), (25.0, 1.5), (28.0, 1.5),
    (30.0, 1.5), (35.0, 1.2), (25.4, 2.4), (30.0, 2.0),
]


def propiedades(D, t):
    """Area (mm2), inercia (mm4) y masa lineal (kg/m) de un tubo circular."""
    d = D - 2.0 * t
    A = math.pi / 4.0 * (D**2 - d**2)
    I = math.pi / 64.0 * (D**4 - d**4)
    m = A * 1e-6 * RHO  # A en m2
    return A, I, m


def cumple(D, t, fila):
    """True si el tubo cumple las tres condiciones de una fila."""
    _, tmin, Amin, Imin = fila
    A, I, _ = propiedades(D, t)
    # Los minimos del reglamento estan redondeados a la unidad: el tubo de
    # referencia (25,4 x 1,6, por ejemplo, con I = 8508,8) tiene que pasar.
    return t >= tmin - 1e-9 and round(A) >= Amin and round(I) >= Imin


def main():
    # Comprobacion previa: los tubos de referencia dan los minimos de la tabla.
    for D, t, fila in [(25.4, 1.6, FILAS[1]), (25.4, 1.2, FILAS[2])]:
        A, I, _ = propiedades(D, t)
        assert abs(A - fila[2]) < 1.0 and abs(I - fila[3]) < 1.0, (D, t, A, I)
    print("Comprobacion: 25,4x1,6 y 25,4x1,2 reproducen la tabla de minimos.\n")

    cab = "{:>6} {:>5} {:>8} {:>8} {:>6}  {:>6} {:>8} {:>8}"
    print(cab.format("D", "t", "A", "I", "kg/m", "Arcos", "Impacto", "Soporte"))
    for D, t in CANDIDATOS:
        A, I, m = propiedades(D, t)
        c = ["si" if cumple(D, t, f) else "no" for f in FILAS]
        print(cab.format("{:.1f}".format(D), "{:.1f}".format(t),
                         "{:.1f}".format(A), "{:.0f}".format(I),
                         "{:.2f}".format(m), *c))


if __name__ == "__main__":
    main()
