#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exporta los capítulos escritos del curso a notas de Obsidian.

El libro es la fuente. Este script traduce cada .tex a una nota Markdown,
compila las figuras TikZ/pgfplots a PNG y las incrusta, y monta la estructura
de proyectos del vault.

    python Codigo/exportar_obsidian.py                 # todo
    python Codigo/exportar_obsidian.py --sin-figuras   # solo texto (rápido)
    python Codigo/exportar_obsidian.py --simular       # no escribe nada

IMPORTANTE: las notas exportadas se sobrescriben en cada ejecución. Lo que se
escribe a mano en ellas se pierde. Para corregir el contenido hay que tocar el
.tex y volver a exportar.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VAULTS = [Path.home() / "Documentos" / "FilosofiaDeVida",                # Linux
          Path.home() / "Documents" / "Personal" / "FilosofiaDeVida"]    # Windows
VAULT = next((v for v in VAULTS if v.exists()), VAULTS[0])

# Desde el 25-dic-2026 todo el libro cae en un solo proyecto del vault, con una
# subcarpeta por bloque: 30-Proyectos/30260001 FormulaStudent/Suspensión/...
PROYECTO = "FormulaStudent"

# =====================================================================
#  CARPETAS DE PROYECTO CON CÓDIGO (desde el 31-oct-2026)
#  Cada proyecto vive en  30-Proyectos/30AAxxxx Nombre/  con su nota
#  "Nombre.md" dentro. 30 = carpeta, AA = año, xxxx = correlativo del año.
#  Si el proyecto ya existe se usa su carpeta (con o sin código); si no,
#  se le da el siguiente código libre del año en curso.
# =====================================================================

CODIGO_RE = re.compile(r"^30(\d{2})(\d{4}) (.+)$")
_carpetas: dict[str, Path] = {}


def carpeta_proyecto(vault: Path, proyecto: str) -> Path:
    if proyecto in _carpetas:
        return _carpetas[proyecto]
    base = vault / "30-Proyectos"
    dirs = [d for d in base.iterdir() if d.is_dir()] if base.exists() else []
    for d in dirs:
        m = CODIGO_RE.match(d.name)
        if (m and m.group(3) == proyecto) or d.name == proyecto:
            _carpetas[proyecto] = d
            return d
    aa = date.today().strftime("%y")
    usados = [int(m.group(2)) for d in dirs
              if (m := CODIGO_RE.match(d.name)) and m.group(1) == aa]
    usados += [int(c.name[4:8]) for c in _carpetas.values()
               if CODIGO_RE.match(c.name) and c.name[2:4] == aa]
    codigo = f"30{aa}{max(usados, default=0) + 1:04d}"
    _carpetas[proyecto] = base / f"{codigo} {proyecto}"
    return _carpetas[proyecto]


def carpeta_bloque(vault: Path, bloque_: str) -> Path:
    return carpeta_proyecto(vault, PROYECTO) / bloque_


def escribir(destino: Path, contenido: str) -> None:
    """Escribe solo si cambia algo más que la fecha de «actualizado»."""
    sin_fecha = lambda t: re.sub(r"(?m)^actualizado: .*$", "", t, count=1)
    if destino.exists() and sin_fecha(destino.read_text(encoding="utf-8")) == sin_fecha(contenido):
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8", newline="\n")


# =====================================================================
#  QUÉ SE EXPORTA Y DÓNDE VA
#  Cada capítulo escrito se convierte en una nota dentro de la carpeta de
#  su bloque. El orden es el del libro.
# =====================================================================

BLOQUES = {
    "Fundamentos FS": {
        "area": "Formula Student",
        "etiqueta": "proyecto/formula-student",
        "resumen": "El método antes que el componente: qué es la competición, "
                   "cómo se decide y con qué herramientas se comprueba.",
        "objetivo": "Tener escrito el tronco común que cualquier miembro del "
                    "equipo necesita antes de tocar un subsistema concreto: "
                    "reglamento, proceso de diseño, CAD, mecánica aplicada y "
                    "elementos finitos.",
    },
    "Neumáticos": {
        "area": "Dinámica Vehicular",
        "etiqueta": "proyecto/dinamica-vehicular",
        "resumen": "El único punto de contacto con el suelo: de dónde salen "
                   "las fuerzas y cómo se meten en un modelo.",
        "objetivo": "Entender el comportamiento del neumático lo bastante bien "
                    "como para justificar en el design event por qué se eligió "
                    "un compuesto, una presión y una caída.",
    },
    "Comportamiento Dinámico": {
        "area": "Dinámica Vehicular",
        "etiqueta": "proyecto/dinamica-vehicular",
        "resumen": "Qué hace el coche entero cuando el neumático ya está "
                   "modelado: balance, subviraje y límite.",
        "objetivo": "Poder predecir el balance del coche antes de rodar y "
                    "decidir el reparto de transferencia de carga con un "
                    "criterio numérico, no por prueba y error.",
    },
    "Suspensión": {
        "area": "Dinámica Vehicular",
        "etiqueta": "proyecto/dinamica-vehicular",
        "resumen": "El mecanismo que sostiene al neumático en la posición en "
                   "la que trabaja bien, y que lo aguanta cuando no.",
        "objetivo": "Llevar la suspensión del concepto a los planos: "
                    "cinemática, puntos duros, muelles, casos de carga, "
                    "componentes, dirección, frenos y montaje.",
    },
}

# (fichero, bloque, número, nota de una línea para el hilo del proyecto)
CAPITULOS = [
    ("Capitulos/01_Tronco/01_formula_student.tex", "Fundamentos FS", 1,
     "Qué es la competición y cómo se puntúa. Explica por qué se diseña así."),
    ("Capitulos/01_Tronco/02_coche_como_sistema.tex", "Fundamentos FS", 2,
     "El coche como conjunto de compromisos. Aquí salen las cifras objetivo."),
    ("Capitulos/01_Tronco/03_proceso_diseno.tex", "Fundamentos FS", 3,
     "Del requisito al plano. Parcialmente escrito."),
    ("Capitulos/01_Tronco/04_herramientas_cad_datos.tex", "Fundamentos FS", 4,
     "CAD, control de versiones y datos. Cómo no perder el trabajo."),
    ("Capitulos/01_Tronco/05_mecanica_aplicada.tex", "Fundamentos FS", 5,
     "La mecánica que se usa de verdad: estática, resistencia y fatiga."),
    ("Capitulos/01_Tronco/06_elementos_finitos.tex", "Fundamentos FS", 6,
     "Elementos finitos sin autoengaño: qué valida y qué no."),

    ("Capitulos/02_Dinamica/08_neumatico.tex", "Neumáticos", 8,
     "Cómo genera fuerza un neumático. La base de todo lo demás."),
    ("Capitulos/02_Dinamica/09_modelado_neumatico.tex", "Neumáticos", 9,
     "Convertir la curva en ecuación: Magic Formula y modelo de cepillo."),

    ("Capitulos/02_Dinamica/10_regimen_estacionario.tex", "Comportamiento Dinámico", 10,
     "Transferencia de carga, subviraje y balance en curva sostenida."),
    ("Capitulos/02_Dinamica/11_diagramas_ymd.tex", "Comportamiento Dinámico", 11,
     "El diagrama de momento de guiñada: qué pasa *en* el límite."),

    ("Capitulos/03_Suspension/16_cinematica_suspension.tex", "Suspensión", 16,
     "Centro de balanceo, ganancia de caída, bump steer. El capítulo largo."),
    ("Capitulos/03_Suspension/17_puntos_duros.tex", "Suspensión", 17,
     "Del objetivo cinemático a coordenadas concretas."),
    ("Capitulos/03_Suspension/18_muelles_amortiguadores.tex", "Suspensión", 18,
     "Relación de instalación, frecuencias, barras y amortiguamiento."),
    ("Capitulos/03_Suspension/19_casos_carga.tex", "Suspensión", 19,
     "Qué carga meter en el FEM y de dónde sale cada número."),
    ("Capitulos/03_Suspension/20_componentes_suspension.tex", "Suspensión", 20,
     "Trapecios, manguetas, rótulas y tirantes: dimensionado real."),
    ("Capitulos/03_Suspension/21_direccion.tex", "Suspensión", 21,
     "Cremallera, Ackermann y esfuerzo en volante."),
    ("Capitulos/03_Suspension/22_frenos.tex", "Suspensión", 22,
     "Reparto de frenada, discos, pinzas y pedalier."),
    ("Capitulos/03_Suspension/23_montaje_alineacion.tex", "Suspensión", 23,
     "Lo que pasa cuando el diseño se convierte en piezas reales."),
]

