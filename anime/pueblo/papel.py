"""Hoja de modelo de los hombres del pueblo: qué punto del mundo es cada píxel de referencia/pescador_lamina.jpeg, en sus tres vistas ortográficas.

F = frente, P = perfil (mira a la derecha del papel: se ve su lado derecho) y D = espalda. Mundo en metros: mira a -Y y su izquierda es +X.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); PERS = os.path.join(ANIME, "personajes")
for p in (os.path.join(ANIME, "medidas"), os.path.join(ANIME, "capas"), ANIME, PERS, AQUI):   # la última en entrar es la primera donde se busca
    if p in sys.path: sys.path.remove(p)
    sys.path.insert(0, p)
import numpy as np
HOJA = os.path.join(AQUI, "referencia", "pescador_lamina.jpeg")
MM, SUELO = .002687, 790.0                 # metros por píxel y altura del suelo en el papel
EJE_F, EJE_D, EJE_P = 183.0, 844.0, 618.0   # eje del cuerpo en el frente y la espalda; píxel del perfil donde y = 0
CAJA = {"F": (62, 140, 306, 800), "P": (552, 140, 706, 800), "D": (722, 140, 966, 800)}   # recorte de cada vista
DIR = {"F": (0, -1, 0), "P": (-1, 0, 0), "D": (0, 1, 0)}   # hacia la cámara


def z(py): return (SUELO - np.asarray(py, float)) * MM
def alto(z_): return SUELO - np.asarray(z_, float) / MM
def fx(px): return (np.asarray(px, float) - EJE_F) * MM          # frente: x del mundo
def py_(px): return -(np.asarray(px, float) - EJE_P) * MM         # perfil: y del mundo
def ver(P, v):
    """Puntos del mundo -> píxeles de la vista v."""
    P = np.asarray(P, float); y = SUELO - P[..., 2] / MM; x = {"F": EJE_F + P[..., 0] / MM, "D": EJE_D - P[..., 0] / MM, "P": EJE_P - P[..., 1] / MM}[v]; return np.stack([x, y], -1)


def mundo(x, y, p):
    """Desde el papel: x con signo (+ = izquierda del personaje), en píxeles desde el eje; altura y; píxel p del perfil."""
    x, y, p = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(p, float)); return np.stack([x * MM, py_(p), z(y)], -1)


def camara(v, caja=None, k=4):
    """Cámara ortográfica que encuadra exactamente el recorte de la vista."""
    import bpy; from mathutils import Vector
    x0, y0, x1, y1 = caja or CAJA[v]; w, h = (x1 - x0) * MM, (y1 - y0) * MM; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d = Vector(DIR[v]); c = {"F": Vector((fx(cx), 0, z(cy))), "D": Vector((-(cx - EJE_D) * MM, 0, z(cy))), "P": Vector((0, py_(cx), z(cy)))}[v]
    o = bpy.data.objects.get("Cámara de lámina") or bpy.data.objects.new("Cámara de lámina", bpy.data.cameras.new("lámina"))
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    o.data.type = "ORTHO"; o.data.ortho_scale = max(w, h); o.location = c + d * 4; o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc = bpy.context.scene; sc.camera = o; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int((x1 - x0) * k), int((y1 - y0) * k), 100; return o
