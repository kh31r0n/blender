"""Las siete vistas dibujadas del pelo y sus cámaras, en los ejes de cabeza.py (x derecha del dibujo, y abajo desde el iris, z hacia quien mira).

F, A y B: capa_pelo.jpg (las cámaras de la cara). C, N y D: espalda_tres_cuartos.jpg. P: perfil de perfil_y_espalda.jpg.
C se resolvió con seis rasgos de la cara; D es C en espejo; N comparte su escala.
"""
import math, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [p for p in (AQUI, ANIME, os.path.join(ANIME, "medidas")) if p not in sys.path]
ANCHO = 1617
HOJA = {"F": ("capa_pelo", (3, 0, 533, 604)), "A": ("capa_pelo", (543, 0, 510, 604)), "B": ("capa_pelo", (1082, 0, 531, 604)), "C": ("espalda_tres_cuartos", (36, 0, 500, 604)), "N": ("espalda_tres_cuartos", (540, 0, 536, 604)), "D": ("espalda_tres_cuartos", (1081, 0, 500, 604)), "P": ("perfil_y_espalda", (60, 90, 280, 380))}
_C = (.7784, -1.9775, -.152, -.0087, 154.28, 254.16)


def camaras():
    import calva as CA, resolver_cara as RC
    c = CA.camaras(293.7); s, a, b, r, x, y = _C; M = RC.giro(a, b, r); c["C"] = (s, M, np.array([x, y])); E = np.diag([-1., 1, 1]); c["D"] = (s, E @ M @ E, np.array([ANCHO - x, y])); c["N"] = (.77, RC.giro(math.pi, 0, 0), np.array([808.5, 246.5])); return c


def camara(v, esc=2):
    """Pone la cámara de la escena en la vista dibujada."""
    import bpy, cabeza as K; from mathutils import Matrix, Vector
    s, M, t = camaras()[v]; x0, y0, w, h = HOJA[v][1]; W = lambda q: Vector((q[0], -q[2], -q[1])); c = M.T @ np.array([(x0 + w / 2 - t[0]) / s, (y0 + h / 2 - t[1]) / s, 0]); ex, ey, ez = W(M[0]), -W(M[1]), W(M[2]); p = Vector(K.mundo(c)) + ez * 2; sc = bpy.context.scene; ca = bpy.data.objects.get("cámara") or bpy.data.objects.new("cámara", bpy.data.cameras.new("c"))
    if not ca.users_collection: sc.collection.objects.link(ca)
    ca.data.type = "ORTHO"; ca.data.ortho_scale = max(w, h) / s * K.U; ca.matrix_world = Matrix((ex, ey, ez)).transposed().to_4x4(); ca.matrix_world.translation = p; sc.camera = ca; k = esc / s if v == "P" else esc; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = round(w * k), round(h * k), 100