FRONTAL = [
    ("Capitulos/00_Frontal/nomenclatura.tex", "Nomenclatura del Curso FUSAL",
     "Todos los símbolos y siglas del libro, con sus unidades."),
]

# =====================================================================
#  MACROS DEL LIBRO -> MATEMÁTICAS QUE ENTIENDE OBSIDIAN
#  Obsidian usa MathJax pero no conoce los \newcommand del libro, así que
#  hay que expandirlos aquí. Si se añade una macro a Estilo/macros.tex,
#  se añade también en esta tabla.
# =====================================================================

MACROS = {
    "FUSAL": "FUSAL", "etal": "*et al.*", "dif": r"\mathrm{d}",
    "Fz": "F_z", "Fy": "F_y", "Fx": "F_x", "Mz": "M_z",
    "slipa": r"\alpha", "slipr": r"\kappa", "camber": r"\gamma",
    "muy": r"\mu_y", "mux": r"\mu_x", "ay": "a_y", "ax": "a_x",
    "CdG": r"\mathrm{CdG}", "hcg": r"h_{\mathrm{CdG}}",
    "LLTD": r"\mathrm{LLTD}", "Kus": "K_{us}",
    "batalla": "L", "via": "t", "Kroll": r"K_{\phi}",
    "Calpha": r"C_{\alpha}", "Ckappa": r"C_{\kappa}",
    "tneu": "t_p", "pneu": "p_i", "Tneu": "T_n",
    "Fzo": "F_{z0}", "dfz": r"\mathrm{d}f_z", "lamu": r"\lambda_{\mu}",
    "MFB": "B", "MFC": "C", "MFD": "D", "MFE": "E",
    "MFSh": "S_h", "MFSv": "S_v",
    "MR": r"\mathrm{MR}", "Kw": "K_w", "Ks": "K_s", "fr": "f_r",
    "Cl": "C_L", "Cd": "C_D", "Cp": "C_p", "ClA": "C_L A", "CdA": "C_D A",
    "qdin": r"q_{\infty}", "Vinf": r"V_{\infty}", "Rey": r"\mathit{Re}",
    "CoP": r"\mathrm{CoP}",
    "UA": "UA", "NTU": r"\mathit{NTU}", "efec": r"\varepsilon",
    "Nus": r"\mathit{Nu}", "Stan": r"\mathit{St}",
    "jcol": "j", "ffan": "f", "mdot": r"\dot{m}", "Qdot": r"\dot{Q}",
    "Dh": "D_h", "LMTD": r"\Delta T_{\mathrm{ml}}",
    "itot": r"i_{\mathrm{tot}}", "Tmot": r"T_{\mathrm{mot}}",
    "rdin": r"r_{\mathrm{din}}",
}

# Unidades de siunitx. El libro escribe la coma decimal, así que el número
# también se traduce.
UNIDADES = {
    "meter": "m", "milli": "m", "centi": "c", "kilo": "k", "mega": "M",
    "giga": "G", "micro": "µ", "gram": "g", "kilogram": "kg",
    "newton": "N", "second": "s", "minute": "min", "hour": "h",
    "hertz": "Hz", "joule": "J", "watt": "W", "pascal": "Pa",
    "kelvin": "K", "celsius": "°C", "degree": "°", "radian": "rad",
    "percent": "%", "bar": "bar", "rpm": "rpm", "gacc": "g",
    "EUR": "€", "litre": "L", "ampere": "A", "volt": "V", "ohm": "Ω",
}

PREFIJOS = {"milli": "m", "centi": "c", "deci": "d", "kilo": "k",
            "mega": "M", "giga": "G", "micro": "µ", "hecto": "h"}

# clave -> (forma corta para citar, entrada completa para la bibliografía)
BIB = {
    "seward_racecardesign_2014": ("Seward, 2014", "Seward, Derek. *Race Car Design*, 2014."),
    "fsg_rules": ("FSG Rules", "Formula Student Germany. *Formula Student Rules*, 2025."),
    "ttc_data": ("TTC", "Formula SAE Tire Test Consortium. *Datos de ensayo de neumáticos*."),
    "optimumg_tips": ("OptimumG", "OptimumG. *Technical Tips*."),
    "milliken_rcvd_1995": ("Milliken, 1995", "Milliken, William F. y Milliken, Douglas L. *Race Car Vehicle Dynamics*, 1995."),
    "pacejka_tirevehicle_2012": ("Pacejka, 2012", "Pacejka, Hans B. *Tire and Vehicle Dynamics*, 2012."),
    "gillespie_fundamentals_1992": ("Gillespie, 1992", "Gillespie, Thomas D. *Fundamentals of Vehicle Dynamics*, 1992."),
    "smith_tunetowin_1978": ("Smith, 1978", "Smith, Carroll. *Tune to Win*, 1978."),
    "smith_preparetowin_1975": ("Smith, 1975", "Smith, Carroll. *Prepare to Win*, 1975."),
    "smith_engineertowin_1984": ("Smith, 1984", "Smith, Carroll. *Engineer to Win*, 1984."),
    "kasprzak_ttc_2006": ("Kasprzak, 2006", "Kasprzak, Edward M. y Gentz, David. *The Formula SAE Tire Test Consortium*, SAE, 2006."),
    "bakker_tiremodel_1987": ("Bakker, 1987", "Bakker, Egbert; Nyborg, Lars y Pacejka, Hans B. *Tyre Modelling for Use in Vehicle Dynamics Studies*, SAE, 1987."),
    "staniforth_suspension_2006": ("Staniforth, 2006", "Staniforth, Allan. *Competition Car Suspension*, 2006."),
    "budynas_shigley_2020": ("Shigley, 2020", "Budynas, Richard G. y Nisbett, J. Keith. *Shigley's Mechanical Engineering Design*, 2020."),
    "ashby_materials_2016": ("Ashby, 2016", "Ashby, Michael F. *Materials Selection in Mechanical Design*, 2016."),
    "bickford_bolted_2007": ("Bickford, 2007", "Bickford, John H. *Introduction to the Design and Behavior of Bolted Joints*, 2007."),
    "cook_fea_2001": ("Cook, 2001", "Cook, Robert D. *et al.* *Concepts and Applications of Finite Element Analysis*, 2001."),
    "niu_airframe_1999": ("Niu, 1999", "Niu, Michael C. Y. *Airframe Stress Analysis and Sizing*, 1999."),
    "katz_racecaraero_1995": ("Katz, 1995", "Katz, Joseph. *Race Car Aerodynamics: Designing for Speed*, 1995."),
    "anderson_aerodynamics_2017": ("Anderson, 2017", "Anderson, John D. *Fundamentals of Aerodynamics*, 2017."),
    "versteeg_cfd_2007": ("Versteeg, 2007", "Versteeg, H. K. y Malalasekera, W. *An Introduction to Computational Fluid Dynamics*, 2007."),
    "hesselgreaves_compact_2017": ("Hesselgreaves, 2017", "Hesselgreaves, John E. *Compact Heat Exchangers*, 2017."),
    "incropera_heat_2011": ("Incropera, 2011", "Incropera, Frank P. *et al.* *Fundamentals of Heat and Mass Transfer*, 2011."),
    "kays_london_1984": ("Kays y London, 1984", "Kays, W. M. y London, A. L. *Compact Heat Exchangers*, 1984."),
}

