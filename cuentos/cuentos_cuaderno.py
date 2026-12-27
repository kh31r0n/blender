"""Cuaderno de acuarela. Se carga en Blender junto a trazo.py.

El dibujo tiene sus propios rasgos y vestuario. Las articulaciones, poses, tamaños
y nombres de las piezas son los del pueblo, incluidas las caras que parpadean.
"""

import math
from copy import deepcopy

from trazo import F, O, T, grupo, recorta

TINTA = "Caoba"
PAPEL = "#FFFCF6"


def arco(x, y, rx, ry, inicio, fin, ancho, c=TINTA, tono=0):
    angulos = (math.radians(inicio + (fin - inicio) * i / 20) for i in range(21))
    return T(
        [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in angulos],
        c,
        ancho,
        tono,
        0.48,
        0.38,
    )


def ojos(expresion, pestanas):
    # La pupila roza el párpado en el lado de la mirada. Dejar respirar el blanco.
    piezas = []
    for x, y, factor in ((-0.72, 77.18, 1), (11.64, 77.3, 0.86)):
        w = 3.37 * factor
        h = 3.72 if expresion == "triste" else 4.15 if expresion == "sorpresa" else 3.96
        blanco = O(x, y, w, h, "Flor blanca", 3, n=36)
        dx, dy = (
            (1.10 * factor, 0.98)
            if expresion == "sorpresa"
            else (1.49 * factor, -0.56 if expresion == "triste" else 0.16)
        )
        piezas.extend(
            [
                blanco,
                recorta(
                    O(x + dx, y + dy, 1.63 * factor, 2.39, "Carbón-", 0, n=28), blanco
                ),
                O(x + dx - 0.52, y + dy + 1.02, 0.4, 0.47, "Flor blanca", 3),
                arco(x, y, w, h, 2, 188, 0.39),
                arco(x, y, w, h, 200, 283, 0.17, "Barro viejo", 0),
            ]
        )
        if pestanas:
            d = -1 if x < 0 else 1
            for v in (1.3, 2.2, 2.9):
                u = x + d * w * math.sqrt(1 - (v / h) ** 2)
                piezas.append(
                    T(
                        [
                            (u, y + v),
                            (u + 0.6 * d, y + v + 0.18),
                            (u + 0.94 * d, y + v + 0.92),
                        ],
                        TINTA,
                        0.24,
                        0,
                        0.95,
                    )
                )
    return piezas


def rasgos(persona, chica):
    cabeza = persona["base"]["cabeza"]
    # Nariz redondeada, pequeños toques de luz y pecas irregulares sobre la aguada.
    cabeza[-1:] = [
        T(
            [(5.1, 73.4), (6.27, 74.3), (7.66, 73.9), (7.92, 72.8), (7.23, 72.1)],
            TINTA,
            0.38,
            0,
        ),
        O(7.25, 73.53, 0.28, 0.25, "Flor blanca", 3),
    ]
    for x, y in (
        (-7, 71),
        (-5.9, 72),
        (-3.92, 71.5),
        (-5.23, 70.7),
        (12.55, 71.49),
        (13.9, 72.33),
        (14.61, 71.05),
    ):
        cabeza.append(O(x, y, 0.15 + 0.04 * (int(x) % 3), 0.15, "Barro viejo", 1))
    for e, cara in persona["caras"].items():
        if e in ("normal", "sorpresa", "triste", "habla"):
            cara["ojos"] = ojos(e, chica)
        if e in ("normal", "tierna"):
            cara["boca"] = [
                T(
                    [
                        (2, 69.86),
                        (3.24, 68.53),
                        (5.7, 67.85),
                        (8.1, 68.5),
                        (9.47, 69.96),
                    ],
                    TINTA,
                    0.38,
                    0,
                    0.9,
                    0.86,
                ),
                T([(8.85, 70.24), (9.45, 69.99), (9.86, 69.38)], TINTA, 0.32, 0),
            ]
        # Cejas finas, incluso con pelo claro.
        for q in cara["cabeza"]:
            centro = sum(y for x, y in q["p"]) / len(q["p"])
            q["p"] = [[x, round(centro + (y - centro) * 0.67, 2)] for x, y in q["p"]]
            q.update(c=TINTA, m=0)


