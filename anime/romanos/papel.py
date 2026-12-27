"""Hojas de modelo del centurión: qué punto del mundo es cada píxel de sus vistas ortográficas. Mundo en metros: mira a -Y y su izquierda es +X.

Vistas: F frente, T tres cuartos, P perfil (mira a la derecha del papel: se ve su lado derecho) y D espalda.
    «cuerpo»   referencia/centurion_cuerpo.jpeg: en ropa interior, brazos caídos
    «vestido»  referencia/centurion_lamina.jpeg: con todo
    «escena»   referencia/centurion_escena.jpeg: el frente vestido, a más resolución
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); PERS = os.path.join(ANIME, "personajes")
for p in (os.path.join(ANIME, "medidas"), os.path.join(ANIME, "capas"), ANIME, PERS, AQUI):   # la última en entrar es la primera donde se busca
    if p in sys.path: sys.path.remove(p)
    sys.path.insert(0, p)
import numpy as np

CONS, REF = os.path.join(AQUI, "construido"), os.path.join(AQUI, "referencia")
GIRO = {"F": 0.0, "T": 45.0, "P": 67.0, "D": 180.0}   # cuánto rodea la cámara al personaje hacia su derecha; la «lateral» de las hojas no es un perfil puro (se midió con la separación de los tobillos)
ESTATURA = 1.83   # de la planta a lo alto del cráneo


def ejes(v):
    """Dirección hacia la cámara y hacia la derecha del papel."""
    a = np.radians(GIRO[v] if isinstance(v, str) else v); return np.array([-np.sin(a), -np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0])


class Hoja:
    """mm: metros por píxel; suelo: fila del suelo; eje: columna del eje del cuerpo en cada vista; caja: recorte de cada vista (x0, y0, x1, y1); ladea: (filas, píxeles) que se corre el eje, si la figura está algo inclinada."""
    def __init__(s, archivo, mm, suelo, eje, caja, ladea=None, giro=None): s.archivo, s.mm, s.suelo, s.eje, s.caja, s.ladea, s.giro = os.path.join(REF, archivo), mm, suelo, eje, caja, ladea or {}, {**GIRO, **(giro or {})}
    def ejes(s, v): return ejes(s.giro[v])
    def ver(s, P, v):
        """Puntos del mundo -> píxeles de la hoja en la vista v."""
        P = np.asarray(P, float); y = s.suelo - P[..., 2] / s.mm; return np.stack([s.eje[v] + s.corre(v, y) + P @ s.ejes(v)[1] / s.mm, y], -1)
    def corre(s, v, fila): return np.interp(fila, *s.ladea[v]) if v in s.ladea else 0.0
    def z(s, fila): return (s.suelo - np.asarray(fila, float)) * s.mm
    def fila(s, z): return s.suelo - np.asarray(z, float) / s.mm
    def h(s, col, v): return (np.asarray(col, float) - s.eje[v]) * s.mm   # hacia la derecha del papel


CUERPO = Hoja("centurion_cuerpo.jpeg", ESTATURA / 1269, 1590, {"F": 379.5, "T": 948.0, "P": 1439.0, "D": 1954.0}, {"F": (130, 300, 640, 1610), "T": (735, 300, 1175, 1610), "P": (1290, 300, 1620, 1610), "D": (1700, 300, 2210, 1610)}, {"F": ((850, 1080, 1320, 1500), (0, 2.5, 4, 5.5))})

VESTIDO = Hoja("centurion_lamina.jpeg", .00292, 793, {"F": 187.0, "T": 478.0, "P": 721.0, "D": 978.0}, {"F": (40, 150, 335, 805), "T": (333, 150, 602, 805), "P": (588, 150, 840, 805), "D": (843, 150, 1108, 805)})
ESCENA = Hoja("centurion_escena.jpeg", .00176, 1135, {"F": 430.0}, {"F": (180, 75, 690, 1150)})
K_ = 1.0416; _c = lambda *q: tuple(int(round(x * K_)) for x in q)   # las hojas de cabeza y de pelo se midieron a 2212 puntos de ancho
# la cabeza se modela en píxeles de la cara (personajes/craneo.py: 0,6 mm, con el iris en el origen) y se coloca en el cuerpo con esta escala y este sitio del iris
CARA_ESC, CARA_Y, CARA_Z, CARA_PX = .936, -.082, 1.710, .8177   # CARA_PX: píxeles de la cara por punto medido de la hoja
def _cabeza(archivo, x, y0, caja): mm = .0006 * CARA_ESC * CARA_PX / K_; return Hoja(archivo, mm, y0 * K_ + CARA_Z / mm, {"F": x["F"] * K_, "P": x["P"] * K_ + CARA_Y / mm, "D": x["D"] * K_, "T": x["T"] * K_}, caja, None, {"P": 90.0, "T": 38.0})
CABEZA = _cabeza("centurion_cabeza.jpeg", {"F": 337.5, "P": 1516, "D": 1877, "T": 860}, 755, {"F": _c(105, 490, 568, 1230), "T": _c(604, 490, 1036, 1230), "P": _c(1098, 490, 1602, 1230), "D": _c(1630, 490, 2122, 1230)})
PELO = _cabeza("centurion_pelo.png", {"F": 327.5, "P": 1522, "D": 1880, "T": 840}, 794, {"F": _c(120, 500, 535, 1000), "T": _c(612, 500, 1066, 1000), "P": _c(1136, 500, 1600, 1000), "D": _c(1668, 500, 2094, 1000)})


def camara(H, v, caja=None, k=1.0):
    """Cámara ortográfica que encuadra exactamente el recorte de la vista v de la hoja H, a k puntos por píxel."""
    import bpy; from mathutils import Vector
    x0, y0, x1, y1 = caja or H.caja[v]; d, r = H.ejes(v); c = r * H.h((x0 + x1) / 2, v); w, h = (x1 - x0) * H.mm, (y1 - y0) * H.mm; sc = bpy.context.scene
    o = bpy.data.objects.get("Cámara de lámina") or bpy.data.objects.new("Cámara de lámina", bpy.data.cameras.new("lámina"))
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    o.data.type = "ORTHO"; o.data.ortho_scale = max(w, h); o.location = Vector((*c[:2], float(H.z((y0 + y1) / 2)))) + Vector(d) * 5; o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = round((x1 - x0) * k), round((y1 - y0) * k), 100; return o