# Recuadros del libro -> callouts de Obsidian.
CAJAS = {
    "clave":      ("tip",      "Idea clave"),
    "caso":       ("example",  "Caso FUSAL"),
    "regla":      ("quote",    "Del reglamento"),
    "ojo":        ("warning",  "Errores frecuentes"),
    "entregable": ("success",  "Entregable"),
    "juez":       ("question", "Lo que te va a preguntar un juez"),
    "objetivos":  ("abstract", "Al terminar este capítulo debes saber"),
}


# =====================================================================
#  UTILIDADES DE PARSEO
# =====================================================================

def bloque(texto: str, i: int) -> tuple[str, int]:
    """Devuelve el contenido de las llaves que empiezan en texto[i] == '{'
    y la posición justo detrás de la llave de cierre.
    Salta los espacios y saltos de línea previos: en el libro hay argumentos
    partidos en varias líneas con «%» al final."""
    while i < len(texto) and texto[i] in " \t\n":
        i += 1
    if i >= len(texto) or texto[i] != "{":
        return "", i
    nivel, j = 0, i
    while j < len(texto):
        if texto[j] == "\\":
            j += 2
            continue
        if texto[j] == "{":
            nivel += 1
        elif texto[j] == "}":
            nivel -= 1
            if nivel == 0:
                return texto[i + 1:j], j + 1
        j += 1
    return texto[i + 1:], len(texto)


def arg_opcional(texto: str, i: int) -> tuple[str, int]:
    """Lee un [...] opcional en texto[i]."""
    if i < len(texto) and texto[i] == "[":
        j = texto.index("]", i)
        return texto[i + 1:j], j + 1
    return "", i


def comando(texto: str, nombre: str, fn, nargs: int = 1) -> str:
    """Sustituye \\nombre{a}{b}... aplicando fn(*args). Respeta llaves anidadas."""
    salida, i, patron = [], 0, "\\" + nombre
    while True:
        j = texto.find(patron, i)
        if j < 0:
            salida.append(texto[i:])
            break
        # Que no sea el prefijo de un comando más largo (\Cd vs \CdG).
        k = j + len(patron)
        if k < len(texto) and texto[k].isalpha():
            salida.append(texto[i:k])
            i = k
            continue
        salida.append(texto[i:j])
        args, p = [], k
        for _ in range(nargs):
            a, p = bloque(texto, p)
            args.append(a)
        salida.append(fn(*args))
        i = p
    return "".join(salida)


def entorno(texto: str, nombre: str):
    """Encuentra el primer \\begin{nombre}...\\end{nombre} equilibrado.
    Devuelve (inicio, fin, opcional, cuerpo) o None."""
    ini = re.search(r"\\begin\{" + nombre + r"\}", texto)
    if not ini:
        return None
    op, p = arg_opcional(texto, ini.end())
    nivel, j = 1, p
    abre = re.compile(r"\\begin\{" + nombre + r"\}")
    cierra = re.compile(r"\\end\{" + nombre + r"\}")
    while j < len(texto):
        ma, mc = abre.search(texto, j), cierra.search(texto, j)
        if not mc:
            return None
        if ma and ma.start() < mc.start():
            nivel += 1
            j = ma.end()
            continue
        nivel -= 1
        if nivel == 0:
            return ini.start(), mc.end(), op, texto[p:mc.start()]
        j = mc.end()
    return None


def quitar_comentarios(texto: str) -> str:
    fuera = []
    for linea in texto.split("\n"):
        r, i = [], 0
        while i < len(linea):
            if linea[i] == "\\" and i + 1 < len(linea):
                r.append(linea[i:i + 2])
                i += 2
                continue
            if linea[i] == "%":
                break
            r.append(linea[i])
            i += 1
        fuera.append("".join(r).rstrip())
    return "\n".join(fuera)


# =====================================================================
#  CONVERSIÓN DE TEXTO EN LÍNEA
# =====================================================================

def unidad(u: str) -> str:
    """\\per\\second -> /s ; \\milli\\meter -> mm ; \\newton\\meter -> N·m ;
    \\gram\\per\\cubic\\centi\\meter -> g/cm³

    siunitx admite el exponente delante (\\cubic\\meter) y detrás
    (\\meter\\cubed), así que hay que aceptar los dos."""
    piezas, per, prefijo, exponente = [], False, "", ""
    for tok in re.findall(r"\\([a-zA-Z]+)", u):
        if tok == "per":
            per = True
        elif tok in ("square", "cubic"):
            exponente = "²" if tok == "square" else "³"
        elif tok in PREFIJOS:
            prefijo = PREFIJOS[tok]
        elif tok in ("squared", "cubed"):
            if piezas:
                piezas[-1] = (piezas[-1][0],
                              piezas[-1][1] + ("²" if tok == "squared" else "³"))
        else:
            s = prefijo + UNIDADES.get(tok, tok) + exponente
            piezas.append(("/" if per else "·", s))
            per, prefijo, exponente = False, "", ""
    return "".join(s if i == 0 else sep + s
                   for i, (sep, s) in enumerate(piezas))


def numero(n: str) -> str:
    """El libro escribe 1.566 y siunitx lo imprime 1,566."""
    n = n.strip()
    return n.replace(".", ",") if re.fullmatch(r"-?[\d.]+", n) else n


def unidades_siunitx(t: str) -> str:
    t = comando(t, "SIrange", lambda a, b, u: f"{numero(a)}–{numero(b)} {unidad(u)}".strip(), 3)
    t = comando(t, "numrange", lambda a, b: f"{numero(a)}–{numero(b)}", 2)
    t = comando(t, "qtyrange", lambda a, b, u: f"{numero(a)}–{numero(b)} {unidad(u)}".strip(), 3)
    t = comando(t, "SI", lambda n, u: f"{numero(n)} {unidad(u)}".strip(), 2)
    t = comando(t, "qty", lambda n, u: f"{numero(n)} {unidad(u)}".strip(), 2)
    t = comando(t, "num", numero, 1)
    t = comando(t, "si", unidad, 1)
    t = comando(t, "unit", unidad, 1)
    return t


def expandir_macros(t: str) -> str:
    t = comando(t, "deriv", lambda a, b: r"\frac{\mathrm{d}" + a + r"}{\mathrm{d}" + b + "}", 2)
    t = comando(t, "pderiv", lambda a, b: r"\frac{\partial " + a + r"}{\partial " + b + "}", 2)
    t = comando(t, "vect", lambda a: r"\mathbf{" + a + "}", 1)
    t = comando(t, "prom", lambda a: r"\overline{" + a + "}", 1)
    # Las más largas primero: \CdG antes que \Cd, \Calpha antes que \Cl.
    for nombre in sorted(MACROS, key=len, reverse=True):
        t = re.sub(r"\\" + nombre + r"(?![a-zA-Z])(\{\})?", MACROS[nombre].replace("\\", "\\\\"), t)
    return t


