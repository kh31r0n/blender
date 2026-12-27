"""Hoja de modelo del traje: qué punto del mundo es cada píxel de referencia/antagonista_lamina.png, en sus tres vistas ortográficas.

F = frente, P = perfil (el personaje mira a la derecha del papel: se ve su lado derecho) y D = espalda. Mundo en metros: mira a -Y y su izquierda es +X.
"""
import os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); HOJA = os.path.join(AQUI, "referencia", "antagonista_lamina.png")
MM, SUELO = .00256, 959.0            # metros por píxel y altura del suelo en el papel
EJE_F, EJE_D, EJE_P = 134.5, 728.5, 528.0   # eje del cuerpo en el frente y la espalda; píxel del perfil donde y = 0
CAJA = {"F": (20, 280, 250, 975), "P": (474, 280, 616, 975), "D": (615, 280, 845, 975)}   # recorte de cada vista
DIR = {"F": (0, -1, 0), "P": (-1, 0, 0), "D": (0, 1, 0)}   # hacia la cámara


def z(py): return (SUELO - np.asarray(py, float)) * MM
def fx(px): return (np.asarray(px, float) - EJE_F) * MM          # frente: x del mundo
def py_(px): return -(np.asarray(px, float) - EJE_P) * MM         # perfil: y del mundo
def ver(P, v):
    """Puntos del mundo -> píxeles de la vista v."""
    P = np.asarray(P, float); y = SUELO - P[..., 2] / MM; x = {"F": EJE_F + P[..., 0] / MM, "D": EJE_D - P[..., 0] / MM, "P": EJE_P - P[..., 1] / MM}[v]; return np.stack([x, y], -1)


def camara(v, caja=None, k=4):
    """Cámara ortográfica que encuadra exactamente el recorte de la vista. Devuelve el objeto y el tamaño de la imagen."""
    import bpy; from mathutils import Vector
    x0, y0, x1, y1 = caja or CAJA[v]; w, h = (x1 - x0) * MM, (y1 - y0) * MM; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d = Vector(DIR[v]); c = {"F": Vector((fx(cx), 0, z(cy))), "D": Vector((-(cx - EJE_D) * MM, 0, z(cy))), "P": Vector((0, py_(cx), z(cy)))}[v]
    o = bpy.data.objects.get("Cámara de lámina") or bpy.data.objects.new("Cámara de lámina", bpy.data.cameras.new("lámina"))
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    o.data.type = "ORTHO"; o.data.ortho_scale = max(w, h); o.location = c + d * 4; o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc = bpy.context.scene; sc.camera = o; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int((x1 - x0) * k), int((y1 - y0) * k), 100; return o
