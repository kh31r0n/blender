"""Cabeza sin pelo de los personajes: la malla anatómica del busto de Jesús (construido/calva.npz), simétrica y llevada a los contornos de otra cara, y un cuello propio.

Trabaja en píxeles de la cara, como anime/cabeza.py: x hacia la derecha del dibujo, y hacia abajo desde el iris, z hacia quien mira; 1 px = 0,6 mm. El iris está en
(0, CARA_Y, CARA_Z) del mundo. Los contornos de cada cara van en un diccionario (ver ANTAGONISTA en rostro.py).
"""
import os
import numpy as np
import base   # rutas
import cabeza as K
from cabeza import curva, paso, campana, U
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

CARA_Y, CARA_Z = -.121, 1.5746
K.OJO_Y, K.OJO_Z = CARA_Y, CARA_Z   # K.mundo, K.Cara, K.tira y K.material_ojo pasan a trabajar aquí
a_q = lambda P: np.stack([P[:, 0] / U, (CARA_Z - P[:, 2]) / U, (CARA_Y - P[:, 1]) / U], 1)
mundo = K.mundo
t_ = lambda *p: (np.array([a for a, _ in p], float), np.array([b for _, b in p], float))
CALVA = os.path.join(base.ANIME, "construido", "calva.npz")


NUCA = t_((12, -276), (30, -270), (48, -259), (64, -247), (80, -237), (95, -231), (112, -219))   # contorno de atrás, donde la cabeza baja al cuello: (y, z)
CRANEO = np.array([(-18, -172), (-45, -192), (-84, -206), (-132, -211.5), (-180, -205), (-222, -184), (-254, -148), (-272, -104), (-280, -58), (-280, -20), (-275, 16), (-267, 38)], float)   # contorno de perfil, de la frente a la nuca: (z, y)


def partida():
    """Malla calva en píxeles, simétrica y sin cuello."""
    d = np.load(CALVA); v, v0 = d["v"], d["v0"]; F = [tuple(int(i) for i in f if i >= 0) for f in d["f"]]; t = KDTree(len(v0))
    for i, p in enumerate(v0): t.insert(p, i)
    t.balance(); m = np.array([t.find(Vector((-p[0], p[1], p[2])))[1] for p in v0]); e = v[m] * [-1, 1, 1]; v = (v + e) / 2; Q = np.stack([v[:, 0] / U, (1.5546 - v[:, 2]) / U, (-.094 - v[:, 1]) / U], 1)
    s = Q[:, 1] - (205 + (Q[:, 2] + 60) * .43); fuera = (s > -2) | (np.abs(Q[:, 0]) > 150); F = [f for f in F if not any(fuera[i] for i in f)]; us = np.unique(np.concatenate([np.array(f) for f in F])); ix = np.full(len(Q), -1); ix[us] = np.arange(len(us)); return Q[us], [tuple(int(ix[i]) for i in f) for f in F]


def arbol(Q, F): return BVHTree.FromPolygons([Vector(q) for q in Q], F)


def ancho(b, y, x0=20, z0=-150):
    """Medio ancho de la cara a la altura y: hasta dónde llega la superficie vista de frente, sin contar las orejas."""
    x = np.arange(x0, 150, .5); z = [(b.ray_cast(Vector((k, y, 400)), Vector((0, 0, -1)))[0] or Vector((0, 0, -999))).z for k in x]
    for k, a, c in zip(x, z, z[1:]):
        if c < z0 or a - c > 25: return k
    return x[-1]


def perfil(b, y): p = b.ray_cast(Vector((0, y, 400)), Vector((0, 0, -1)))[0]; return p.z if p else np.nan


def sin_orejas(Q, F):
    """Alisa el lado de la cabeza donde la malla de partida trae la oreja: cada punto queda en la media de sus vecinos, con el borde de la zona fijo. Las orejas son piezas aparte (orejas.py)."""
    s = (np.abs(Q[:, 0]) > 80) & (Q[:, 1] > -46) & (Q[:, 1] < 68) & (Q[:, 2] > -158) & (Q[:, 2] < -82); i = np.nonzero(s)[0]; ix = np.full(len(Q), -1); ix[i] = np.arange(len(i)); ve = {int(k): set() for k in i}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            if s[a]: ve[a].add(b)
            if s[b]: ve[b].add(a)
    M, B = np.eye(len(i)), np.zeros((len(i), 3))
    for k, v in ve.items():
        for w in v:
            if s[w]: M[ix[k], ix[w]] -= 1 / len(v)
            else: B[ix[k]] += Q[w] / len(v)
    Q = Q.copy(); Q[i] = np.linalg.solve(M, B); return Q