def prendas(nina, nino):
    coletas = nina["peinados"]["coletas"]
    coletas["colores"].update({"clara": "Barro", "trigueña": "Barro"})
    coletas["piezas"]["frente"] = [
        arco(-0.85, 77.15, 5.9, 6.08, 8, 366, 0.84),
        arco(11.7, 77.23, 5.23, 5.94, 6, 364, 0.84),
        T([(4.9, 78.74), (5.78, 79.02), (6.65, 78.7)], TINTA, 0.72, 0, 1, 1),
        T([(-6.56, 78.43), (-10.2, 78.68), (-12.74, 78.14)], TINTA, 0.78, 0, 1, 0.88),
        arco(-0.85, 77.15, 5.44, 5.61, 107, 147, 0.31, "Flor blanca", 3),
        arco(11.7, 77.23, 4.8, 5.44, 98, 135, 0.31, "Flor blanca", 3),
    ]
    for q in coletas["piezas"]["pelo"]:
        if q["c"] == "Coral":
            q["c"] = "Verde oliva"
    jardinera = nina["ropas"]["jardinera"]["piezas"]["torso"]
    jardinera[:] = [
        q
        for q in jardinera
        if q.get("m") not in (2, 3)
        or q["c"] != "Flor crema"
        or max(y for x, y in q["p"]) > 54
    ]
    for q in jardinera:
        if q["c"] == "Turquesa":
            q["c"] = "Teja pizarra"
    jardinera.extend(
        [
            F(
                [
                    (-4, 52, 1),
                    (3.35, 52, 1),
                    (3.25, 47.9, 1),
                    (-0.35, 46.68, 1),
                    (-3.9, 47.9, 1),
                ],
                "Teja pizarra",
            ),
            T([(-3.54, 51.3), (2.9, 51.3)], "Teja pizarra", 0.24, 0, 1, 1),
        ]
    )
    for x in range(-11, 10, 2):
        y = 27.35 + 0.006 * x * x
        jardinera.append(
            T([(x, y), (x + 1.1, y - 0.01)], "Flor crema", 0.2, 2, 0.8, 0.8)
        )
    # Un girasol bordado y una falda violeta en la variante de suéter.
    sueter = nina["ropas"]["sueter"]["piezas"]
    for grupo_ in sueter.values():
        for q in grupo_:
            q["c"] = {
                "Granate": "Lila",
                "Mostaza": "Flor de guayacán",
                "Barro": "Mostaza",
            }.get(q["c"], q["c"])
    torso = sueter["torso"]
    torso[:] = [
        q for q in torso if not (q["c"] == "Flor de guayacán" and q.get("m") == 0)
    ]
    torso.extend(
        [
            T([(1, 40.5), (0.6, 44), (1.4, 49)], "Verde oliva", 0.5, 1, 1, 0.8),
            O(-0.8, 43.2, 2.4, 0.86, "Verde oliva", 1, -35),
        ]
    )
    for i in range(5):
        a = i * math.tau / 5
        torso.append(
            O(
                1.4 + 2.9 * math.cos(a),
                50 + 2.9 * math.sin(a),
                2.12,
                1.84,
                "Rosa buganvilla",
            )
        )
    torso.append(O(1.4, 50, 1.72, 1.72, "Mostaza"))
    # Los zapatos llevan una línea de suela que acompaña el giro de los tobillos.
    for personaje in (nino, nina):
        for ropa in personaje["ropas"].values():
            for lado in ("piernaI", "piernaD"):
                for q in ropa["piezas"].get(lado, []):
                    if q.get("m") == 2 and max(y for x, y in q["p"]) < 5.2:
                        q.pop("m")
                        q["l"] = 0.74
        for nombre, peinado in personaje["peinados"].items():
            for piel, tono in peinado["colores"].items():
                if tono == "Carbón-":
                    peinado["colores"][piel] = "Caoba-"
            # Mechones que salen de la línea de la frente.
            if nombre in ("coletas", "trenzas", "corto", "flequillo", "melena"):
                peinado["piezas"]["pelo"].extend(
                    [
                        T(
                            [(-11, 94), (-9, 99.5), (-3, 102.9), (2, 102.5)],
                            "pelo",
                            0.27,
                            0,
                        ),
                        T([(2.1, 100.1), (6.6, 102.8), (12.6, 101.5)], "pelo", 0.29, 0),
                        T([(-10, 91), (-16, 88), (-19.7, 82.6)], "pelo", 0.3, 0),
                        T([(12.2, 97.8), (17.5, 92), (19.9, 86)], "pelo", 0.25, 0),
                    ]
                )
    camiseta = nino["ropas"]["camiseta"]["piezas"]["torso"]
    for q in camiseta:
        if q["c"] == "Flor crema":
            q.update(c="Flor blanca", m=3)
            # Cada franja se adapta al ancho del torso en esa altura.
            for punto in q["p"]:
                x, y = punto
                punto[0] = round(-0.46 + (x + 0.86) * (0.84 + (55 - y) * 0.019), 2)