def en_linea(t: str, enlaces: dict) -> str:
    """Todo lo que no cambia la estructura del párrafo."""
    t = expandir_macros(t)
    t = unidades_siunitx(t)

    t = re.sub(r"\\index\{[^{}]*\}", "", t)
    t = re.sub(r"\\label\{[^{}]*\}", "", t)
    t = re.sub(r"\\(centering|noindent|clearpage|newpage|par|small|footnotesize|"
               r"ttfamily|sffamily|itshape|bfseries|normalfont|normalsize|"
               r"scriptsize|tiny|large|Large|LARGE|huge|Huge|"
               r"medskip|bigskip|smallskip|quad|qquad)\b", " ", t)
    # La sangría de los listados a mano se conserva con espacios duros.
    t = re.sub(r"\\hspace\*?\{[^{}]*\}", "&nbsp;&nbsp;&nbsp;", t)
    t = re.sub(r"\\vspace\*?\{[^{}]*\}", "", t)
    t = re.sub(r"\\phantom\{[^{}]*\}", "", t)
    t = comando(t, "multicolumn", lambda _n, _spec, c: c, 3)
    t = comando(t, "textrm", lambda a: a, 1)
    t = comando(t, "mbox", lambda a: a, 1)

    # Referencias cruzadas -> enlaces del vault. Los capítulos apuntan a otra
    # nota; ecuaciones, figuras, tablas y apartados apuntan a un bloque dentro
    # de una nota.
    notas = enlaces.get("notas", {})
    anclas = enlaces.get("anclas", {})
    actual = enlaces.get("actual", "")

    ETIQ = {"eq": "la ecuación", "fig": "la figura",
            "tab": "la tabla", "sec": "ese apartado"}

    def ref(clave: str) -> str:
        clave = clave.strip()
        if clave in notas:
            return f"[[{notas[clave]}]]"
        if clave in anclas:
            nota, destino = anclas[clave]
            texto_visible = ETIQ.get(clave.split(":")[0], "esto")
            aqui = "" if nota == actual else nota
            return f"[[{aqui}{destino}|{texto_visible}]]"
        return ETIQ.get(clave.split(":")[0], "*(referencia del libro)*")

    for c in ("cref", "Cref", "ref", "autoref", "nameref"):
        t = comando(t, c, ref, 1)

    # \eqref se escribe detrás del sustantivo («la ecuación \eqref{...}»), así
    # que el enlace no puede repetir la palabra «ecuación»: apunta al sitio.
    def ref_ecuacion(clave: str) -> str:
        clave = clave.strip()
        if clave not in anclas:
            return "de arriba"
        nota, destino = anclas[clave]
        if nota == actual:
            return f"[[{destino}|de arriba]]"
        numero = nota.split(" ")[0]
        return f"[[{nota}{destino}|del capítulo {numero.lstrip('0')}]]"

    t = comando(t, "eqref", ref_ecuacion, 1)

    # Citas. La forma corta va en el texto; la entrada completa, en la nota
    # de bibliografía.
    def corta(k: str) -> str:
        k = k.strip()
        return BIB[k][0] if k in BIB else k

    def en_prosa(k: str) -> str:
        """«Milliken, 1995» -> «Milliken (1995)», que es como se lee en frase."""
        c = corta(k)
        return re.sub(r",\s*(\d{4})$", r" (\1)", c)

    t = comando(t, "textcite", en_prosa, 1)
    t = comando(t, "parencite", lambda ks: "(" + "; ".join(corta(k) for k in ks.split(",")) + ")", 1)
    t = comando(t, "cite", lambda ks: "(" + "; ".join(corta(k) for k in ks.split(",")) + ")", 1)

    # Marcas de trabajo del libro.
    t = comando(t, "redactar", lambda a: "*" + a.strip() + "*", 1)
    t = comando(t, "pendiente", lambda a: "", 1)
    t = comando(t, "falta", lambda a: "", 1)
    t = comando(t, "figpendiente", lambda a: "", 1)

    def pendientedato(t2: str) -> str:
        i = t2.find(r"\pendientedato")
        while i >= 0:
            j = i + len(r"\pendientedato")
            op, j = arg_opcional(t2, j)
            det = f": {op.strip()}" if op.strip() else ""
            t2 = t2[:i] + f"*Pendiente de anotar{det}.*" + t2[j:]
            i = t2.find(r"\pendientedato")
        return t2

    t = pendientedato(t)

    # Formato.
    t = comando(t, "textbf", lambda a: "**" + a.strip() + "**", 1)
    t = comando(t, "textit", lambda a: "*" + a.strip() + "*", 1)
    t = comando(t, "emph", lambda a: "*" + a.strip() + "*", 1)
    t = comando(t, "textsc", lambda a: a.strip(), 1)
    t = comando(t, "texttt", lambda a: "`" + a.strip() + "`", 1)
    t = comando(t, "textsuperscript", lambda a: "^" + a.strip() + "^", 1)
    t = comando(t, "url", lambda a: f"<{a.strip()}>", 1)
    t = comando(t, "href", lambda u, a: f"[{a.strip()}]({u.strip()})", 2)
    t = comando(t, "footnote", lambda a: f" ({a.strip()})", 1)
    t = re.sub(r"\\caption\[[^\]]*\]", r"\\caption", t)
    t = comando(t, "caption", lambda a: a.strip(), 1)

    # Símbolos.
    reemplazos = [
        (r"\ldots", "…"), (r"\dots", "…"),
        (r"\%", "%"), (r"\&", "&"), (r"\#", "#"), (r"\$", "$"),
        (r"\_", "_"), (r"\{", "{"), (r"\}", "}"),
        (r"\textbar", "|"), (r"\textbackslash", "\\"),
        (r"\texteuro", "€"), (r"\textdegree", "°"), (r"\textbullet", "•"),
        (r"\xspace", ""), (r"\@", ""), (r"\,", " "), (r"\ ", " "),
        ("---", "—"), ("--", "–"), ("``", "«"), ("''", "»"),
    ]
    for a, b in reemplazos:
        t = t.replace(a, b)

    # Las llaves que quedan ya no agrupan nada: son grupos de LaTeX que
    # sobrevivieron al comando que los usaba («1{,}0», «{\bfseries Puntos}»).
    # Dentro de una fórmula sí significan algo, así que se protege el $…$.
    # Se aparta la fórmula para que un «{$x$ (MPa)}» pierda solo las llaves de
    # fuera; si se partiera el texto en trozos, esas dos llaves caerían en
    # trozos distintos y no se verían como pareja.
    formulas = []

    def guardar(m):
        formulas.append(m.group(0))
        return f"\x02{len(formulas) - 1}\x02"

    t = re.sub(r"\$[^$\n]*\$", guardar, t)
    anterior = None
    while anterior != t:
        anterior = t
        t = re.sub(r"\{([^{}]*)\}", r"\1", t)
    t = re.sub(r"\x02(\d+)\x02", lambda m: formulas[int(m.group(1))], t)

    # El .tex va cortado a 78 columnas. En Markdown ese corte estorba dentro de
    # tablas, listas y callouts, así que se deshace aquí y se vuelve a cortar
    # al final, ya sabiendo qué prefijo lleva cada línea.
    t = t.replace("\n", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" ([,.;:)»])", r"\1", t)
    t = re.sub(r"([(«]) ", r"\1", t)
    return t.strip()


# --- Reajuste de ancho ------------------------------------------------
# Ni los enlaces ni las fórmulas pueden partirse por la mitad.
# Una «palabra» puede llevar dentro un enlace, una fórmula o negrita —que sí
# tienen espacios— y pegada la puntuación que venga detrás.
INDIVISIBLE = re.compile(r"(?:\[\[[^\]]*\]\]|\$\$?[^$]*?\$\$?|`[^`]*`|\*\*[^*]+\*\*|\S)+")


def envolver(linea: str, ancho: int = 84) -> list[str]:
    if len(linea) <= ancho or linea.lstrip().startswith("|"):
        return [linea]

    m = re.match(r"^((?:> )*)(\s*)((?:[-*] |\d+\. )?)(.*)$", linea)
    cita, sangria, vinneta, resto = m.groups()
    primera = cita + sangria + vinneta
    siguiente = cita + sangria + " " * len(vinneta)

    fuera, actual = [], primera
    for token in INDIVISIBLE.findall(resto):
        vacia = actual in (primera, siguiente)
        candidata = actual + token if vacia else actual + " " + token
        if len(candidata) > ancho and not vacia:
            fuera.append(actual.rstrip())
            actual = siguiente + token
        else:
            actual = candidata
    if actual.strip():
        fuera.append(actual.rstrip())
    return fuera or [linea]


