"""Encaje suave de UV entre el modelo 3D (v4) y los dibujos de referencia.

Las diferencias mayores de 8 px (escote en V, caída de puños y vuelta de la cadera) ya están corregidas en la malla (`ropa.py`).
Aquí se marcan parejas de puntos de control ((x_modelo, y_modelo), (x_dibujo, y_dibujo)) con desvíos ≤ 6 px en cuello, V,
hombros, mangas, puños, cíngulo, bordes del manto y bajo para que los bordes de cada prenda queden a ±2 px del dibujo.

Uso:
    blender -b Jesus_anime_v4.blend --factory-startup -P pintado/encaje.py -- --comprobar
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path: sys.path.insert(0, ANIME)

import numpy as np
from pintado import laminas as L

# Parejas ((x_mod, y_mod), (x_dib, y_dib)) en píxeles 1× (864 × 1152) para la vista frontal.
# Todos los desplazamientos son suaves (≤ 6 px) y anclan bordes e interiores de cada prenda.
PARES_TUNICA_FRENTE = [
    # Escote redondo y V del cuello
    ((380.0, 266.0), (380.0, 265.5)),
    ((392.0, 275.0), (392.0, 274.0)),
    ((405.5, 283.5), (405.5, 281.0)),
    ((411.0, 306.0), (411.0, 304.0)),
    ((415.5, 319.5), (416.0, 321.0)),
    ((425.0, 301.0), (425.0, 302.0)),
    ((434.0, 283.0), (434.0, 282.0)),
    ((450.0, 275.0), (450.0, 276.0)),
    ((466.0, 266.0), (466.0, 267.5)),
    ((478.0, 259.0), (478.0, 258.0)),
    # Hombro y manga derecha del personaje (izquierda de la imagen)
    ((344.0, 260.0), (347.0, 260.0)),
    ((320.0, 280.0), (317.0, 280.0)),
    ((306.0, 300.0), (307.0, 300.0)),
    ((299.0, 330.0), (299.0, 330.0)),
    ((293.0, 360.0), (295.0, 360.0)),
    ((283.0, 400.0), (286.0, 400.0)),
    ((271.0, 450.0), (273.0, 450.0)),
    ((261.0, 500.0), (263.0, 500.0)),
    ((254.0, 545.0), (256.0, 545.0)),
    # Puño derecho (izquierda imagen) y borde interior de manga
    ((262.0, 560.0), (262.0, 561.0)),
    ((280.0, 568.0), (280.0, 566.0)),
    ((298.0, 575.0), (298.0, 570.5)),
    ((311.0, 575.0), (311.0, 573.0)),
    ((323.0, 500.0), (322.0, 500.0)),
    ((329.0, 450.0), (330.0, 450.0)),
    # Puño acampanado izquierdo (derecha imagen)
    ((492.0, 430.0), (492.0, 431.0)),
    ((535.0, 433.0), (535.0, 434.0)),
    ((566.0, 496.0), (567.0, 498.0)),
    ((548.0, 539.0), (548.0, 541.0)),
    ((524.0, 553.0), (525.0, 555.0)),
    ((502.0, 526.0), (502.0, 525.0)),
    # Anclas centrales en pecho y cintura
    ((385.0, 380.0), (385.0, 380.0)),
    ((385.0, 465.0), (385.0, 465.0)),
    # Falda (bordes izquierdo, derecho y bajo)
    ((307.0, 780.0), (309.0, 780.0)),
    ((303.0, 830.0), (305.0, 830.0)),
    ((300.0, 880.0), (300.0, 880.0)),
    ((295.0, 930.0), (297.0, 930.0)),
    ((292.0, 965.0), (296.0, 965.0)),
    ((315.0, 982.0), (315.0, 980.0)),
    ((390.0, 994.0), (390.0, 994.0)),
    ((450.0, 996.0), (450.0, 997.0)),
    ((520.0, 992.0), (520.0, 992.0)),
    ((566.0, 780.0), (567.0, 780.0)),
    ((572.0, 830.0), (571.0, 830.0)),
    ((577.0, 880.0), (577.0, 880.0)),
    ((582.0, 930.0), (583.0, 930.0)),
    ((586.0, 965.0), (585.0, 965.0)),
]

PARES_MANTO_FRENTE = [
    # Hombro y borde interior sobre el pecho
    ((505.0, 235.0), (506.0, 235.0)),
    ((480.0, 260.0), (479.0, 260.0)),
    ((468.0, 292.0), (466.0, 292.0)),
    ((460.0, 320.0), (457.0, 320.0)),
    ((452.0, 350.0), (450.0, 350.0)),
    ((446.0, 380.0), (444.0, 380.0)),
    ((442.0, 410.0), (438.5, 410.0)),
    ((440.0, 430.0), (436.5, 430.0)),
    # Borde exterior derecho del manto (hombro -> caída baja)
    ((532.0, 245.0), (531.0, 245.0)),
    ((563.0, 260.0), (562.0, 260.0)),
    ((571.0, 268.0), (566.0, 268.0)),
    ((576.0, 280.0), (573.0, 280.0)),
    ((585.0, 300.0), (584.0, 300.0)),
    ((596.0, 330.0), (592.0, 330.0)),
    ((606.0, 360.0), (604.0, 360.0)),
    ((616.0, 400.0), (615.0, 400.0)),
    ((628.0, 450.0), (629.0, 450.0)),
    ((633.0, 500.0), (630.0, 500.0)),
    ((631.0, 550.0), (629.0, 550.0)),
    ((636.0, 600.0), (634.0, 600.0)),
    ((637.0, 650.0), (635.0, 650.0)),
    ((628.0, 700.0), (624.0, 700.0)),
    ((615.0, 750.0), (616.0, 750.0)),
    ((606.0, 780.0), (612.0, 780.0)),
    ((598.0, 800.0), (596.0, 800.0)),
    ((574.0, 822.0), (575.0, 823.0)),
    # Caídas centrales del manto
    ((431.0, 660.0), (431.0, 660.0)),
    ((431.0, 768.0), (431.0, 770.0)),
    ((458.0, 780.0), (458.0, 780.0)),
    ((502.0, 840.0), (502.0, 841.0)),
    ((532.0, 840.0), (532.0, 841.0)),
    ((555.0, 818.0), (555.0, 820.0)),
    # Vuelta de la cadera izquierda de la imagen
    ((415.0, 495.0), (415.0, 495.0)),
    ((340.0, 542.0), (340.0, 543.0)),
    ((311.0, 565.0), (309.0, 565.0)),
    ((302.0, 595.0), (303.0, 595.0)),
    ((303.0, 640.0), (298.0, 640.0)),
    ((298.0, 690.0), (297.0, 690.0)),
    ((298.0, 735.0), (299.0, 735.0)),
    ((311.0, 758.0), (311.0, 759.0)),
    ((365.0, 710.0), (365.0, 710.0)),
    ((408.0, 650.0), (408.0, 650.0)),
]

PARES_CUERDA_FRENTE = [
    ((336.0, 476.0), (336.0, 476.0)),
    ((361.0, 488.0), (361.0, 488.0)),
    ((418.0, 486.0), (418.0, 486.0)),
    ((341.0, 585.0), (341.0, 585.0)),
    ((339.0, 648.0), (339.0, 648.0)),
    ((365.0, 605.0), (365.0, 605.0)),
    ((364.0, 670.0), (364.0, 670.0)),
]

PARES_PIEL_FRENTE = [
    # Cuello y mano que sujeta el manto
    ((430.0, 260.0), (430.0, 260.0)),
    ((421.0, 450.0), (421.0, 450.0)),
    ((435.0, 439.0), (435.0, 439.0)),
    ((465.0, 468.0), (465.0, 468.0)),
    ((515.0, 465.0), (515.0, 465.0)),
]


def encajes_por_pieza():
    """Diccionario `{clave_pieza: {vista: pares}}` listo para `laminas.proyectar_todo`."""
    return {
        "tunica": {"frente": PARES_TUNICA_FRENTE},
        "manto": {"frente": PARES_MANTO_FRENTE},
        "cuerda": {"frente": PARES_CUERDA_FRENTE},
        "piel": {"frente": PARES_PIEL_FRENTE},
    }


def comprobar_encaje():
    """Verifica que ningún par de control supere 8 px antes de encajar y que tras deformar las UV todos queden a ≤ 2 px."""
    todo = encajes_por_pieza()
    mal = []
    for clave, vistas in todo.items():
        for v, pares in vistas.items():
            src = np.array([a for a, _ in pares], float)
            dst = np.array([b for _, b in pares], float)
            prev = np.hypot(*(dst - src).T)
            warped = L.deformar_xy(src, pares)
            res = np.hypot(*(dst - warped).T)
            ok_prev = float(prev.max()) <= 8.0
            ok_post = float(res.max()) <= 2.0
            print(f"ENCAJE {clave:8s} ({v}): {len(pares):2d} puntos | desvío previo máx {prev.max():.2f} px | tras encaje med {np.median(res):.2f} px, máx {res.max():.2f} px")
            if not ok_prev or not ok_post:
                mal.append((clave, v, float(prev.max()), float(res.max())))
    print("RESULTADO_ENCAJE", "BIEN" if not mal else f"MAL {mal}")
    return not mal


if __name__ == "__main__":
    ok = comprobar_encaje()
    sys.exit(0 if ok else 1)