def dibujar(original):
    d = deepcopy(original)
    nena, nene = (d["protagonista"][k] for k in ("nina", "nino"))
    rasgos(nena, True)
    rasgos(nene, False)
    prendas(nena, nene)
    # Los dos niños secundarios utilizan el mismo patrón a escalas distintas.
    for nombre, chico, esc in (("amigo", nene, 1), ("hermanita", nena, 0.8)):
        sec = d["secundarios"][nombre]
        for exp, cara in chico["caras"].items():
            for k, v in cara.items():
                sec["caras"][exp][k] = grupo(v, kx=esc, ky=esc)
        sec["base"]["cabeza"] = grupo(chico["base"]["cabeza"], kx=esc, ky=esc)
    return d


def aguada(g, pos, tonos, plano, piel, luz, hueco, lin):
    """Aguada granulada sobre papel de algodón, en coordenadas de reposo."""
    sombra, medio, base, claro = tonos
    if plano == "linea":
        return lin("#352523")
    if plano == "tinta":
        return lin("#241812")
    fino = g.ruido(0.095, pos, 2)
    if isinstance(plano, int):
        if sum(base[:3]) < 0.2:
            return base
        return g.mez(g.rampa(fino, 0.40, 0.72, 0.012, 0), base, lin(PAPEL))
    nube = g.ruido(0.011, pos, 0)
    sal = g.ruido(0.06, pos, 1)
    borde = g.attr("borde")
    claro_oscuro = g.m("SUBTRACT", luz, g.m("MULTIPLY", hueco, 0.22))
    mancha = g.m("ADD", g.m("MULTIPLY", nube, 0.64), g.m("MULTIPLY", sal, 0.36))
    color = g.mez(
        g.rampa(claro_oscuro, 0.58, 0.01, 0, 0.38 if piel else 0.58), base, medio
    )
    color = g.mez(g.rampa(mancha, 0.42, 0.68, 0, 0.21 if piel else 0.49), color, claro)
    color = g.mez(g.rampa(mancha, 0.50, 0.22, 0, 0.18 if piel else 0.46), color, medio)
    pigmento = g.rampa(borde, 0.17, 0.008, 0, 0.23 if piel else 0.45)
    color = g.mez(pigmento, color, sombra)
    grano = g.rampa(fino, 0.3, 0.77, 0.009 if sum(base[:3]) < 0.36 else 0.033, 0)
    return g.mez(grano, color, lin(PAPEL))