def envolver_todo(lineas: list[str]) -> list[str]:
    """Corta a 84 columnas sin tocar código, fórmulas ni tablas."""
    fuera, en_codigo, en_formula = [], False, False
    for l in lineas:
        desnuda = l.lstrip("> ").strip()
        if desnuda.startswith("```"):
            en_codigo = not en_codigo
            fuera.append(l)
            continue
        if desnuda == "$$":
            en_formula = not en_formula
            fuera.append(l)
            continue
        if en_codigo or en_formula or l.startswith("^"):
            fuera.append(l)
            continue
        fuera += envolver(l)
    return fuera


def matematicas(t: str) -> str:
    """Ecuaciones sueltas. Dentro de $...$ no se toca el formato de texto."""
    t = expandir_macros(t)
    t = unidades_siunitx(t)
    t = re.sub(r"\\label\{[^{}]*\}", "", t)
    t = re.sub(r"\\index\{[^{}]*\}", "", t)
    t = t.replace(r"\ldots", r"\dots")
    return t.strip()


# =====================================================================
#  CONVERSIÓN DE BLOQUES
# =====================================================================

def tabla(cuerpo: str, enlaces: dict) -> list[str]:
    cuerpo = re.sub(r"\\(toprule|bottomrule|midrule|hline|endhead|endfirsthead|"
                    r"endfoot|endlastfoot|addlinespace)\b", "\x00", cuerpo)
    cuerpo = re.sub(r"\\cmidrule\([^)]*\)\{[^{}]*\}|\\cmidrule\{[^{}]*\}", "\x00", cuerpo)
    filas = []
    for cruda in cuerpo.split(r"\\"):
        cruda = cruda.replace("\x00", " ").strip()
        if not cruda:
            continue
        celdas = []
        for c in re.split(r"(?<!\\)&", cruda):
            # \multicolumn ocupa varias columnas: se rellenan con vacías para
            # que la fila siga cuadrando con la cabecera.
            span = re.search(r"\\multicolumn\{(\d+)\}", c)
            celdas.append(en_linea(c, enlaces).replace("|", r"\|"))
            if span:
                celdas += [""] * (int(span.group(1)) - 1)
        if any(c for c in celdas):
            filas.append(celdas)
    if not filas:
        return []
    # longtable repite la cabecera en cada página (\endfirsthead, \endhead).
    # En una nota solo hace falta una vez.
    filas = [filas[0]] + [f for f in filas[1:] if f != filas[0]]
    ancho = max(len(f) for f in filas)
    filas = [f + [""] * (ancho - len(f)) for f in filas]
    out = ["| " + " | ".join(filas[0]) + " |",
           "|" + "|".join(["---"] * ancho) + "|"]
    for f in filas[1:]:
        out.append("| " + " | ".join(f) + " |")
    return out


def lista(cuerpo: str, marca, enlaces: dict) -> list[str]:
    partes = re.split(r"\\item\b", cuerpo)[1:]
    out, n = [], 0
    for p in partes:
        p = p.lstrip()
        etiqueta = ""
        if p.startswith("["):
            etiqueta, k = arg_opcional(p, 0)
            p = p[k:]
        n += 1
        cuerpo_item = convertir(p.strip(), enlaces)
        while cuerpo_item and not cuerpo_item[-1]:
            cuerpo_item.pop()
        if not cuerpo_item:
            continue
        vinneta = marca(n)
        primera = cuerpo_item[0]
        if etiqueta:
            primera = f"**{en_linea(etiqueta, enlaces)}** — {primera}"
        out.append(f"{vinneta} {primera}")
        sangria = " " * (len(vinneta) + 1)
        for extra in cuerpo_item[1:]:
            out.append(sangria + extra if extra else "")
    return out


def callout(tipo: str, titulo: str, cuerpo: str, enlaces: dict) -> list[str]:
    dentro = []
    for trozo in convertir(cuerpo.strip(), enlaces):
        dentro += trozo.split("\n")          # dentro de un callout, toda línea
    while dentro and not dentro[-1]:         # necesita su propio «> »
        dentro.pop()
    out = [f"> [!{tipo}] {titulo}"]
    out += ["> " + l if l else ">" for l in dentro]
    return out


def listado(parrafo: str, enlaces: dict) -> list[str]:
    """\\lstinputlisting -> el trozo de código de verdad, en un bloque cerrado.
    En el PDF se ve el código; aquí también, o la nota queda coja."""
    i = parrafo.index(r"\lstinputlisting")
    opciones, p = arg_opcional(parrafo, i + len(r"\lstinputlisting"))
    fichero, p = bloque(parrafo, p)

    def opcion(clave, por_defecto=None):
        m = re.search(clave + r"\s*=\s*(\{[^{}]*\}|[^,\]]+)", opciones)
        return m.group(1).strip("{} ") if m else por_defecto

    desde, hasta = opcion("firstline"), opcion("lastline")
    pie = en_linea(opcion("caption", "") or "", enlaces)
    ruta = RAIZ / "Codigo" / fichero.strip()

    fuera = []
    if ruta.exists():
        lineas = ruta.read_text(encoding="utf-8", errors="replace").split("\n")
        a = int(desde) - 1 if desde else 0
        b = int(hasta) if hasta else len(lineas)
        trozo = "\n".join(lineas[a:b]).rstrip()
        rango = f" (líneas {a + 1}–{b})" if desde else ""
        fuera += [f"> [!example]- Código: `Codigo/{fichero.strip()}`{rango}"]
        if pie:
            fuera += ["> " + pie, ">"]
        fuera += ["> ```python"] + ["> " + l for l in trozo.split("\n")] + ["> ```"]
    else:
        fuera += [f"> [!example] Código: `Codigo/{fichero.strip()}`",
                  "> " + (pie or "En el repositorio del libro.")]
    fuera.append("")
    resto = (parrafo[:i] + parrafo[p:]).strip()
    if resto:
        fuera = convertir(resto, enlaces) + fuera
    return fuera