def cabeza(c):
    """Lleva la malla de partida a los contornos de la cara c. Devuelve los puntos en píxeles y las caras."""
    Q, F = partida(); Q = sin_orejas(Q, F); Q[:, 1] = curva(c["alto"], Q[:, 1]); Q[:, 2] = curva(c["fondo"], Q[:, 2])
    # cráneo redondo de perfil: cada punto se aleja o se acerca al centro lo que pide el contorno en su ángulo
    cz, cy = -128.0, -62.0; b = arbol(Q, F); an = lambda z, y: np.degrees(np.arctan2(-(z - cz), -(y - cy))); t = an(CRANEO[:, 0], CRANEO[:, 1]); R = np.hypot(CRANEO[:, 0] - cz, CRANEO[:, 1] - cy)
    def llega(g): d = Vector((0, -np.cos(np.radians(g)), -np.sin(np.radians(g)))); h = b.ray_cast(Vector((0, cy, cz)) + d * 400, -d)[0]; return (h - Vector((0, cy, cz))).length
    te = np.arange(t[0], t[-1] + .1, 3.0); k = curva((t, R), te) / np.array([llega(g) for g in te]); a = an(Q[:, 2], Q[:, 1]); k = 1 + (np.interp(a, te, k) - 1) * paso(a, t[0], t[0] + 25) * paso(-a, -t[-1] - 12, -t[-1] + 8); Q[:, 1:] = [cy, cz] + (Q[:, 1:] - [cy, cz]) * k[:, None]
    # ancho visto de frente
    for _ in range(3):
        b = arbol(Q, F); y = c["ancho"][0]; r = np.array([w / ancho(b, k, z0=-230 if k < -40 else -150) for k, w in zip(*c["ancho"])]); k = curva((np.r_[y[0] - 45, y, y[-1] + 40], np.r_[1, r, r[-1]]), Q[:, 1]); Q[:, 0] *= k
    # perfil: el eje de la cara a su sitio, y a los lados cada vez menos
    for _ in range(3):
        b = arbol(Q, F); y, z = c["perfil"]; d = np.array([v - perfil(b, k) for k, v in zip(y, z)]); d = np.where(np.isfinite(d), d, 0); D = curva((np.r_[y[0] - 90, y, y[-1] + 25], np.r_[0, d, 0]), Q[:, 1]); an = curva(c["alcance"], Q[:, 1]); Q[:, 2] += D * np.exp(-(np.abs(Q[:, 0]) / an) ** 2.4) * paso(Q[:, 2], -130, -40)
    # quijada: el borde a la profundidad del perfil
    y, z = c["quijada"]
    for _ in range(2):
        b = arbol(Q, F); d = []
        for k, v in zip(y, z): w = ancho(b, k); p = b.ray_cast(Vector((w - 1.5, k, 400)), Vector((0, 0, -1)))[0]; d.append(v - p.z if p else 0)
        w = np.interp(Q[:, 1], y, [ancho(b, k) for k in y]); Q[:, 2] += np.interp(Q[:, 1], y, d) * paso(np.abs(Q[:, 0]) / w, .45, 1.0) * paso(Q[:, 1], y[0] - 40, y[0]) * .8
    # la nuca entra en la columna del cuello sin escalón
    b = arbol(Q, F); y, z = NUCA; d = np.minimum([(lambda h: h.z if h else -200.0)(b.ray_cast(Vector((0, k, -600)), Vector((0, 0, 1)))[0]) for k in y], -200); k = (np.interp(Q[:, 1], y, z) + 150) / (np.interp(Q[:, 1], y, d) + 150); Q[:, 2] = np.where((Q[:, 2] < -150) & (Q[:, 1] > y[0]), -150 + (Q[:, 2] + 150) * k, Q[:, 2]); de, at, w, n = columna(Q[:, 1]); m, r = (de + at) / 2, (de - at) / 2; ro = (np.abs(Q[:, 0] / w) ** n + np.abs((Q[:, 2] - m) / r) ** n) ** (1 / n); k = 1 + (np.minimum(1, np.interp(Q[:, 1], [56, 74, 92, 112], [1.6, 1.15, 1.005, .92]) / np.maximum(ro, .1)) - 1) * paso(Q[:, 2], -132, -150) * paso(Q[:, 1], 56, 66); Q[:, 0] *= k; Q[:, 2] = m + (Q[:, 2] - m) * k
    fuera = (Q[:, 1] > 104 + 34 * paso(Q[:, 2], -170, -130)) & (Q[:, 2] < -128); F = [f for f in F if not any(fuera[i] for i in f)]; us = np.unique(np.concatenate([np.array(f) for f in F])); ix = np.full(len(Q), -1); ix[us] = np.arange(len(us))   # la nuca, de ahí para abajo, es del cuello
    return Q[us], [tuple(int(ix[i]) for i in f) for f in F]


