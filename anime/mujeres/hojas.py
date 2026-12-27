"""Láminas de María: qué punto del mundo es cada píxel de sus hojas, en las vistas ortográficas.

La hoja que manda es referencia/maria_manto.jpeg (con manto; la de más resolución). Todas las medidas del cuerpo y de la ropa van en sus píxeles.
Las de «sin manto» (maria_sin_manto y maria_sin_pelo), a la mitad de tamaño, se llevan a esos mismos píxeles con SIN_Y y SIN_K.

Mundo en metros: el personaje mira a -Y y su izquierda es +X. Vistas: F frente, D espalda, P perfil izquierdo (mira a la izquierda del papel) y
Q perfil derecho (mira a la derecha; solo en las hojas sin manto).
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); PERS = os.path.join(ANIME, "personajes")
for p in (os.path.join(ANIME, "medidas"), os.path.join(ANIME, "capas"), ANIME, PERS, AQUI):   # la última en entrar es la primera donde se busca
    if p in sys.path: sys.path.remove(p)
    sys.path.insert(0, p)
import numpy as np

REF = os.path.join(AQUI, "referencia")
MM, SUELO = .00278, 704.0        # metros por píxel y altura del suelo en el papel: 1,62 m de la planta a la coronilla
EJE = {"F": 190.0, "D": 908.5}   # eje del cuerpo en el frente y la espalda
EJE_P = 676.0                    # píxel del perfil donde y = 0
CAJA = {"F": (80, 100, 300, 712), "P": (600, 100, 765, 712), "D": (800, 100, 1015, 712)}
DIR = {"F": (0, -1, 0), "P": (1, 0, 0), "Q": (-1, 0, 0), "D": (0, 1, 0)}   # hacia la cámara

# hoja sin pelo (fila de arriba), a la mitad de tamaño: enseña la túnica sin melena ni manto delante. Altura en su papel -> altura en la hoja con manto; a lo ancho, SIN_K
SIN_Y = ((60.0, 121.5), (102.0, 202.0), (113.6, 218.6), (125.0, 245.0), (170.0, 328.0), (182.4, 351.0), (203.0, 394.5), (210.0, 409.0), (322.0, 654.5), (348.6, 704.0))
SIN_K = 2.0
SIN_EJE = {"NF": 188.2, "ND": 927.8, "NQ": 669.4}
# vista: (archivo, recorte en su papel, hacia la cámara)
VISTAS = {"F": ("maria_manto", CAJA["F"], DIR["F"]), "P": ("maria_manto", CAJA["P"], DIR["P"]), "D": ("maria_manto", CAJA["D"], DIR["D"]),
          "NF": ("maria_sin_pelo", (132, 50, 245, 356), DIR["F"]), "NQ": ("maria_sin_pelo", (628, 50, 712, 356), DIR["Q"]), "ND": ("maria_sin_pelo", (870, 50, 985, 356), DIR["D"])}


# hoja repintada por el usuario sobre maria_hoja.jpg (2026-12-26): es la que manda en el acabado. Conserva los encuadres de hoja_mujer.foto, así que cada píxel tiene su punto del modelo.
# vista: (grados de la cámara, centro del cuadro en el mundo, metros de alto, píxel (x, y) del recorte en maria_hoja.jpg y su lado (ancho, alto)). S sin manto, M con manto, C las caras grandes
HOJA_K = 3008 / 3500   # píxel de la imagen repintada por píxel de maria_hoja.jpg
FOTOS = {**{f"{m}{v}": (g, (0, 0, .82), 1.76, (10 + i * 460, 10 + j * 760), (392, 728)) for j, m in enumerate("MS") for i, (v, g) in enumerate((("F", 0), ("T", -40), ("P", -90), ("D", 180)))},
         "CF": (0, (0, -.03, 1.475), .40, (1880, 20), (760, 760)), "CT": (-38, (0, -.03, 1.475), .40, (2680, 20), (760, 760))}
def _dir(g): a = np.radians(g); return (float(-np.sin(a)), float(-np.cos(a)), 0.0)
VISTAS.update({v: ("maria_pintada", tuple(q * HOJA_K for q in (x, y, x + w, y + h)), _dir(g)) for v, (g, _, _, (x, y), (w, h)) in FOTOS.items()})

K = {**{v: 5 for v in FOTOS}, "CF": 3, "CT": 3, "F": 5, "P": 5, "D": 5, "NF": 9, "NQ": 9, "ND": 9}   # puntos por píxel del papel en el calcado de cada vista
CONS = os.path.join(AQUI, "construido")


def z(y): return (SUELO - np.asarray(y, float)) * MM
def alto(z_): return SUELO - np.asarray(z_, float) / MM
def fondo(p): return (np.asarray(p, float) - EJE_P) * MM           # píxel del perfil -> y del mundo (más a la izquierda = más adelante)
def perfil(y_): return EJE_P + np.asarray(y_, float) / MM


def mundo(x, y, p):
    """Desde el papel: x con signo (+ = izquierda del personaje), en píxeles desde el eje; altura y; píxel p del perfil."""
    x, y, p = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(p, float)); return np.stack([x * MM, fondo(p), z(y)], -1)


def ver(P, v):
    """Puntos del mundo -> píxeles de la hoja de esa vista. La vista Q sale en el papel del perfil, en espejo."""
    P = np.asarray(P, float); y = SUELO - P[..., 2] / MM
    if v in FOTOS: g, c, al, (x0, y0), (w, h) = FOTOS[v]; a = np.radians(g); m = al / h; return np.stack([x0 + w / 2 + ((P[..., 0] - c[0]) * np.cos(a) - (P[..., 1] - c[1]) * np.sin(a)) / m, y0 + h / 2 - (P[..., 2] - c[2]) / m], -1) * HOJA_K
    if v[0] == "N": a, b = np.array(SIN_Y).T; e = SIN_EJE[v]; x = {"NF": e + P[..., 0] / MM / SIN_K, "ND": e - P[..., 0] / MM / SIN_K, "NQ": e - P[..., 1] / MM / SIN_K}[v]; return np.stack([x, np.interp(y, b, a)], -1)
    x = {"F": EJE["F"] + P[..., 0] / MM, "D": EJE["D"] - P[..., 0] / MM}.get(v); return np.stack([EJE_P + P[..., 1] / MM if x is None else x, y], -1)


def camara(v="F", caja=None, k=4):
    """Cámara ortográfica que encuadra exactamente el recorte de la vista."""
    import bpy; from mathutils import Vector
    x0, y0, x1, y1 = caja or CAJA["P" if v == "Q" else v]; w, h = (x1 - x0) * MM, (y1 - y0) * MM; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d = Vector(DIR[v])
    c = {"F": Vector(((cx - EJE["F"]) * MM, 0, z(cy))), "D": Vector((-(cx - EJE["D"]) * MM, 0, z(cy)))}.get(v) or Vector((0, float(fondo(cx)), z(cy)))
    o = bpy.data.objects.get("Cámara de lámina") or bpy.data.objects.new("Cámara de lámina", bpy.data.cameras.new("lámina"))
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    o.data.type = "ORTHO"; o.data.ortho_scale = max(w, h); o.location = c + d * 4; o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene; sc.camera = o; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int((x1 - x0) * k), int((y1 - y0) * k), 100; return o
