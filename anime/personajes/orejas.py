"""Orejas de los personajes: una pieza propia por lado, con el contorno, los pliegues y las sombras calcados de la hoja de modelo (referencia/antagonista_calvo.jpeg).

La oreja se dibuja en su plano: u, píxeles desde donde nace en la cara (0) hasta el borde de atrás (51), e y, la altura de la cara. De ahí pasa al espacio: el nacimiento va pegado
a la cabeza y el borde sale hasta el ancho visto de frente. Las sombras y las líneas usan el mismo plano, así que siguen a la oreja si cambia de tamaño (clave «oreja» de la cara).
"""
import numpy as np
from mathutils import Vector
import craneo as CR
import cabeza as K
from cabeza import catmull, paso, trazo

_ = lambda *q: [((510 - a) / 7.14, b * .14 - 64) for a, b in q]   # de la ampliación de tres cuartos a (u, y)
BORDE = _((500, 410), (450, 337), (400, 285), (350, 258), (305, 250), (255, 268), (210, 310), (180, 370), (165, 430), (152, 520), (147, 590), (165, 655), (215, 727), (290, 820), (360, 903), (410, 950), (460, 970), (510, 966), (556, 950)) + [(-11, 58), (-12, 34), (-10, 10), (-5, -3)]   # desde (556, 950) va por dentro de la cabeza
FOSA = _((225, 552), (217, 470), (230, 402), (260, 352), (300, 337), (345, 356), (395, 406), (433, 465), (450, 500), (425, 505), (392, 500), (352, 482), (318, 468), (290, 492), (262, 515), (242, 560))   # hueco de arriba, a media sombra
CONCHA = _((440, 486), (462, 540), (480, 582), (465, 607), (432, 642), (441, 682), (480, 730), (507, 778), (506, 810), (482, 815), (420, 796), (365, 760), (331, 702), (318, 642), (325, 582), (350, 541), (395, 513))
# (puntos, grosor, forma, material)
LINEAS = ((_((224, 556), (217, 470), (230, 402), (260, 352), (300, 337)), 1.2, "llega", "medio"), (_((285, 340), (345, 356), (395, 406), (435, 468), (462, 540), (480, 582), (465, 607), (432, 642), (441, 682), (480, 730)), 1.7, "fino", "pliegue"),
          (_((470, 715), (507, 778), (506, 811), (480, 815), (420, 796), (365, 760), (331, 702), (318, 642), (325, 582), (350, 541), (395, 513), (436, 486)), 1.6, "fino", "pliegue"), (_((304, 472), (326, 432), (362, 396)), 1.5, "llega", "medio"), (_((216, 600), (250, 660), (302, 718)), 1.1, "fino", "suave"))
CENTRO, NU, NR = np.array([25.0, 18.0]), 132, 20


class Oreja:
    """Una oreja (lado 1, izquierda del personaje; -1, derecha). arbol: el de la cabeza ya subdividida."""
    def __init__(s, arbol, c, lado):
        s.lado = lado; o = c["oreja"]; s.sale, s.fondo, s.nace, s.alto, s.baja = o["ancho"], o["fondo"], o.get("nace", -126), o.get("alto", 1.0), o.get("baja", 0.0); y = np.arange(-60, 110, 4.0); s.y = y
        s.x = np.array([(lambda h: h[0].x if h[0] else 100.0)(arbol.ray_cast(Vector((300, k, s.nace)), Vector((-1, 0, 0)))) for k in y])
    def __call__(s, u, y, h=0.0):
        """Punto del plano de la oreja, separado h de ella hacia fuera."""
        u, y = np.asarray(u, float), np.asarray(y, float); Y = 18 + (y - 18) * s.alto + s.baja; x0 = np.interp(Y, s.y, s.x) + 1.4; f = np.clip(u / 51, 0, 1.1) ** np.interp(y, [-30, 10, 34, 60], [.80, 1.0, 1.42, 1.5]); x = x0 + (s.sale - x0) * f + np.where(u < 0, u * .75, 0); z = s.nace - s.fondo * u / 51
        n = np.array([s.fondo, s.sale - 112.0]); n /= np.linalg.norm(n); return np.stack([s.lado * (x + n[0] * h), Y, z + n[1] * h], -1)
    def relieve(s, r): return 2.4 * np.sqrt(np.clip(1 - r ** 8, 0, 1)) - 2.2 * (1 - paso(r, .62, .90))
    def linea(s, u, y, sal=1.0): return s(u, y, s.relieve(np.array(s.radio(u, y))) + sal)
    def radio(s, u, y):
        d = np.array([u, y]) - CENTRO; a = np.arctan2(d[1], d[0]); return min(np.hypot(*d) / np.interp(a, s.an, s.ra, period=2 * np.pi), 1)
    def malla(s):
        B = np.array(BORDE); C = catmull(np.r_[B[-2:], B, B[:3]], t=(2 + np.linspace(0, len(B), 400, endpoint=False)) / (len(B) + 4)); d = C - CENTRO; a = np.arctan2(d[:, 1], d[:, 0]); i = np.argsort(a); s.an, s.ra = a[i], np.hypot(*d.T)[i]
        w = np.linspace(-np.pi, np.pi, NU, endpoint=False); R = np.interp(w, s.an, s.ra, period=2 * np.pi); r = np.r_[np.linspace(.12, .86, NR), .93, .975, 1.0]; D = np.stack([np.cos(w), np.sin(w)], -1); P = [CENTRO + D * (R * k)[:, None] for k in r]; de = [s(p[:, 0], p[:, 1], s.relieve(k)) for p, k in zip(P, r)]
        tr = [s(p[:, 0], p[:, 1], -2.4 * np.sqrt(max(1 - k ** 8, 0)) - 5 * (1 - paso(k, .45, .95))) for p, k in zip(P, r)][-2::-1]; V = np.concatenate([*de, *tr, s(CENTRO[0], CENTRO[1], .2)[None], s(CENTRO[0], CENTRO[1], -7.4)[None]]); m = len(de) + len(tr); q = np.arange(m * NU).reshape(m, NU); F = []
        for j in range(m - 1): F += [(q[j, k], q[j + 1, k], q[j + 1, (k + 1) % NU], q[j, (k + 1) % NU]) for k in range(NU)]
        F += [(m * NU, q[0, k], q[0, (k + 1) % NU]) for k in range(NU)] + [(m * NU + 1, q[-1, (k + 1) % NU], q[-1, k]) for k in range(NU)]; UV = np.concatenate([*P, *P[-2::-1], CENTRO[None], CENTRO[None]]); de = np.r_[np.ones(len(r) * NU), np.zeros((len(r) - 1) * NU), 1, 0]
        F = [tuple(int(k) for k in f) for f in F]; return V, (F if s.lado < 0 else [f[::-1] for f in F]), UV, de


def pintar(UV, de):
    """Sombra y media sombra por vértice de la cara de delante; la de atrás queda a media sombra cerca de la cabeza."""
    f = lambda p: K.campo(np.c_[(q := catmull(np.array(p[-2:] + p + p[:3]), t=(2 + np.arange(len(p) * 6) / 6) / (len(p) + 4))), np.zeros(len(q))], UV[:, 0], UV[:, 1])[0]; n = np.full(len(UV), -30.0)
    return np.where(de > .5, f(CONCHA), np.where(de < .5, 26 - UV[:, 0], n)), np.where(de > .5, f(FOSA), n)