def afinar(Q, F, c):
    """Mandíbula exacta, ya sobre la malla fina: el ancho pedido a cada altura y, por detrás del punto más ancho, el mismo ancho hasta la profundidad de la quijada. Así queda un canto."""
    y = np.arange(48, c["quijada"][0][-1], 3.0); Q = Q.copy()
    for _ in range(3): b = arbol(Q, F); r = curva(c["ancho"], y) / np.array([ancho(b, k, z0=-150) for k in y]); r = np.convolve(np.r_[[r[0]] * 1, r, [r[-1]] * 1], [.25, .5, .25], "valid"); Q[:, 0] *= 1 + (np.interp(Q[:, 1], y, r) - 1) * paso(Q[:, 1], 36, 52) * paso(Q[:, 2], -150, -132)
    b = arbol(Q, F); w = np.array([ancho(b, k) for k in y]); zw = np.array([(lambda h: h.z if h else -100.0)(b.ray_cast(Vector((v - 1.2, k, 400)), Vector((0, 0, -1)))[0]) for k, v in zip(y, w)]); W, zw, zq = np.interp(Q[:, 1], y, w) * .985, np.interp(Q[:, 1], y, zw), curva(c["quijada"], Q[:, 1])
    k = paso(Q[:, 1], 84, 100) * paso(-Q[:, 1], -y[-1] - 4, -y[-1] + 6) * paso(Q[:, 2], zq - 6, zq - 1) * paso(-Q[:, 2], -zw - 3, -zw + 5); Q[:, 0] += np.sign(Q[:, 0]) * np.maximum(W - np.abs(Q[:, 0]), 0) * k * (np.abs(Q[:, 0]) > 8); return Q


def columna(y):
    """Cuello a cada altura: fondo de delante y de atrás, medio ancho y forma. Dentro del cuello de la camisa se estrecha: si no, la piel lo atraviesa."""
    return curva(t_((84, -76), (130, -79), (160, -76), (185, -71), (205, -76), (226, -85), (250, -95), (282, -104)), y), curva(t_((62, -214), (84, -227), (105, -234), (130, -239), (160, -242), (200, -248), (282, -262)), y), curva(t_((62, 80), (84, 85), (130, 89), (158, 88.5), (172, 85), (182, 81), (193, 76), (208, 69), (224, 62), (240, 58), (282, 58)), y), 0 * y + 2.0


def cuello(nu=44, nv=56):
    """Columna del cuello, de dentro de la cabeza a dentro del cuello de la camisa. Devuelve puntos en píxeles, caras y pesos por hueso."""
    y = np.linspace(62, 282, nu); de, at, w, n = columna(y); n = n[:, None]; a = 2 * np.pi * np.arange(nv) / nv
    c, s = np.cos(a), np.sin(a); X = np.sign(s) * np.abs(s) ** (2 / n); Z = np.sign(c) * np.abs(c) ** (2 / n); m, r = (de + at) / 2, (de - at) / 2; tuerce = 12 * campana(np.abs(X), .62, .2) * np.clip(Z, 0, 1)   # el músculo del cuello, algo marcado
    Q = np.stack([w[:, None] * X, np.repeat(y[:, None], nv, 1) - (Z * 0), m[:, None] + r[:, None] * Z + tuerce * .35], -1).reshape(-1, 3); i = np.arange(nu * nv).reshape(nu, nv); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4).tolist(); ca = 1 - paso(Q[:, 1], 130, 205); pe = paso(Q[:, 1], 205, 275)
    return Q, [tuple(f) for f in F], {"cabeza": ca, "cuello": np.clip(1 - ca - pe, 0, 1), "pecho": pe}