def convertir(texto: str, enlaces: dict) -> list[str]:
    """LaTeX -> líneas de Markdown. Recursivo: los entornos se convierten
    por dentro antes de envolverse."""
    salida: list[str] = []

    # --- Entornos, de fuera hacia dentro ---------------------------------
    entornos_bloque = (list(CAJAS) +
                       ["itemize", "enumerate", "description", "equation*", "equation",
                        "align*", "align", "figure", "table", "tabularx", "tabular",
                        "longtable", "center", "verbatim", "minipage", "quote"])
    primero, nombre = None, None
    for e in entornos_bloque:
        m = entorno(texto, re.escape(e))
        if m and (primero is None or m[0] < primero[0]):
            primero, nombre = m, e
    if primero:
        ini, fin, op, cuerpo = primero
        salida += convertir(texto[:ini], enlaces)
        if salida and salida[-1]:
            salida.append("")

        if nombre in CAJAS:
            tipo, titulo = CAJAS[nombre]
            if op.strip():
                titulo += " — " + en_linea(op, enlaces)
            # `objetivos` lleva la lista dentro de su propia definición, así
            # que sus \item llegan aquí sueltos.
            if r"\item" in cuerpo and not re.search(r"\\begin\{(itemize|enumerate)\}", cuerpo):
                cuerpo = r"\begin{itemize}" + cuerpo + r"\end{itemize}"
            salida += callout(tipo, titulo, cuerpo, enlaces)
        elif nombre == "itemize":
            salida += lista(cuerpo, lambda n: "-", enlaces)
        elif nombre == "enumerate":
            salida += lista(cuerpo, lambda n: f"{n}.", enlaces)
        elif nombre == "description":
            salida += lista(cuerpo, lambda n: "-", enlaces)
        elif nombre in ("equation", "equation*", "align", "align*"):
            etiqueta = re.search(r"\\label\{(eq:[^{}]+)\}", cuerpo)
            nucleo = matematicas(cuerpo)
            if nombre.startswith("align"):
                nucleo = "\\begin{aligned}\n" + nucleo + "\n\\end{aligned}"
            salida += ["$$", nucleo, "$$"]
            if etiqueta and etiqueta.group(1) in enlaces.get("anclas", {}):
                salida.append("^" + enlaces["anclas"][etiqueta.group(1)][1].lstrip("#^"))
        elif nombre in ("tabularx", "tabular", "longtable"):
            # El primer argumento obligatorio es la especificación de columnas.
            resto = cuerpo
            for _ in range(2):
                if resto.lstrip().startswith("{"):
                    _, p = bloque(resto.lstrip(), 0)
                    resto = resto.lstrip()[p:]
            salida += tabla(resto, enlaces)
        elif nombre in ("center", "minipage", "quote", "table"):
            resto = cuerpo
            if nombre == "minipage":
                for _ in range(2):
                    if resto.lstrip().startswith("{"):
                        _, p = bloque(resto.lstrip(), 0)
                        resto = resto.lstrip()[p:]
            salida += convertir(resto, enlaces)
        elif nombre == "verbatim":
            salida += ["```", cuerpo.strip("\n"), "```"]
        elif nombre == "figure":
            salida += ["\x01FIGURA\x01"]   # lo rellena el exportador de figuras

        salida.append("")
        salida += convertir(texto[fin:], enlaces)
        return salida

    # --- Ya no quedan entornos: párrafos, títulos y ecuaciones sueltas ----
    texto = re.sub(r"\\\[(.+?)\\\]", lambda m: "\n\n@@EC@@" + m.group(1) + "@@EC@@\n\n",
                   texto, flags=re.S)
    texto = re.sub(r"\\\((.+?)\\\)", lambda m: "$" + m.group(1) + "$", texto, flags=re.S)

    for parrafo in re.split(r"\n\s*\n", texto):
        parrafo = parrafo.strip()
        if not parrafo:
            continue

        if parrafo.startswith("@@EC@@"):
            salida += ["$$", matematicas(parrafo.strip("@@EC@@").strip()), "$$", ""]
            continue

        m = re.match(r"\\(chapter|section|subsection|subsubsection|paragraph)\*?\{", parrafo)
        if m:
            contenido, p = bloque(parrafo, parrafo.index("{"))
            nivel = {"chapter": "#", "section": "##", "subsection": "###",
                     "subsubsection": "####", "paragraph": "#####"}[m.group(1)]
            salida += [f"{nivel} {en_linea(contenido, enlaces)}", ""]
            resto = parrafo[p:].strip()
            if resto:
                salida += convertir(resto, enlaces)
            continue

        if r"\lstinputlisting" in parrafo:
            salida += listado(parrafo, enlaces)
            continue

        if r"\fichasesion" in parrafo:
            i = parrafo.index(r"\fichasesion")
            p = i + len(r"\fichasesion")
            args = []
            for _ in range(3):
                a, p = bloque(parrafo, p)
                args.append(en_linea(a, enlaces))
            salida += ["> [!info] Ficha de sesión",
                       f"> - **Duración:** {args[0]}",
                       f"> - **Requisitos:** {args[1]}",
                       f"> - **Material:** {args[2]}", ""]
            resto = (parrafo[:i] + parrafo[p:]).strip()
            if resto:
                salida += convertir(resto, enlaces)
            continue

        # Un «\\» fuera de tabla es un salto de línea forzado (listados de
        # nomenclatura, árboles de ficheros). En Markdown eso son dos espacios
        # al final de la línea.
        if r"\\" in parrafo:
            trozos = [en_linea(x, enlaces) for x in parrafo.split(r"\\")]
            trozos = [x for x in trozos if x]
            if trozos:
                salida += [x + "  " for x in trozos[:-1]] + [trozos[-1], ""]
            continue

        linea = en_linea(parrafo, enlaces)
        if linea:
            salida += [linea, ""]

    return salida


# =====================================================================
#  FIGURAS: TikZ -> PNG
# =====================================================================

CABECERA_FIGURA = r"""
\documentclass[border=3mm,varwidth=17cm]{standalone}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[spanish,es-noshorthands]{babel}
\usepackage{amsmath,amssymb,mathtools}
\usepackage{newtxtext}\usepackage{newtxmath}
\usepackage{xcolor}
\definecolor{fusalPrim}{HTML}{1F3864}
\definecolor{fusalSec}{HTML}{C00000}
\definecolor{fusalGris}{HTML}{6E6E6E}
\definecolor{fusalClaro}{HTML}{EEF2F8}
\usepackage{graphicx}
\graphicspath{{Imagenes/}{Imagenes/dinamica/}{Imagenes/suspension/}%
              {Imagenes/chasis/}{Imagenes/aero/}{Imagenes/refrigeracion/}%
              {Imagenes/transmision/}{Imagenes/transversal/}}
\usepackage{booktabs,tabularx,array,multirow}
\usepackage{enumitem}
\usepackage{subcaption}
\usepackage{siunitx}
\sisetup{output-decimal-marker={,},per-mode=symbol,separate-uncertainty=true,
         range-phrase={--},range-units=single,detect-weight=true}
\DeclareSIUnit{\rpm}{rpm}
\DeclareSIUnit{\bar}{bar}
\DeclareSIUnit{\gacc}{g}
\DeclareSIUnit{\EUR}{\text{\texteuro}}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,calc,positioning,patterns,shapes.geometric,
                decorations.pathmorphing,decorations.pathreplacing}
\usepackage{pgfplots}
\usepgfplotslibrary{groupplots,fillbetween}
\pgfplotsset{compat=1.18}
\newlength{\lw}\setlength{\lw}{15.5cm}
\input{ESTILO_PGF}
\input{ESTILO_MACROS}
\input{ESTILO_DIAGRAMAS}
\begin{document}
"""


def preparar_estilos(tmp: Path) -> None:
    """Extrae del preámbulo solo lo que las figuras necesitan."""
    pre = (RAIZ / "Estilo" / "preambulo.tex").read_text(encoding="utf-8")
    i = pre.index(r"\pgfplotsset{/pgf/number format")
    j = pre.index("% ---- Bibliografía")
    estilo = pre[i:j]
    # En standalone no hay \linewidth de página: se fija a mano.
    estilo = estilo.replace(r"\linewidth", r"\lw")
    (tmp / "ESTILO_PGF.tex").write_text(estilo, encoding="utf-8")

    macros = (RAIZ / "Estilo" / "macros.tex").read_text(encoding="utf-8")
    macros = macros.replace(r"\usepackage{xspace}", "")
    macros = macros.replace(r"\newcommand{\redactar}[1]{\textcolor{fusalGris}{\itshape #1}}",
                            r"\newcommand{\redactar}[1]{\textcolor{fusalGris}{\itshape #1}}")
    (tmp / "ESTILO_MACROS.tex").write_text(
        "\\usepackage{xspace}\n" + macros.replace("\\usepackage{xspace}", ""), encoding="utf-8")

    shutil.copy(RAIZ / "Estilo" / "diagramas.tex", tmp / "ESTILO_DIAGRAMAS.tex")

    # Varias gráficas leen su .dat con ruta relativa a la raíz del libro, así
    # que hay que reproducir esa estructura junto al .tex temporal.
    for dat in RAIZ.rglob("*.dat"):
        destino = tmp / dat.relative_to(RAIZ)
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(dat, destino)
    for img in (RAIZ / "Imagenes").rglob("*"):
        if img.is_file():
            destino = tmp / img.relative_to(RAIZ)
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(img, destino)


def figuras_del_capitulo(texto: str) -> list[tuple[str, str, str]]:
    """Devuelve (etiqueta, cuerpo tikz, pie) por cada figure del capítulo."""
    out, resto = [], texto
    while True:
        m = entorno(resto, "figure")
        if not m:
            return out
        _, fin, _, cuerpo = m
        etiqueta = re.search(r"\\label\{(fig:[^{}]+)\}", cuerpo)
        pie = ""
        i = cuerpo.find(r"\caption")
        if i >= 0:
            p = i + len(r"\caption")
            _, p = arg_opcional(cuerpo, p)
            pie, p_fin = bloque(cuerpo, p)
            dibujo = cuerpo[:i] + cuerpo[p_fin:]
        else:
            dibujo = cuerpo
        dibujo = re.sub(r"\\label\{[^{}]*\}", "", dibujo)
        dibujo = re.sub(r"\\centering", "", dibujo)
        clave = etiqueta.group(1) if etiqueta else f"fig:sin_etiqueta_{len(out)}"
        out.append((clave, dibujo.strip(), pie.strip()))
        resto = resto[fin:]


