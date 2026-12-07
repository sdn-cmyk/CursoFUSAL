"""
Tolerancias de fabricacion y precision de los anclajes de suspension.
Curso de Ingenieria FUSAL - capitulo 29.

Que hace
--------
1. Sensibilidad de primer orden: un error d (mm) en la posicion transversal de
   un anclaje de un brazo de longitud L (mm) inclina el brazo un angulo
   atan(d / L). Escribe error_angular.dat (columnas: L, err_1mm, err_05mm) para
   pgfplots, con el error en grados.
2. Cadena de tolerancias por raiz de la suma de cuadrados (RSS) frente a la suma
   aritmetica del peor caso, para un reparto de errores de ejemplo.
3. Orden de magnitud de la contraccion de un cordon: dL = alpha * dT * w, con w el
   ancho de la zona que se contrae. Es una COTA SUPERIOR TEORICA (contraccion
   libre); en un conjunto soldado la restriccion y la secuencia mandan.

Datos de entrada
----------------
LOS ERRORES DE LA CADENA SON ILUSTRATIVOS. Sustituirlos por los que mida el
equipo en su propio utillaje (cortes, ajuste, utillaje, distorsion).

Limitaciones
------------
El modelo de sensibilidad es de primer orden y de un solo extremo del brazo: la
cinematica real (camber, convergencia, bump steer) se obtiene con el modelo
multicuerpo de la suspension. Aqui solo se decide el orden de magnitud.

Uso
---
    python tolerancias_anclajes.py

No requiere nada fuera de la biblioteca estandar. Longitudes en mm.
"""

import math

ALPHA = 12e-6     # 1/K, dilatacion termica del acero
DT = 1480.0       # K, de la temperatura de fusion (~1500 C) a la ambiente (~20 C)

# Cadena de errores (desviacion tipica estimada, mm) - ILUSTRATIVO
CADENA = [
    ("Longitud de corte de los tubos", 0.30),
    ("Ajuste (holgura) de las uniones", 0.30),
    ("Posicion del utillaje", 0.20),
    ("Distorsion por soldadura", 0.50),
    ("Medicion", 0.10),
]


def main():
    print("1) Error angular por mm de error de posicion")
    print("{:>6} {:>12} {:>12}".format("L", "1 mm [deg]", "0,5 mm [deg]"))
    with open("error_angular.dat", "w") as f:
        f.write("L err_1mm err_05mm\n")
        for L in range(100, 601, 10):
            a1 = math.degrees(math.atan(1.0 / L))
            a05 = math.degrees(math.atan(0.5 / L))
            f.write("{} {:.4f} {:.4f}\n".format(L, a1, a05))
            if L in (200, 300, 400, 500):
                print("{:6d} {:12.3f} {:12.3f}".format(L, a1, a05))

    print("\n2) Cadena de tolerancias")
    suma = sum(e for _, e in CADENA)
    rss = math.sqrt(sum(e * e for _, e in CADENA))
    for nombre, e in CADENA:
        print("   {:36s} {:5.2f} mm".format(nombre, e))
    print("   Suma aritmetica (peor caso)   = {:.2f} mm".format(suma))
    print("   Raiz de suma de cuadrados     = {:.2f} mm".format(rss))
    print("   Dominante: {} ({:.0f} % de la varianza)".format(
        max(CADENA, key=lambda x: x[1])[0],
        100.0 * max(e * e for _, e in CADENA) / sum(e * e for _, e in CADENA)))

    print("\n3) Contraccion libre (cota superior)")
    for w in (2.0, 5.0, 10.0):
        print("   zona de {:4.1f} mm -> {:.3f} mm".format(w, ALPHA * DT * w))


if __name__ == "__main__":
    main()
