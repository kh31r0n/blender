"""La melena peinada: una capa hasta el cuello, los mechones con sus puntas y el casquete oscuro de debajo.

Todo en los ejes del dibujo (cabeza.py). Cada pieza es (P, N, uv, tipo): una rejilla cerrada de secciones.
Las puntas están trianguladas entre dibujos: x e y mandan en el de frente o el de espaldas; z sale de los de tres cuartos.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [p for p in (AQUI, ANIME) if p not in sys.path]
import numpy as np
import cabeza as K, calva as CA, melena as ME

paso = CA.paso
# Mechones por lado: (nombre, camino en la capa, cola libre [(|x|, y, z)…], medio ancho [(y, px)…], altura sobre la capa, tono)
# camino: [(u, y)…] con u de 0 (borde delantero) a 1 (centro de la nuca), o [("x", x, y)…] detrás. y: altura en el dibujo (0 = iris).
DELANTE = [
    ("dentro", [(.02, 45), (.03, 80)], [(103, 118, -126), (96, 145, -112), (89, 165, -97)], [(50, 1), (75, 6), (105, 11), (145, 9), (165, .4)], -3, .28),
    ("corto", [(.04, 25), (.05, 65)], [(109, 125, -134), (99, 165, -115), (95, 190, -102), (98, 212, -86), (106, 231, -72)], [(45, 2), (75, 8), (110, 13), (150, 10), (190, 8.5), (212, 5), (231, .3)], 1, .56),
    ("largo", [(.10, -70), (.10, 0), (.11, 45)], [(124, 122, -145), (118, 165, -124), (116, 192, -109), (121, 222, -94), (130, 246, -84), (139, 268, -78)], [(-70, 3), (40, 14), (120, 14), (185, 12), (222, 10), (246, 6.5), (268, .3)], 4, .62),
    ("pincho", [(.16, 0), (.16, 45)], [(135, 135, -140), (137, 175, -124), (135, 203, -112), (139, 225, -103)], [(0, 4), (100, 12), (175, 7), (203, 4.5), (225, .3)], 1, .50),
    ("medio", [(.20, 8), (.21, 32)], [(136, 122, -152), (146, 162, -140), (152, 188, -126), (154, 208, -110), (150, 227, -98)], [(8, 3), (60, 11), (128, 13), (165, 10), (190, 8), (208, 5), (227, .3)], 3, .58)]
LADO = [
    ("hombro", [(.31, -20), (.32, 35)], [(136, 95, -168), (139, 135, -170), (147, 172, -162), (147, 207, -150)], [(-20, 5), (95, 22), (175, 16), (207, .4)], 0, .46),
    ("lado", [(.46, -60), (.47, 10)], [(134, 85, -214), (137, 118, -222), (149, 150, -230), (160, 173, -232), (167, 194, -231)], [(-60, 5), (60, 20), (130, 21), (160, 15), (178, 8), (194, .4)], 2, .55),
    ("costado", [(.39, -30), (.40, 30)], [(133, 88, -192), (137, 120, -196), (148, 153, -196), (155, 184, -188)], [(-30, 5), (60, 20), (125, 22), (158, 15), (184, .4)], 1, .52),
    ("caida", [(.52, -20), (.53, 45)], [(133, 108, -232), (131, 160, -236), (126, 190, -242), (120, 212, -259), (108, 228, -270)], [(-20, 5), (60, 18), (165, 19), (190, 15), (212, 8), (228, .3)], 0, .54),
    ("vuelo", [(.47, -90), (.48, -20), (.49, 40)], [(137, 92, -230), (144, 118, -230), (157, 139, -240), (172, 151, -251), (184, 153, -262)], [(-90, 3), (0, 9), (95, 10), (125, 9), (142, 7), (151, 4), (153, .3)], 4, .64),
    ("hebra", [(.35, -150), (.36, -95), (.37, -45), (.39, -5)], [(154, 32, -186), (150, 58, -192), (147, 82, -198)], [(-150, 2), (-90, 7), (0, 7), (40, 5.5), (82, .3)], 1, .66)]
# detrás van sueltos, tal como están en el dibujo de espaldas (R: x < 0)
DETRAS = {-1: [
    ("esquina", [("x", 104, -40), ("x", 111, 20), ("x", 108, 85)], [(113, 173, -264), (116, 206, -262), (115, 232, -279), (109, 252, -290), (94, 268, -297)], [(-40, 4), (60, 17), (173, 15), (206, 11), (232, 7.5), (252, 3.8), (268, .3)], 3, .56),
    ("espalda", [("x", 70, -60), ("x", 78, 20), ("x", 85, 90)], [(77, 180, -300), (76, 219, -293), (69, 246, -290), (63, 265, -290), (67, 285, -297), (78, 299, -304)], [(-60, 4), (60, 24), (180, 24), (219, 19), (246, 12.5), (265, 6.5), (285, 3.4), (299, .3)], 4, .60),
    ("nuca", [("x", 44, -50), ("x", 46, 20), ("x", 34, 95)], [(36, 186, -310), (36, 225, -302), (32, 258, -298), (24, 284, -298), (20, 302, -299), (28, 320, -302)], [(-50, 4), (60, 22), (186, 24), (225, 21), (258, 16), (284, 7.5), (302, 3.4), (320, .3)], 2, .56)],
    1: [("esquina", [("x", 112, -40), ("x", 120, 20), ("x", 111, 85)], [(114, 180, -264), (118, 206, -262), (119, 225, -275), (115, 246, -287), (102, 267, -297)], [(-40, 4), (60, 17), (180, 15), (206, 11), (225, 7.5), (246, 3.8), (267, .3)], 3, .60),
        ("espalda", [("x", 74, -60), ("x", 82, 20), ("x", 74, 95)], [(81, 180, -300), (81, 212, -293), (74, 238, -290), (67, 262, -290), (71, 281, -297), (85, 295, -304)], [(-60, 4), (60, 24), (180, 26), (212, 22), (238, 15.5), (262, 8.5), (281, 4.5), (295, .3)], 4, .62),
        ("nuca corta", [("x", 52, -20), ("x", 56, 20), ("x", 53, 95)], [(56, 199, -303), (51, 232, -296), (46, 252, -293), (38, 271, -291), (24, 287, -290)], [(-20, 4), (60, 17), (199, 17), (232, 12), (252, 7.5), (271, 4), (287, .3)], 1, .50),
        ("nuca", [("x", 30, -70), ("x", 37, 20), ("x", 24, 95)], [(18, 186, -314), (14, 225, -306), (7, 258, -302), (1, 284, -301), (3, 303, -302), (12, 317, -304), (26, 326, -306)], [(-70, 4), (60, 26), (186, 32), (225, 29), (258, 23), (284, 14), (303, 8), (317, 4), (326, .3)], 5, .62)]}
# por dentro y a los lados del cuello: pelo en sombra que tapa el hueco entre la capa y la nuca
SALE = {"hebra": (-110, -45), "vuelo": (20, 90)}   # a qué altura asoma cada mechón de la capa: por encima, el peinado lo pone la pintura
CORTE = [(0, 62), (.05, 95), (.12, 118), (.28, 124), (.45, 112), (.60, 124), (.8, 178), (1, 204)]


class Capa:
    """La superficie ajustada, para tomar puntos y normales por (lado, u, y)."""
    def __init__(s, ruta):
        d = np.load(ruta); s.X = d["x"].astype(float); e = ME.tras_oreja(s.X.reshape(-1, 3))[0].reshape(s.X.shape[:2]) / .918   # el tramo de la oreja se retira solo en profundidad: de frente no cambia
        for _ in range(20): e[1:-1, 1:-1] = np.maximum(e[1:-1, 1:-1], 0) * .5 + (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) * .125
        s.X[..., 2] -= e; a, b = np.gradient(s.X, axis=0), np.gradient(s.X, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); s.N = n * np.sign(np.median(((s.X - [0, 0, -130]) * n).sum(2))); s.nu, s.nv = s.X.shape[:2]
        for _ in range(6): m = s.N.copy(); m[1:-1, 1:-1] = (s.N[1:-1, 1:-1] * 2 + s.N[:-2, 1:-1] + s.N[2:, 1:-1] + s.N[1:-1, :-2] + s.N[1:-1, 2:]) / 6; s.N = m / np.linalg.norm(m, axis=2, keepdims=True)
    def col(s, lado, u): m = (s.nu - 1) / 2; i = np.clip(u * m if lado < 0 else 2 * m - u * m, 0, s.nu - 1.001); k = int(i); f = i - k; return s.X[k] * (1 - f) + s.X[k + 1] * f, s.N[k] * (1 - f) + s.N[k + 1] * f
    def u_de_x(s, lado, x, y): u = np.linspace(.5, 1, 26); return float(u[np.argmin([abs(abs(s(lado, a, y)[0][0]) - x) for a in u])])
    def __call__(s, lado, u, y):
        c, n = s.col(lado, u); t = c[:, 1]; j = int(np.argmax(t > y)) if (t > y).any() else s.nv - 1; j = max(j, 1); f = np.clip((y - t[j - 1]) / max(t[j] - t[j - 1], 1e-6), 0, 1); return c[j - 1] * (1 - f) + c[j] * f, n[j - 1] * (1 - f) + n[j] * f


def curva(P, n):
    """Curva suave por los puntos, muestreada por longitud."""
    q = K.catmull(np.asarray(P, float), n * 6); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, q[:, k]) for k in range(q.shape[1])], 1)


def transporta(P, N):
    """Lleva la normal a lo largo de la curva sin torcer la cinta y la acerca poco a poco a la que se pide."""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); M = N.copy(); q = N[0]
    for i in range(len(P)): q = q * .85 + N[i] * .15; q = q - d[i] * (q @ d[i]); q /= max(np.linalg.norm(q), 1e-9); M[i] = q
    return d, M


def mechon(capa, lado, camino, cola, ancho, alto, sale=(60, 125), n=60, sec=20, cuerpo=None):
    """Mechón de sección de lente. Nace dentro de la capa, sale poco a poco y termina en punta."""
    P, N = [], []
    for k, c in enumerate(camino):
        u, y = c if c[0] != "x" else (capa.u_de_x(lado, c[1], c[2]), c[2]); p, m = capa(lado, u, y); P.append(p + m * (-9 + (alto + 9) * float(paso(y, *sale)))); N.append(m)
    for x, y, z in cola:
        p = np.array([x * lado, y, z], float); r = np.array([p[0], 0, (z + 120) * 1.0]); r = r / max(np.linalg.norm(r), 1e-6); m = N[len(camino) - 1] * .35 + r * .65; P.append(p); N.append(m / np.linalg.norm(m))
    P, N = curva(P, n), curva(N, n); P[:, 2] -= ME.tras_oreja(P)[0] / .918
    if cuerpo is not None:   # apoyado en la piel, nunca dentro
        for _ in range(3): e = cuerpo(P, 6.5); P = P + np.stack([np.convolve(np.pad(e[:, k], 3, mode="edge"), np.ones(7) / 7, "valid") for k in range(3)], 1) * .5 + e * .5
    t = np.linspace(0, 1, n); a, b = np.array(ancho, float).T; w = np.interp(P[:, 1], a, b); i = int(P[:, 1].argmax()); w[i:] = np.minimum(w[i:], np.linspace(w[i], .3, n - i)); w = w * (.12 + .88 * paso(P[:, 1], sale[0] - 5, sale[1] + 5)); w = np.convolve(np.pad(w, 3, mode="edge"), np.ones(7) / 7, "valid"); w[-1] = .3; w = np.minimum(w, .3 + 60 * (1 - t) ** .8); d, N = transporta(P, N); la = np.cross(d, N); an = 2 * np.pi * np.arange(sec) / sec; c, e = np.cos(an), np.sin(an); g = np.minimum(w * .30, 5.5)
    Q = P[:, None] + la[:, None] * (w[:, None] * c)[..., None] + N[:, None] * (g[:, None] * np.where(e > 0, e * (1 - .18 * c ** 2), .55 * e) - (w[:, None] * .22 * c ** 2))[..., None]
    if cuerpo is not None: q = Q.reshape(-1, 3); e = cuerpo(q, 2.5 + 2.5 * (np.tile(e, n) > 0)) * paso(q[:, 1], 90, 130)[:, None]; Q = (q + e).reshape(Q.shape)   # tampoco los bordes se hunden en la piel
    q = Q.reshape(-1, 3).copy(); q[:, 2] -= ME.tras_oreja(q)[0] / .918; Q = q.reshape(Q.shape)
    return Q, np.stack(np.broadcast_arrays((.5 + .5 * c)[None], t[:, None]), -1), w, paso(P[:, 1], sale[0] + 25, sale[1] + 15)


def capa_cerrada(capa, pasos=3):
    """La capa como sólido: cara de fuera, cara de dentro y cantos. Se corta a la altura del cuello en picos."""
    nu, nv = capa.nu, 74; m = (nu - 1) / 2; u = 1 - np.abs(np.arange(nu) - m) / m; yc = np.interp(u, *np.array(CORTE, float).T) + 4 * np.sin(u * 61); O = np.empty((nu, nv, 3)); No = np.empty((nu, nv, 3))
    for i in range(nu):
        c, n = capa.X[i], capa.N[i]; j = int(np.argmax(c[:, 1] > yc[i])) if (c[:, 1] > yc[i]).any() else len(c) - 1; t = np.linspace(0, j, nv); k = np.clip(t.astype(int), 0, len(c) - 2); f = (t - k)[:, None]; O[i] = c[k] * (1 - f) + c[k + 1] * f; No[i] = n[k] * (1 - f) + n[k + 1] * f
    v = np.linspace(0, 1, nv); g = 7 * paso(1 - np.abs(np.linspace(-1, 1, nu)), 0, .08)[:, None] * paso(1 - v, 0, .2)[None] + 1.2; O = O - No * (8 * paso(v, .68, .95))[None, :, None]; I = O - No * g[..., None]   # el bajo se mete debajo de los mechones
    return O, I, np.stack(np.broadcast_arrays(u[:, None], v[None]), -1)


def piel(ruta):
    """Función que dice cuánto hay que mover cada punto para dejarlo a cierta distancia de la piel."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree
    z = np.load(ruta); q = CA.a_q(z["v"].astype(float)); b = BVHTree.FromPolygons([Vector(p) for p in q], [tuple(int(i) for i in f if i >= 0) for f in z["f"]])
    def f(P, m):
        e = np.zeros_like(P)
        for i, (p, k) in enumerate(zip(P, np.broadcast_to(m, len(P)))):
            c, n, _, d = b.find_nearest(Vector(p)); n = -n; s = (Vector(p) - c).dot(n)   # normales al revés: los ejes del dibujo son un reflejo
            if s < k and (s < 0 or d < k): e[i] = np.array(n) * (k - s)
        return e
    return f


def piezas(capa, cuerpo=None):
    sal = []
    for lado in (-1, 1):
        for grupo, l in (("delante", DELANTE), ("lado", LADO), ("detras", DETRAS[lado])):
            for nom, cam, cola, an, alto, tono in l:
                if lado > 0 and grupo != "detras": k = len(sal) * 1.7; cola = [(x + 2.5 * np.sin(k + j), y + 5 * np.sin(k * 2 + j) * (j == len(cola) - 1), z) for j, (x, y, z) in enumerate(cola)]
                Q, uv, w, li = mechon(capa, lado, cam, cola, an, alto, SALE.get(nom, (60, 125)), cuerpo=cuerpo); sal.append((f"{nom}.{'R' if lado < 0 else 'L'}", Q, uv, w, tono, li))
    return sal