def compilar_figura(dibujo: str, tmp: Path, nombre: str) -> Path | None:
    tex = tmp / f"{nombre}.tex"
    tex.write_text(CABECERA_FIGURA + dibujo + "\n\\end{document}\n", encoding="utf-8")
    r = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{nombre}.tex"],
        cwd=tmp, capture_output=True, text=True, errors="replace")
    pdf = tmp / f"{nombre}.pdf"
    if r.returncode != 0 or not pdf.exists():
        log = tmp / f"{nombre}.log"
        if log.exists():
            for l in log.read_text(encoding="utf-8", errors="replace").split("\n"):
                if l.startswith("!"):
                    print(f"      {l.strip()}")
                    break
        return None
    subprocess.run(["pdftoppm", "-png", "-r", "160", "-singlefile",
                    str(pdf), str(tmp / nombre)],
                   capture_output=True)
    png = tmp / f"{nombre}.png"
    return png if png.exists() else None


# =====================================================================
#  EXPORTACIÓN
# =====================================================================

def titulo_capitulo(texto: str) -> str:
    m = re.search(r"\\chapter\{", texto)
    if not m:
        return "Sin título"
    return en_linea(bloque(texto, m.end() - 1)[0], {})


def nombre_nota(numero: int, titulo: str) -> str:
    """«El neumático: origen de todas las fuerzas» -> «08 — El neumático».
    Los dos puntos no valen en un nombre de archivo de Windows, y además el
    nombre corto es el que se lee bien dentro de un [[enlace]]. El título
    completo se conserva en el encabezado de la nota."""
    corto = titulo.split(":")[0].strip()
    corto = re.sub(r'[<>:"/\\|?*]', "", corto).strip()
    return f"{numero:02d} — {corto}"


def ancla(etiqueta: str) -> str:
    """eq:slip_ejes -> #^eq-slip-ejes (identificador de bloque de Obsidian)."""
    return "#^" + re.sub(r"[^a-z0-9]+", "-", etiqueta.lower()).strip("-")


def mapa_de_anclas(texto: str, nota: str) -> dict:
    """Ecuaciones, figuras, tablas y apartados a los que se puede enlazar."""
    fuera = {}
    for et in re.findall(r"\\label\{((?:eq|fig|tab):[^{}]+)\}", texto):
        fuera[et] = (nota, ancla(et))
    # Los apartados se enlazan por su título, no por un identificador.
    for m in re.finditer(r"\\section\{", texto):
        titulo, p = bloque(texto, m.end() - 1)
        siguiente = texto.find(r"\section", p)
        trozo = texto[p:siguiente if siguiente > 0 else len(texto)]
        for et in re.findall(r"\\label\{(sec:[^{}]+)\}", trozo[:400]):
            fuera[et] = (nota, "#" + en_linea(titulo, {}))
    return fuera


def cabecera(props: dict) -> str:
    lineas = ["---"]
    for k, v in props.items():
        if isinstance(v, list):
            lineas.append(f"{k}:")
            lineas += [f"  - {x}" for x in v]
        else:
            lineas.append(f"{k}: {v}")
    lineas.append("---")
    return "\n".join(lineas)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sin-figuras", action="store_true",
                    help="no compila las figuras (mucho más rápido)")
    ap.add_argument("--simular", action="store_true", help="no escribe nada")
    ap.add_argument("--rehacer-indices", action="store_true",
                    help="regenera las notas de proyecto (pisa lo escrito a mano)")
    ap.add_argument("--vault", type=Path, default=VAULT)
    args = ap.parse_args()
    vault = args.vault

    if not vault.exists():
        print(f"No encuentro el vault en {vault}")
        return 1

    creado = "2026-09-08"          # primera importación
    hoy = date.today().isoformat()
    print(f"  Libro:  {RAIZ}")
    print(f"  Vault:  {vault}")
    if args.simular:
        print("  MODO SIMULACION - no se escribe nada.\n")

    # --- Paso 1: mapa de etiquetas -> destino en el vault -----------------
    # Los capítulos que todavía no están escritos no tienen nota: sus
    # referencias se degradan a texto llano en vez de a un enlace roto.
    notas: dict[str, str] = {}
    anclas: dict[str, tuple[str, str]] = {}
    fuentes: dict[str, str] = {}
    titulos: dict[str, str] = {}
    for ruta, proyecto, numero, _ in CAPITULOS:
        texto = quitar_comentarios((RAIZ / ruta).read_text(encoding="utf-8"))
        fuentes[ruta] = texto
        titulos[ruta] = titulo_capitulo(texto)
        nota = nombre_nota(numero, titulos[ruta])
        for et in re.findall(r"\\label\{(ch:[^{}]+)\}", texto):
            notas[et] = nota
        anclas.update(mapa_de_anclas(texto, nota))
    enlaces = {"notas": notas, "anclas": anclas, "actual": ""}

    # --- Paso 2: figuras --------------------------------------------------
    imagenes: dict[str, str] = {}
    dir_img = vault / "40-Referencias" / "CursoFUSAL"
    if not args.sin_figuras:
        tmp = Path(tempfile.mkdtemp(prefix="cursofig_"))
        preparar_estilos(tmp)
        if not args.simular:
            dir_img.mkdir(parents=True, exist_ok=True)
        total, hechas = 0, 0
        for ruta, _, numero, _ in CAPITULOS:
            figs = figuras_del_capitulo(fuentes[ruta])
            if not figs:
                continue
            print(f"  Figuras de {Path(ruta).name}: {len(figs)}")
            for clave, dibujo, _pie in figs:
                total += 1
                base = "curso-" + re.sub(r"[^a-z0-9]+", "-", clave.lower()).strip("-")
                png = compilar_figura(dibujo, tmp, base)
                if png:
                    hechas += 1
                    imagenes[clave] = base + ".png"
                    if not args.simular:
                        shutil.copy(png, dir_img / (base + ".png"))
                else:
                    print(f"      no compila: {clave}")
        print(f"  Figuras: {hechas}/{total}\n")
        shutil.rmtree(tmp, ignore_errors=True)
    # Lo que no se ha compilado ahora pero ya estaba en el vault se conserva:
    # sin LaTeX, o con --sin-figuras, las notas no pierden sus imágenes.
    for ruta, *_ in CAPITULOS:
        for clave, _dibujo, _pie in figuras_del_capitulo(fuentes[ruta]):
            png = "curso-" + re.sub(r"[^a-z0-9]+", "-", clave.lower()).strip("-") + ".png"
            if clave in imagenes:
                continue
            if (dir_img / png).exists():
                imagenes[clave] = png
            else:
                print(f"  SIN IMAGEN: {clave} ({Path(ruta).name})")

    # --- Paso 3: notas de capítulo ---------------------------------------
    escritas = []
    for ruta, proyecto, numero, _resumen in CAPITULOS:
        texto = fuentes[ruta]
        titulo = titulos[ruta]
        nota = nombre_nota(numero, titulo)
        info = BLOQUES[proyecto]
        enlaces["actual"] = nota

        cuerpo = texto[texto.index(r"\chapter"):]
        cuerpo = re.sub(r"\\chapter\{.*?\}", "", cuerpo, count=1, flags=re.S)
        lineas = convertir(cuerpo, enlaces)

        # Sustituir los marcadores de figura por la imagen y su pie.
        figs = figuras_del_capitulo(texto)
        final, k = [], 0
        for l in lineas:
            if l == "\x01FIGURA\x01":
                if k < len(figs):
                    clave, _, pie = figs[k]
                    if clave in imagenes:
                        final.append(f"![[{imagenes[clave]}]]")
                    elif not pie:
                        final.append("*(figura del libro, todavía sin exportar)*")
                    if pie:
                        final.append(f"*{en_linea(pie, enlaces)}*")
                    if clave in anclas:
                        final.append("^" + anclas[clave][1].lstrip("#^"))
                k += 1
                continue
            final.append(l)

        md = "\n".join(envolver_todo(final))
        md = re.sub(r"\n{3,}", "\n\n", md).strip()

        props = {
            "tipo": "nota",
            "proyecto": f'"[[{proyecto}]]"',
            "capitulo": numero,
            "tags": ["proyecto", info["etiqueta"], "curso-fusal"],
            "creado": creado,
            "actualizado": hoy,
            "estado": "importada",
            "origen": '"[[Curso FUSAL]]"',
            "fuente": ruta,
        }
        contenido = (cabecera(props) + f"\n\n# {titulo}\n\n"
                     f"> [!abstract]- De dónde sale esta nota\n"
                     f"> Capítulo {numero} de [[Curso FUSAL]], dentro de "
                     f"[[{proyecto}]]. Exportado desde `{ruta}`.\n"
                     f"> **No la edites aquí:** la próxima exportación la "
                     f"sobrescribe. Se corrige en el `.tex` y se vuelve a "
                     f"exportar.\n\n"
                     + md + "\n\n---\n\n"
                     f"Proyecto: [[{proyecto}]] · Libro: [[Curso FUSAL]] · "
                     f"Símbolos: [[Nomenclatura del Curso FUSAL]] · "
                     f"Fuentes: [[Bibliografía del Curso FUSAL]]\n")

        destino = carpeta_bloque(vault, proyecto) / (nota + ".md")
        escritas.append((proyecto, numero, nota))
        if not args.simular:
            escribir(destino, contenido)
        print(f"  {proyecto:<24} {nota}")

    # --- Paso 4: material de consulta ------------------------------------
    enlaces["actual"] = ""
    for ruta, nota, resumen in FRONTAL:
        texto = quitar_comentarios((RAIZ / ruta).read_text(encoding="utf-8"))
        cuerpo = re.sub(r"\\chapter\*?\{.*?\}", "", texto, count=1, flags=re.S)
        cuerpo = re.sub(r"\\(addcontentsline|markboth)\{.*?\}\{.*?\}(\{.*?\})?", "",
                        cuerpo, flags=re.S)
        md = re.sub(r"\n{3,}", "\n\n",
                    "\n".join(envolver_todo(convertir(cuerpo, enlaces)))).strip()
        props = {
            "tipo": "referencia",
            "tags": ["referencia", "curso-fusal"],
            "creado": creado, "actualizado": hoy,
            "origen": '"[[Curso FUSAL]]"', "fuente": ruta,
        }
        contenido = (cabecera(props) + f"\n\n# {nota}\n\n*{resumen}*\n\n"
                     f"> [!abstract]- De dónde sale esta nota\n"
                     f"> Exportada desde `{ruta}` de [[Curso FUSAL]]. "
                     f"No la edites aquí.\n\n" + md + "\n")
        destino = vault / "40-Referencias" / (nota + ".md")
        if not args.simular:
            escribir(destino, contenido)
        print(f"  {'40-Referencias':<24} {nota}")

    # --- Paso 5: notas de bloque ----------- -----------------------
    # Estas SÍ se escriben a mano (objetivo, siguiente paso, registro), así que
    # solo se crean si no existen. --rehacer-indices las regenera a la fuerza.
    for proyecto, info in BLOQUES.items():
        carpeta = carpeta_bloque(vault, proyecto)
        destino = carpeta / f"{proyecto}.md"
        if destino.exists() and not args.rehacer_indices:
            print(f"  (ya existe)              {proyecto}")
            continue
        capitulos = [(n, nombre_nota(n, titulos[r]), res)
                     for r, p, n, res in CAPITULOS if p == proyecto]
        hilo = "\n".join(f"{i}. [[{nota}]] — {res}"
                         for i, (_, nota, res) in enumerate(capitulos, 1))
        props = {
            "tipo": "nota", "proyecto": f'"[[{PROYECTO}]]"',
            "tags": ["proyecto", info["etiqueta"], "curso-fusal"],
            "creado": creado, "actualizado": hoy, "estado": "semilla",
        }
        contenido = (
            cabecera(props) + f"\n\n# {proyecto}\n\n"
            f"*{info['resumen']}* — bloque de [[{PROYECTO}]] · área: [[{info['area']} — Mapa]]\n\n"
            f"## Objetivo\n{info['objetivo']}\n\n"
            f"## Estado actual\nLos {len(capitulos)} capítulos escritos del "
            f"libro están importados y se leen en el orden de abajo. Lo que "
            f"falte por escribir se escribe en el `.tex` de [[Curso FUSAL]], "
            f"no aquí.\n\n"
            f"## Siguiente paso\n- [ ] \n\n"
            f"## Hilo del bloque\nEl orden en que se leen los capítulos. "
            f"Es el del libro.\n\n{hilo}\n\n"
            f"## Notas propias\nLo que escribas tú sobre este bloque, con "
            f"`proyecto: \"[[{proyecto}]]\"` en las propiedades, cae en esta "
            f"misma carpeta y aparece abajo.\n\n"
            f"## Todas las notas de este bloque\n"
            f"```query\npath:\"30-Proyectos/{carpeta.parent.name}/{proyecto}\"\n```\n\n"
            f"## Referencias\n- [[Curso FUSAL]] — el libro del que salen "
            f"estos capítulos.\n- [[Bibliografía del Curso FUSAL]]\n"
            f"- [[Nomenclatura del Curso FUSAL]]\n\n"
            f"## Registro\n| Fecha | Qué hice | Qué aprendí |\n|---|---|---|\n"
            f"| {hoy} | Importar los capítulos del libro | |\n")
        if not args.simular:
            escribir(destino, contenido)
        print(f"  bloque nuevo             {proyecto}")

    # --- Paso 6: bibliografía --------------------------------------------
    # Solo las obras que se citan de verdad, y con el capítulo que las cita:
    # así la nota sirve para decidir qué leer, no solo para citar.
    citas: dict[str, list[str]] = {}
    for ruta, _, numero, _ in CAPITULOS:
        nota = nombre_nota(numero, titulos[ruta])
        for m in re.finditer(r"\\(?:paren|text)?cite\{([^{}]*)\}", fuentes[ruta]):
            for k in m.group(1).split(","):
                citas.setdefault(k.strip(), [])
                if nota not in citas[k.strip()]:
                    citas[k.strip()].append(nota)

    filas = []
    for k in sorted(citas, key=lambda x: BIB.get(x, (x,))[0]):
        completa = BIB.get(k, (k, f"`{k}` — sin ficha en el exportador."))[1]
        donde = ", ".join(f"[[{n}]]" for n in citas[k])
        filas.append(f"- {completa}\n\t- Se cita en: {donde}")

    props = {"tipo": "referencia", "tags": ["referencia", "curso-fusal"],
             "creado": creado, "actualizado": hoy, "origen": '"[[Curso FUSAL]]"',
             "fuente": "bibliografia.bib"}
    bib_md = (cabecera(props) + "\n\n# Bibliografía del Curso FUSAL\n\n"
              "*Las fuentes que cita el libro, y desde qué capítulo se citan.*\n\n"
              "> [!abstract]- De dónde sale esta nota\n"
              "> Generada desde `bibliografia.bib` de [[Curso FUSAL]]. "
              "No la edites aquí.\n\n"
              + "\n".join(filas) + "\n")
    if not args.simular:
        escribir(vault / "40-Referencias" / "Bibliografía del Curso FUSAL.md", bib_md)
    print(f"  {'40-Referencias':<24} Bibliografía del Curso FUSAL "
          f"({len(filas)} obras)")

    print(f"\n  {len(escritas)} capítulos exportados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
