"""Cabeza de Jesús en el tema anime a tinta: proporciones medidas en la hoja de tres vistas (medidas/cara.json).

Todo se diseña en los píxeles del dibujo de frente: x desde el eje de la cara (+ hacia la derecha del dibujo, que es la izquierda del personaje),
y hacia abajo desde el iris y z hacia quien mira. «mundo» lo pasa a metros en la posición de reposo del esqueleto; la cara mira a -Y.
Los rasgos son tiras finas pegadas a la cara, con claves de forma que mandan las propiedades del hueso «cabeza» (ver EXPRESIONES).
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import tema_anime as T
from tema_anime import G, R

U, OJO_Y, OJO_Z = .0006, -.094, 1.5546   # metros por píxel del dibujo, y posición del iris en el mundo
PIEL, PELO, BARBA, TINTA, IRIS = "Piel trigueña", "Castaño", "Castaño barba", "Tinta sepia", "Miel de iris"
_t = lambda *p: (np.array([a for a, _ in p], float), np.array([b for _, b in p], float))
# perfiles por altura y (de la coronilla, -218, a la punta de la barba, 220; de la boca para abajo es ya el volumen de la barba): medio ancho, fondo por delante y por detrás
ANCHO = _t((-218, 0), (-214, 30), (-205, 55), (-190, 75), (-165, 95), (-130, 108), (-90, 114), (-40, 115), (0, 113), (34, 111), (64, 108), (96, 104), (113, 98), (136, 87), (153, 74), (178, 55), (199, 37), (209, 23), (215, 11), (219, 0))
FRENTE = _t((-218, -95), (-214, -55), (-205, -28), (-190, -3), (-165, 17), (-130, 28), (-90, 33), (-45, 33), (-20, 27), (0, 20), (34, 14), (64, 11), (96, 8), (113, 6), (136, 1), (153, 3), (178, 7), (199, 8), (209, 5), (215, 1), (219, -6))
ATRAS = _t((-218, -95), (-214, -122), (-205, -152), (-190, -182), (-165, -215), (-130, -240), (-90, -253), (-40, -257), (0, -250), (34, -236), (64, -212), (96, -185), (113, -168), (136, -142), (153, -120), (178, -86), (199, -52), (209, -32), (215, -18), (219, -6))
CURVA = _t((-218, 2.0), (-150, 2.4), (-60, 2.7), (0, 2.6), (34, 2.3), (64, 2.05), (110, 2.0), (220, 2.0))   # exponente de la sección: más alto, cara más plana
NARIZ = _t((-26, 0), (-10, 2), (0, 6), (15, 17), (30, 30), (50, 48), (62, 54), (69, 53), (76, 40), (82, 21), (89, 8), (98, 0))   # lo que sobresale el caballete
NARIZ_A = _t((-26, 12), (0, 12.5), (30, 15), (50, 17.6), (62, 18.3), (76, 20), (98, 18))


def mundo(q): q = np.asarray(q, float); return np.stack([q[..., 0] * U, OJO_Y - q[..., 2] * U, OJO_Z - q[..., 1] * U], -1)


def curva(t, x):
    """Interpolación suave y monótona (PCHIP)."""
    X, Y = t; x = np.clip(np.asarray(x, float), X[0], X[-1]); h = np.diff(X); d = np.diff(Y) / h; m = np.zeros_like(Y); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    i = np.clip(np.searchsorted(X, x) - 1, 0, len(h) - 1); s = (x - X[i]) / h[i]
    return (2 * s ** 3 - 3 * s ** 2 + 1) * Y[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i] + (-2 * s ** 3 + 3 * s ** 2) * Y[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1]


def paso(x, a, b): s = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return s * s * (3 - 2 * s)
def campana(x, c, s): return np.exp(-((x - c) / s) ** 2)


def catmull(P, n=None, t=None):
    """Curva suave por los puntos P (k, dim): n + 1 muestras, o en los parámetros t (0 a 1)."""
    P = np.asarray(P, float); P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); m = len(P) - 3; t = np.linspace(0, 1, n + 1) if t is None else np.asarray(t, float)
    x = np.clip(t, 0, 1) * m; k = np.minimum(x.astype(int), m - 1); f = (x - k).reshape(-1, *[1] * (P.ndim - 1)); a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


# ---- superficie de la cabeza ------------------------------------------------------------------------------------
def seccion(y, t):
    """Punto (x, z) del contorno a la altura y; t de 0 (frente) a 1 (oreja) y 2 (nuca)."""
    w, f, a, n = curva(ANCHO, y), curva(FRENTE, y), curva(ATRAS, y), curva(CURVA, y); q = np.where(t <= 1, t, 2 - t); s = np.sin(q * math.pi / 2); c = (1 - s ** n + 1e-12) ** (1 / n); ce, r = (f + a) / 2, (f - a) / 2; return w * s, ce + np.where(t <= 1, 1, -1) * r * c


def arco(y, x=None, z=None):
    """Longitud del contorno desde el frente hasta el punto de esa x (parte delantera) o de esa z (lateral y detrás)."""
    t = np.linspace(0, 2, 1200); X, Z = seccion(np.full_like(t, y), t); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Z)))])
    return float(np.interp(x, X[:600], L[:600]) if z is None else np.interp(-z, -Z, L))


def campo(poli, S, Y):
    """Distancia con signo (+ dentro) a un polígono de puntos (s, y, pelusa). Devuelve también la posición a lo largo del borde y la pelusa en él."""
    A = np.asarray(poli, float); B = np.roll(A, -1, 0); P = np.stack([S.ravel(), Y.ravel()], 1); me = np.full(len(P), 1e9); bo, pe = np.zeros(len(P)), np.zeros(len(P)); den = np.zeros(len(P), bool); l0 = 0.0
    for a, b in zip(A, B):
        d = b[:2] - a[:2]; L = math.hypot(*d)
        if L < 1e-6: continue
        t = np.clip(((P - a[:2]) @ d) / L ** 2, 0, 1); q = np.hypot(*(P - a[:2] - t[:, None] * d).T); g = q < me; me[g] = q[g]; bo[g] = l0 + t[g] * L; pe[g] = a[2] + (b[2] - a[2]) * t[g]; l0 += L
        c = (a[1] > P[:, 1]) != (b[1] > P[:, 1]); den ^= c & (P[:, 0] < (b[0] - a[0]) * (P[:, 1] - a[1]) / (b[1] - a[1] if b[1] != a[1] else 1) + a[0])
    return np.where(den, me, -me).reshape(S.shape), bo.reshape(S.shape), pe.reshape(S.shape)


def _p(x, y, pelusa=0.0): return (arco(y, x=x), y, pelusa)
def _l(z, y, pelusa=0.0): return (arco(y, z=z), y, pelusa)
def espejo(p): return p + [(-s, y, f) for s, y, f in reversed(p)] if abs(p[0][0]) < .01 else p   # solo si toca el eje; el campo ya usa |s|


def zonas():
    """Polígonos del lado positivo (el campo usa |s|). La pelusa es la altura en píxeles de los picos del borde."""
    B = espejo([_p(0, 85, 1), _p(9, 83, 1), _p(17, 80, 1.5), _p(28, 80.5, 2), _p(39, 84, 3), _p(47, 87, 3), _p(54, 91, 2), _p(60, 98, 1.5), _p(64, 108, 1.5), _p(67, 118, 1), _p(71, 108, 6), _p(77, 96, 7), _p(83, 83, 7), _p(93, 71, 6), _l(-66, 52, 5), _l(-73, 30, 3), _l(-76, 8, 1.5), _l(-76, -16, 1), _l(-74, -34, 0),
                _l(-112, -34, 0), _l(-105, 0, 1), _l(-104, 40, 2), _l(-104, 80, 3), _l(-105, 100, 3), _l(-116, 118, 2), _l(-120, 136, 0), _l(-112, 153, 0), _l(-83, 177, 0), _l(-51, 198, 0), (0, 226, 0)])   # barba, bigote y patilla
    V = espejo([_p(0, 100, 1.5), _p(6, 103, 2.5), _p(14, 105.5, 2.5), _p(30, 107, 1.5), _p(43, 109, .5), _p(48.5, 114, 0), _p(51, 122, .5), _p(51, 129, 2), _p(46, 139, 5), _p(39, 142, 5), _p(34, 151, 5), _p(27, 155, 4), _p(22, 152, 3), _p(17, 143, 1), _p(14.8, 138, 0), _p(14.8, 129, 0)])   # piel alrededor de la boca
    C = espejo([_p(0, -130, 0), _p(12, -134, 1), _p(30, -137, 1.5), _p(50, -137, 1.6), _p(66, -131, 1), _p(78, -114, 1), _p(88, -90, 0), _p(97, -62, 0), _p(104, -42, 0), _p(108, -30, 0), _p(109, -10, 0), _l(-104, -4, 0), _l(-118, 10, 0), _l(-135, 50, 0), _l(-140, 90, 0), _l(-150, 112, 0), _l(-236, 34, 0), _l(-256, -40, 0), _l(-239, -130, 0), _l(-150, -204, 0), (0, -216, 0)])
    # manchas de sombra pintadas (borde limpio): cuenca, entrecejo, bajo la nariz, bajo el labio, hueco de la mejilla y sombra del bigote
    M = [(1.0, [(64, -27), (45, -23), (21, -19), (14, -10), (11, -3), (13, 5), (19, 7), (28, 0), (33, -7), (45, -14), (57, -19)]), (.45, [(0, -21), (20, -20), (14, -9), (11, -5), (0, -5)]), (.9, [(0, 76), (10, 74), (18, 70.5), (26, 70), (22, 76), (12, 79), (7, 84), (0, 85.5)]),
         (.7, [(0, 127), (26, 127), (15, 133), (0, 134)]), (.55, [(104, 32), (95, 43), (85, 52), (78, 64), (75, 84), (71, 106), (78, 98), (86, 84), (95, 72), (101, 56), (105, 38)]), (1.0, [(0, 84), (11, 82), (21, 80), (15, 88), (8, 92.5), (0, 94)]), (1.0, [(0, 128.5), (15.2, 128.5), (15, 138), (0, 138.5)]), (.4, [(27, 12), (31, 18), (38, 22), (48, 26), (44, 18), (36, 13)])]
    return B, V, C, [(k, espejo([_p(*q) for q in m])) for k, m in M]


def mandibula(Q, baja):
    """Baja la mandíbula: mueve lo que queda por debajo de la línea de la boca, menos cuanto más atrás."""
    Q = np.array(Q, float); w = paso(Q[..., 1], 114, 126) * paso(Q[..., 2], -120, -45); Q[..., 1] += baja * w; Q[..., 2] -= .30 * baja * w; return Q


JAW = {"boca_A": 9.0, "boca_E": 3.5, "boca_O": 7.0}


def craneo(cols=132, atras=44, filas=290):
    """Malla de la cabeza (en píxeles) con los campos de barba, pelo y sombra en atributos."""
    k = np.linspace(0, 1, 3000); den = 1 + 1.6 * paso(k, .30, .42) * paso(k, .99, .90); y = np.interp(np.linspace(0, 1, filas), np.cumsum(den) / den.sum(), k); y = -217.6 + 436.3 * y; y[0], y[-1] = -217.6, 218.7
    f = np.linspace(0, 1, cols + 1)[:-1]; f = .62 * f + .38 * f ** 2.2; t = np.concatenate([f, 1 + np.linspace(0, 1, atras + 1)]); m = len(t); Tt = np.concatenate([t, t[-2:0:-1]]); sg = np.concatenate([np.ones(m), -np.ones(m - 2)]); YY, TT = np.meshgrid(y, Tt, indexing="ij"); SG = np.broadcast_to(sg, YY.shape)
    X, Z = seccion(YY, TT); Sp = np.zeros_like(X); Sp[:, 1:m] = np.cumsum(np.hypot(np.diff(X[:, :m], axis=1), np.diff(Z[:, :m], axis=1)), 1); Sp[:, m:] = Sp[:, m - 2:0:-1]; ax = X.copy(); del_ = paso(Z, -95, -45)
    # rasgos en relieve
    Z += del_ * .84 * curva(NARIZ, YY) * np.exp(-np.abs(ax / curva(NARIZ_A, YY)) ** 3.0); Z += del_ * 12 * paso(ax, 10, 19) * np.clip(1 - ((ax - 20) / 12) ** 2 - ((YY - 65) / 13) ** 2, 0, 1) ** 1.25   # caballete y aletas
    Z -= del_ * 12 * campana(ax, 46, 25) * campana(YY, 2, 17); Z += del_ * 5 * campana(ax, 27, 20) * campana(YY, -32, 11); Z -= del_ * 9 * campana(ax, 82, 17) * campana(YY, 74, 24); Z += del_ * 4 * campana(ax, 76, 22) * campana(YY, 30, 16)   # cuencas, cejas, mejillas y pómulos
    # Volumen anterior del pómulo. Se desvanece hacia la sien para mantener la anchura de frente.
    Z += del_ * 15 * campana(ax, 69, 26) * campana(YY, 51, 34)
    Z += del_ * 9 * campana(ax, 0, 30) * campana(YY, 112, 13); Z -= del_ * 4 * campana(ax, 0, 24) * campana(YY, 131, 7)   # boca y surco del mentón
    B, V, C, M = zonas(); b, bb, bp = campo(B, Sp, YY); v, vb, vp = campo(V, Sp, YY); c, cb, cp = campo(C, Sp, YY); den_ = -v < b; barba = np.where(den_, -v, b); bo, pe = np.where(den_, -vb + 9000, bb), np.where(den_, vp, bp); so = np.zeros_like(X)
    for k_, p in M: d, _, _ = campo(p, Sp, YY); so = np.maximum(so, k_ * paso(d, -2.2, 2.2))
    cl = np.zeros_like(X)
    for k_, x_, y_, a_, b_ in ((.9, 80, 27, 15, 11), (.8, 17, 38, 9, 26), (.55, 62, -68, 26, 17), (.6, 58, 38, 13, 9), (.55, 14, 122, 12, 5)): cl = np.maximum(cl, k_ * paso(1.25 - np.sqrt(((ax - x_) / a_) ** 2 + ((YY - y_) / b_) ** 2), 0, .5) * del_)
    # Luz reflejada bajo el ojo. Se apaga en la sien, el surco de la nariz y el hueco de la mejilla.
    reflejo = paso(ax, 31, 52) * paso(YY, 5, 26) * paso(YY, 85, 53) * del_
    reflejo *= paso(ax + .42 * (YY - 36), 99, 76)
    cl = np.maximum(cl, .9 * campana(X * SG, -5, 2.7) * campana(YY, 63, 11) * del_)
    # la barba y el casco del pelo tienen grosor: se empujan por la normal
    P = np.stack([X * SG, YY, Z], -1); du = np.roll(P, -1, 1) - np.roll(P, 1, 1); dv = np.gradient(P, axis=0); N = np.cross(dv, du); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); N[0], N[-1] = (0, -1, 0), (0, 1, 0)
    gr = paso(barba, -.5, 7) * (3.2 + 1.5 * campana(ax, 28, 30) * campana(YY, 95, 10)); gr += paso(c, 0, 8) * 5; P = P + N * gr[..., None]
    nf, nc = X.shape; i = np.arange(nf * nc).reshape(nf, nc); q = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); W = mundo(P).reshape(-1, 3)
    me = bpy.data.meshes.new("Cabeza"); me.from_pydata(W.tolist(), [], q.tolist() + [i[0].tolist(), i[-1][::-1].tolist()]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); o = bpy.data.objects.new("Cabeza", me); bpy.context.scene.collection.objects.link(o)
    la_ = paso(Sp, 85, 125); fl_a = np.arctan2(X * SG, YY - 88) * 60 * (1 - la_) + (Sp + .45 * YY) * SG * la_; fl_r = np.hypot(X, YY - 88)   # flujo de la barba: radial desde el bigote
    for n_, a in (("barba", barba), ("borde", bo), ("pelusa", pe), ("pelo", c), ("borde_pelo", cb), ("pelusa_pelo", cp), ("sombra", so), ("claro", cl), ("reflejo", reflejo), ("flujo", fl_a), ("radio", fl_r), ("arco", Sp * SG), ("alto", YY)): me.attributes.new(n_, "FLOAT", "POINT").data.foreach_set("value", a.ravel().astype(np.float32))
    o.shape_key_add(name="Base")
    for n_, d in JAW.items(): s = o.shape_key_add(name=n_); s.value = 0; s.data.foreach_set("co", mundo(mandibula(P, d)).astype(np.float32).ravel())
    return o


AJ_PIEL = dict(Umbral=.12, Suavidad=.105, Pincel=.04, Mancha=.048, Contacto=.28, Radio=.018, Brillo_alto=1.12, Fuerza_del_brillo=.55, Rebote=.0, Escala=16.0)
AJ_BARBA = dict(Umbral=.20, Suavidad=.05, Pincel=.25, Mancha=.05, Contacto=.0, Radio=.02, Brillo_alto=1.6, Fuerza_del_brillo=.0, Rebote=.0, Escala=60.0)
AJ_PELO = dict(Umbral=.22, Suavidad=.058, Pincel=.04, Mancha=.085, Contacto=.0, Radio=.02, Brillo_alto=1.8, Fuerza_del_brillo=.0, Rebote=.0, Escala=22.0)


def picos(g, t, amplitud, paso_=9.0):
    """Borde en mechones: dientes afilados e irregulares a lo largo del borde t (píxeles). Devuelve lo que se suma al campo."""
    n = g.ruido(g.vec(g.por(t, .07), 0, 0), 1); x = g.suma(g.por(t, 1 / paso_), g.por(n, 2.5)); d = g.m("FRACT", x); d = g.m("MAXIMUM", g.resta(1, g.por(d, 1.25)), g.resta(g.por(d, 5), 4))   # diente de sierra: sube de golpe y cae despacio, como un mechón peinado
    al = g.ruido(g.vec(g.por(g.m("FLOOR", x), 7.3), 1, 0), 1); return g.por(amplitud, g.suma(g.resta(g.por(d, g.suma(.35, g.por(al, 1.5))), .42), g.por(g.resta(g.ruido(g.vec(g.por(t, .7), 3, 0), 1), .5), .45)))


def material_cara(piel=PIEL, pelo=PELO, barba=BARBA):
    """Piel, barba y casco de pelo en un material. Los bordes salen de los campos de la malla, rotos en mechones y con línea de tinta."""
    m = bpy.data.materials.new("Cara"); g = G(arbol=m.node_tree); at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]; tinta = T.tono(TINTA, "Sombra")
    so = g.rampa(at("sombra"), .02, 1.0); base = T.nodo_figura(g, piel, **AJ_PIEL)
    luz = base["Luz"]
    sombra = g.mezcla(g.por(.79, at("reflejo")), T.tono(piel, "Medio", 1.09), T.tono(piel))
    c = g.mezcla(luz, sombra, base["Color"])
    c = g.mezcla(g.por(g.por(at("claro"), luz), .87), c, T.tono(piel, "Claro", 1.06))
    c = g.mezcla(g.por(so, .77), c, g.mezcla(luz, T.tono(piel, "Sombra", 1.11), T.tono(piel, "Medio")))
    # pelo pegado al cráneo, que asoma oscuro bajo las cortinas
    he = g.ruido(g.vec(g.por(g.suma(at("alto"), g.por(g.m("ABSOLUTE", at("arco")), -.35)), .15), g.por(at("arco"), .02), 0), 1); cp = g.suma(at("pelo"), picos(g, at("borde_pelo"), at("pelusa_pelo"), 13)); cu = g.mezcla(g.rampa(g.m("ABSOLUTE", g.resta(he, .5)), .035, .012), T.tono(pelo, "Sombra"), tinta); c = g.mezcla(g.rampa(cp, -.4, .4), c, cu); c = g.mezcla(g.por(g.rampa(cp, -7, -.4), g.por(g.rampa(cp, .4, -.4), .55)), c, T.tono(piel, "Medio"))
    # barba: base, mechas claras y oscuras según el flujo, sombra bajo la nariz y línea en el borde
    fl, ra = at("flujo"), at("radio"); r1 = g.ruido(g.vec(g.por(fl, .20), g.por(ra, .032), 1), 1); r2 = g.ruido(g.vec(g.por(fl, .55), g.por(ra, .045), 7), 1); b = T.nodo_figura(g, barba, **AJ_BARBA); cb = g.mezcla(g.por(g.rampa(r2, .40, .30), .55), b["Color"], T.tono(barba, "Sombra")); zona = g.rampa(g.ruido(g.vec(g.por(fl, .035), g.por(ra, .028), 4), 1), .42, .54)
    cb = g.mezcla(g.por(g.por(g.rampa(r1, .57, .61), zona), g.por(b["Luz"], .75)), cb, T.tono(pelo, "Claro")); cb = g.mezcla(g.rampa(so, .60, .80), cb, T.tono(barba, "Sombra"))
    ba = g.suma(at("barba"), picos(g, at("borde"), at("pelusa"), 6.9))
    # Hebras cortas de color barba, con las puntas afinadas hacia la piel.
    ba = g.suma(ba, g.por(g.resta(r2, .5), 2.1))
    cb = g.mezcla(g.por(g.rampa(ba, 4, 0), .62), cb, T.tono(barba, "Sombra"))
    c = g.mezcla(g.rampa(ba, -.38, .42), c, cb); T._sale(g, c); m["gama"] = f"{piel}, {pelo}, {barba}, {TINTA}"; m.diffuse_color = T.lin_de(piel); return m


# ---- rasgos pegados a la cara -----------------------------------------------------------------------------------
class Cara:
    """Proyecta de frente puntos (x, y) del dibujo sobre la cara; devuelve píxeles (x, y, z)."""
    def __init__(s, o): s.b = BVHTree.FromPolygons([Vector(((v.co.x) / U, (OJO_Z - v.co.z) / U, (OJO_Y - v.co.y) / U)) for v in o.data.vertices], [p.vertices for p in o.data.polygons])
    def __call__(s, x, y, sal=1.2):
        p, n, _, _ = s.b.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1)))
        if p is None: p = Vector((x, y, -60))
        return np.array((p.x, p.y, p.z + sal))


def tira(nombre, cara, curvas, mat, sal=1.2, filas=2, claves=None, baja=None):
    """Banda entre una curva superior y otra inferior, listas de (x, y). claves: {nombre: (superior, inferior)}; baja: {nombre: píxeles de mandíbula}."""
    def pts(c, d=0.0): a, b = c; q = np.array([cara(p[0] + (r[0] - p[0]) * j / filas, p[1] + (r[1] - p[1]) * j / filas, sal) for p, r in zip(a, b) for j in range(filas + 1)]); return mundo(mandibula(q, d) if d else q)
    n = len(curvas[0]); w = filas + 1; vuelta = curvas[0][-1][0] < curvas[0][0][0]; f = [((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)[::-1 if vuelta else 1]) for i in range(n - 1) for j in range(filas)]
    me = bpy.data.meshes.new(nombre); me.from_pydata(pts(curvas).tolist(), [], f); uv = me.uv_layers.new(name="UV"); an = np.repeat([math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(*curvas)], w)
    for p in me.polygons:
        p.use_smooth = True
        for li, vi in zip(p.loop_indices, p.vertices): uv.data[li].uv = ((vi // w) / (n - 1), 1 - (vi % w) / filas)
    me.attributes.new("grueso", "FLOAT", "POINT").data.foreach_set("value", an.astype(np.float32)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o.visible_shadow = False
    if claves or baja:
        o.shape_key_add(name="Base")
        for k in dict.fromkeys([*(claves or {}), *(baja or {})]): q = o.shape_key_add(name=k); q.value = 0; q.data.foreach_set("co", pts((claves or {}).get(k, curvas), (baja or {}).get(k, 0.0)).astype(np.float32).ravel())
    return o


def trazo(pts, g, n=18, forma="fino", lado=1):
    """Línea de tinta de grosor variable: fino = punta en los dos extremos; cae = fuerte al principio; llega = fuerte al final."""
    P = catmull(pts, n); t = np.linspace(0, 1, n + 1); w = {"fino": np.sin(math.pi * np.clip(t, .04, .96)) ** .7, "cae": (1 - t) ** .8 * paso(t, -.02, .06), "llega": t ** .8 * paso(1 - t, -.02, .06), "igual": paso(t, -.06, .08) * paso(1 - t, -.06, .08)}[forma] * g / 2 + .05
    d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); nr = np.stack([d[:, 1], -d[:, 0]], 1); nr = np.where((nr[:, 1:] > 0) & (np.abs(nr[:, 1:]) > .2), -nr, nr) if abs(P[-1, 0] - P[0, 0]) > abs(P[-1, 1] - P[0, 1]) else nr
    a, b = P + nr * w[:, None], P - nr * w[:, None]; e = np.array([lado, 1]); return [tuple(q) for q in a * e], [tuple(q) for q in b * e]


OJO, RIX, RIY = 54.5, 11.8, 12.2   # centro del iris y sus radios
_SUP = _t((31.5, 4), (36, -1), (45, -6), (55, -7.6), (66, -6.6), (76, -3.6), (84, .6)); _INF = _t((31.5, 4.4), (37, 8.4), (47, 10.6), (59, 11), (70, 9), (78, 5), (84, 1.0))
_PES = _t((31.5, 1.8), (37, 3.6), (46, 4.3), (57, 4.2), (68, 4.6), (78, 4.4), (84, 3.2)); _CIE = _t((31.5, 4.2), (45, 9), (59, 10.4), (72, 7.4), (84, 1.2)); _ARC = _t((31.5, 4.2), (45, -3.4), (58, -5.6), (72, -3.2), (84, 1.8))


def _parpado(cierra=0.0, alegre=0.0, abre=0.0, n=25):
    """Párpado superior e inferior del ojo derecho del dibujo: cierra y alegre llevan los dos a una línea; abre los separa."""
    x = 31.5 + 52.5 * (1 - np.cos(np.linspace(0, math.pi, n))) / 2; s, i = curva(_SUP, x), curva(_INF, x); c = curva(_ARC if alegre else _CIE, x); k = max(cierra, alegre); q = np.sin(math.pi * (x - 31.5) / 52.5); s, i = s + (c - s) * k - abre * 3.6 * q, i + (c + .3 - i) * k + abre * 1.6 * q; return list(zip(x, s)), list(zip(x, np.maximum(i, s + .1)))


def _pestana(sup, k=1.0):
    """Línea gruesa de las pestañas sobre el párpado, con el rabillo hacia fuera."""
    x, y = np.array(sup).T; g = curva(_PES, x) * k; co = paso(x, 76, 84); a = list(zip(x + 4.2 * co, y - g * (1 - .75 * co) - 1.2 * co)); b = list(zip(x + 4.2 * co * .95, y + .5 + .9 * co)); a.insert(0, (30.2, y[0] + 1.0)); b.insert(0, (30.6, y[0] + 1.8)); return a, b


_CS = [(18.5, -28.5), (21.5, -33.2), (29, -34.6), (45, -37.6), (62, -40.8), (78.5, -43.6), (84, -42.4), (91, -36.6), (97, -31), (102.5, -25.6)]; _CI = [(18.6, -25), (21, -21.6), (27, -20.4), (41, -22.8), (57, -26.4), (71, -30.2), (84, -31.4), (91.5, -30), (97.5, -27.6), (102.7, -25.2)]


def _ceja(sube=0.0, dentro=0.0, n=30):
    a, b = catmull(_CS, n), catmull(_CI, n)
    for q in (a, b): q[:, 1] -= sube + dentro * (1 - (q[:, 0] - 18) / 85) ** 1.5
    return [tuple(p) for p in a], [tuple(p) for p in b]


def _boca(abre=0.0, ancho=1.0, sonrie=0.0, redonda=0.0, n=25):
    """Línea de la boca (o abertura): (arriba, abajo). Cerrada es un trazo con las comisuras marcadas."""
    s = np.linspace(-1, 1, n); x = 43.6 * ancho * s; c = np.clip(1 - np.abs(s) ** (2.6 - .6 * redonda), 0, 1); y = 114.0 - 2.4 * np.abs(s) ** 1.2 - .7 * campana(np.abs(s), .33, .16) - sonrie * np.abs(s) ** 1.7; g = (.75 + .9 * campana(np.abs(s), .93, .07)) * np.sqrt(np.clip((1 - np.abs(s)) / .03, .05, 1)); return list(zip(x, y - g - abre * .16 * c)), list(zip(x, y + g + abre * .84 * c))


def _labio(boca, arriba=True):
    """Banda del labio superior, encima de la línea de la boca."""
    x, y = np.array(boca).T; s = x / np.abs(x).max(); g = 4.6 * np.clip(1 - np.abs(s) ** 4, 0, 1) + .1 - 1.0 * campana(s, 0, .16); return list(zip(x, y - g)), list(zip(x, y + .6))


def material_ojo(lado, iris=IRIS):
    """Blanco con la sombra del párpado, iris, pupila y brillo. El iris sigue a «mirada_x» y «mirada_y» (-1 a 1)."""
    m = bpy.data.materials.new(f"Ojo {'L' if lado > 0 else 'R'}"); g = G(arbol=m.node_tree); x, _, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); ob = lambda n: g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"]; px = 1 / U
    ex, ey = g.resta(g.por(x, px), g.suma(lado * OJO, g.por(ob("mirada_x"), 11))), g.resta(g.por(g.resta(OJO_Z, z), px), g.por(ob("mirada_y"), -7)); v = g.por(g.resta(1, g.xyz(g.n("ShaderNodeUVMap").outputs[0])[1]), g.n("ShaderNodeAttribute", attribute_name="grueso").outputs["Fac"])   # v: píxeles bajo el párpado
    r = lambda cx, cy, rx, ry: g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(ex, cx), rx), g.m("DIVIDE", g.resta(ey, cy), ry), 0)); dentro = lambda q, b=.05: g.rampa(q, 1 + b, 1 - b); tinta = T.tono(TINTA, "Sombra", .7)
    blanco = g.mezcla(.42, T.tono("Crema cálida"), T.tono("Nieve lila"))
    gris = g.mezcla(.16, T.tono("Gris piedra", "Sol", .84), T.tono(PIEL, "Medio"))
    c = g.mezcla(g.rampa(v, 5.1, 4.0), blanco, gris); q = r(0, 0, RIX, RIY)
    ir = g.mezcla(g.rampa(ey, 2.5, 8.5), T.tono(iris, "Medio"), T.tono(iris)); ir = g.mezcla(dentro(r(1.0, 7.2, 4.6, 2.8), .4), ir, T.tono(iris, "Sol", 1.35)); ir = g.mezcla(g.rampa(g.ruido(g.vec(g.por(g.m("ARCTAN2", ex, ey), 5), 0, lado), 1), .56, .66), ir, T.tono(iris, "Medio")); ir = g.mezcla(g.rampa(v, 5.2, 3.8), ir, T.tono(iris, "Sombra", 1.4)); ir = g.mezcla(g.rampa(q, .84, .92), ir, tinta); ir = g.mezcla(dentro(r(0, -2.6, 4.4, 4.7), .08), ir, tinta)
    c = g.mezcla(dentro(q, .04), c, ir); c = g.mezcla(dentro(r(-6.6, -4.4, 3.1, 2.7), .10), c, T.tono("Nieve lila")); c = g.mezcla(g.por(dentro(r(4.6, 4.4, 1.6, 1.5), .3), .55), c, T.tono("Durazno")); T._sale(g, c); m["gama"] = f"Crema cálida, Gris piedra, {PIEL}, {iris}, {TINTA}, Nieve lila, Durazno"; return m


def material_ceja():
    """Ceja castaña con filo de tinta y pelos en el arranque."""
    m = bpy.data.materials.new("Cejas"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); an = g.n("ShaderNodeAttribute", attribute_name="grueso").outputs["Fac"]; filo = g.por(g.m("MINIMUM", v, g.resta(1, v)), an); r = g.ruido(g.vec(g.suma(g.por(u, 26), g.por(v, 3.5)), g.por(v, 1.2), 0), 1)
    c = g.mezcla(g.por(g.rampa(r, .52, .62), .6), T.tono(TINTA), T.tono(PELO)); c = g.mezcla(g.por(g.rampa(v, .45, .25), .8), c, T.tono(TINTA, "Medio")); c = g.mezcla(g.rampa(g.suma(filo, g.por(g.rampa(u, .05, .0), g.por(g.resta(r, .75), 8))), 1.25, .75), c, T.tono(TINTA, "Sombra")); T._sale(g, c); m["gama"] = f"{TINTA}, {PELO}"; return m


def material_boca():
    """Cerrada, todo es tinta; al abrir aparecen el interior, los dientes y la lengua."""
    m = bpy.data.materials.new("Boca"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); ab = g.rampa(g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="abierta").outputs["Fac"], .06, .25); c = T.tono("Granate", "Sombra", .5); tinta = T.tono(TINTA, "Sombra")
    c = g.mezcla(g.rampa(v, .36, .28), c, T.tono("Granate", "Medio")); c = g.mezcla(g.por(g.rampa(v, .68, .72), g.rampa(g.m("ABSOLUTE", g.resta(u, .5)), .38, .34)), c, T.tono("Crema cálida")); bo = g.m("MINIMUM", v, g.resta(1, v)); c = g.mezcla(g.m("MAXIMUM", g.rampa(bo, .09, .05), g.resta(1, ab)), c, tinta); T._sale(g, c); m["gama"] = f"Granate, Crema cálida, {TINTA}"; return m


EXPRESIONES = {   # propiedad del hueso «cabeza» -> (mínimo, máximo, descripción)
    "parpadeo": (0, 1, "Cierra los ojos"), "ojos_alegres": (0, 1, "Ojos en arco, sonriendo"), "ojos_abiertos": (0, 1, "Sorpresa"), "mirada_x": (-1, 1, "Mirada a los lados (+ hacia la izquierda del personaje)"), "mirada_y": (-1, 1, "Mirada arriba y abajo"),
    "cejas_arriba": (0, 1, "Cejas altas"), "cejas_compasion": (0, 1, "Sube el interior de las cejas"), "cejas_firmes": (0, 1, "Baja el interior de las cejas"), "sonrisa": (0, 1, "Sonrisa"), "tristeza": (0, 1, "Comisuras hacia abajo"),
    "boca_A": (0, 1, "Boca abierta"), "boca_E": (0, 1, "Boca ancha"), "boca_O": (0, 1, "Boca redonda"), "boca_U": (0, 1, "Labios juntos")}

# trazos de la cara: (nombre, material, puntos, grosor en píxeles, forma, lados). lados: 2 = los dos, 1 = solo el derecho del dibujo, -1 = solo el izquierdo, 0 = central
TRAZOS = (("Bolsa", "medio", [(25.5, 11), (29.5, 16.5), (37, 21.5), (48, 25.5)], 1.5, "cae", 2), ("Bolsa de fuera", "suave", [(83, 11), (78, 15), (71, 19)], 1.3, "fino", 2), ("Pata de gallo", "suave", [(98, -6), (94, -3.8), (89.5, -3.6)], 1.0, "fino", 2),
          ("Entrecejo", "suave", [(17.5, -47), (13.4, -39), (12, -32), (13.6, -26), (18, -19.5)], 1.7, "fino", 2), ("Cuenca", "medio", [(20, -18.5), (14.5, -11), (11.6, -3)], 1.2, "fino", 2), ("Caballete", "tinta", [(9.2, 1), (11, 14), (11.4, 31), (10.6, 47), (11, 68)], 1.25, "cae", 1), ("Caballete", "suave", [(9.4, 6), (8.7, 18), (8.4, 34)], 1.3, "fino", -1),
          ("Aleta", "tinta", [(23.2, 55), (27, 60), (28.6, 66), (27.2, 72), (22.5, 77.5)], 1.15, "fino", 2), ("Base de la nariz", "tinta", [(-23, 73.6), (-18.5, 74), (-12, 77.6), (-7.5, 82), (0, 84.6), (7.5, 82), (12, 77.6), (18.5, 74), (23, 73.6)], 1.8, "fino", 0), ("Surco", "suave", [(27, 58), (33.5, 66), (44, 77)], 1.8, "fino", 2),
          ("Mejilla", "suave", [(102, 34), (95.5, 43.5), (85.5, 52.5), (79, 63), (76, 75), (75, 90)], 1.25, "cae", 2), ("Frente 1", "suave", [(-28, -78.5), (-5, -77.4), (19, -78.6)], 1.0, "fino", 0), ("Frente 2", "suave", [(-52, -70.5), (-33, -68), (-14, -65)], 1.1, "fino", 0), ("Frente 3", "suave", [(17, -65), (32, -67.6), (48, -70.6)], 1.1, "fino", 0))


def rasgos(cab):
    cara = Cara(cab); os_ = []; mat = {"tinta": T.plano("Tinta", TINTA, "Sombra"), "medio": T.plano("Tinta parda", TINTA, "Sol"), "suave": T.plano("Tinta suave", PIEL, "Sombra", 1.12)}; mc, labio = material_ceja(), T.plano("Labio", PIEL, "Medio", .93)
    ojo = {"Base": _parpado(), "parpadeo": _parpado(cierra=1), "ojos_alegres": _parpado(alegre=1), "ojos_abiertos": _parpado(abre=1)}; op = {k: v for k, v in ojo.items() if k != "Base"}
    for L, s in (("L", 1), ("R", -1)):
        e = lambda c: tuple([(s * x, y) for x, y in q] for q in c); d = lambda f, *a: {k: e(f(v, *a)) for k, v in op.items()}
        def pliegue(o_, k=1.0): q = np.array(o_[0]); x = np.linspace(29.5, 81.5, 19); y = np.interp(x, q[:, 0], q[:, 1]) * .55 + np.interp(x, [29.5, 38, 47, 59, 72, 81.5], [-7, -11.4, -14.8, -16.8, -15, -10.6]) * k - np.interp(x, q[:, 0], curva(_SUP, q[:, 0])) * .55; return trazo(list(zip(x, y)), 1.5)
        def bajo(o_): q = [p for p in o_[1] if 36 < p[0] < 76]; return trazo([(x, y + .3) for x, y in q[::2]], 1.35)
        ce = lambda *a: e(_ceja(*a))
        os_ += [tira(f"Ojo.{L}", cara, e(ojo["Base"]), material_ojo(s), 1.6, 5, d(lambda v: v)), tira(f"Pestaña.{L}", cara, e(_pestana(ojo["Base"][0])), mat["tinta"], 3.4, 2, d(lambda v: _pestana(v[0]))), tira(f"Pliegue del ojo.{L}", cara, e(pliegue(ojo["Base"])), mat["medio"], 1.6, 1, d(pliegue)), tira(f"Párpado inferior.{L}", cara, e(bajo(ojo["Base"])), mat["medio"], 2.6, 1, d(bajo)),
                tira(f"Ceja.{L}", cara, ce(), mc, 2.4, 4, {"cejas_arriba": ce(8.5, 0), "cejas_compasion": ce(1.5, 9), "cejas_firmes": ce(-2.0, -4.5)})]
    for n, k, p, w, f, lados in TRAZOS:
        for s in {2: (1, -1), 1: (1,), -1: (-1,), 0: (0,)}[lados]: os_.append(tira(n + {1: ".L", -1: ".R", 0: ""}[s], cara, trazo(p, w, 26, f, s or 1), mat[k], 1.3, 1))
    b = {"Base": _boca(), "sonrisa": _boca(0, 1.06, 5.5), "tristeza": _boca(0, .95, -4), "boca_A": _boca(17, .82, 0), "boca_E": _boca(8.5, 1.0, 1.5), "boca_O": _boca(15, .50, 0, 1), "boca_U": _boca(5, .40, 0, 1)}; q = {k: v for k, v in b.items() if k != "Base"}
    os_ += [tira("Labio superior", cara, _labio(b["Base"][0]), labio, 1.4, 2, {k: _labio(v[0]) for k, v in q.items()}), tira("Boca", cara, b["Base"], material_boca(), 2.4, 6, q)]; return os_


def oreja(lado, n=26, m=20):
    """Oreja: pabellón cerrado por secciones, con el borde vuelto y la concha hundida. Las líneas de dentro son trazos de tinta."""
    t = np.linspace(0, 1, n); y = -36 + 92 * t; an = np.interp(t, [0, .08, .2, .4, .55, .7, .85, .95, 1], [3, 19, 30, 36, 35, 30, 21, 12, 4]); xb = np.interp(y, [-36, 0, 56], [112, 112, 110]); zb = np.interp(y, [-36, 0, 56], [-109, -102, -106]); V = []
    dr = np.array([.70, -.75]); no = np.array([.75, .66])   # hacia el borde y hacia delante-fuera
    for i in range(n):
        for j in range(m): a = 2 * math.pi * j / m; u = .5 - .5 * math.cos(a) if j <= m / 2 else .5 + .5 * math.cos(a - math.pi); k = 1 if 0 < a < math.pi else -1; h = k * (3.2 * math.sqrt(max(0, 1 - (2 * u - 1) ** 6))) * min(1, an[i] / 12); h += (2.6 * campana(u, .84, .12) - 3.0 * campana(u, .48, .20) * float(campana(t[i], .45, .28))) * (k > 0) * min(1, an[i] / 20); x, z = np.array([xb[i], zb[i]]) + dr * an[i] * u + no * h; V.append((lado * (x - 1), y[i], z))
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)[::lado] for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-lado], tuple(range((n - 1) * m, n * m))[::lado]]; L = "L" if lado > 0 else "R"
    me = bpy.data.meshes.new(f"Oreja.{L}"); me.from_pydata(mundo(V).tolist(), [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    def en(u, yy, s=3.2): i = (yy + 36) / 92 * (n - 1); w = np.interp(i, range(n), an); h = 3.2 * math.sqrt(max(0, 1 - (2 * u - 1) ** 6)) + 2.6 * campana(u, .84, .12) - 3.0 * campana(u, .48, .20) * campana(i / (n - 1), .45, .28) + s - 2.2; x, z = np.array([np.interp(yy, y, xb), np.interp(yy, y, zb)]) + dr * w * u + no * h; return np.array((lado * (x - 1), yy, z))
    # Sombra de la concha bajo el hélix, siguiendo la sección real del pabellón.
    u = .5 - .5 * np.cos(2 * np.pi * np.arange(m) / m)
    h = paso(u, .22, .48) * paso(u, .78, .62) * paso(y[:, None], 34, 14)
    me.attributes.new("concha", "FLOAT", "POINT").data.foreach_set("value", h.ravel().astype(np.float32))
    lin = []
    for pts, g in (([(.48, -18), (.35, -5), (.44, 7), (.31, 16), (.36, 24), (.24, 30), (.25, 32)], 1.85), ([(.68, -14), (.75, 4), (.65, 18), (.44, 27), (.32, 32), (.25, 32)], 1.45)):
        P = np.array([en(*q, 3.6) for q in catmull(pts, 20)]); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); la = np.cross(d, np.array([lado * .75, 0, .66])); w = (np.sin(math.pi * np.linspace(.04, .96, 21)) ** .6 * g / 2)[:, None]; q = np.stack([P + la * w, P - la * w], 1).reshape(-1, 3); me = bpy.data.meshes.new(f"Línea de oreja.{L}"); me.from_pydata(mundo(q).tolist(), [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(20)]); k = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(k); me.materials.append(T.plano("Pliegue de oreja", TINTA, "Medio")); k.visible_shadow = False; lin.append(k)
    return o, lin


def controlar(r, os_):
    """Propiedades del hueso «cabeza» -> claves de forma y mirada."""
    hb = r.pose.bones["cabeza"]
    for k, (a, b, d) in EXPRESIONES.items(): hb[k] = 0.0; hb.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b, description=d)
    def manda(dr, k): dr = dr.driver; dr.type = "SCRIPTED"; v = dr.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["cabeza"]["{k}"]'; dr.expression = "v"
    for o in os_:
        ks = o.data.shape_keys
        if ks:
            for q in ks.key_blocks[1:]: manda(q.driver_add("value"), q.name)
        if o.name.startswith("Ojo"):
            for k in ("mirada_x", "mirada_y"): o[k] = 0.0; manda(o.driver_add(f'["{k}"]'), k)
        if o.name == "Boca":
            o["abierta"] = 0.0; dr = o.driver_add('["abierta"]').driver; dr.type = "SCRIPTED"
            for n in "AEOU": v = dr.variables.new(); v.name = n; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["cabeza"]["boca_{n}"]'
            dr.expression = "A + E + O + U"


# ---- pelo -------------------------------------------------------------------------------------------------------
# Guías del lado derecho del dibujo, de la raya a la punta, de la cortina delantera (0) a la nuca (5). Contrastadas con las tres vistas.
GUIAS = np.array([
    [(1, -131, 31), (16, -149, 38), (40, -164, 39), (62, -148, 30), (77, -124, 19), (89, -88, 6), (107, -42, -22), (122, -19, -80), (139, -4, -144), (134, 58, -168), (118, 140, -140), (106, 215, -100)],
    [(1, -180, 22), (26, -203, 25), (62, -196, 17), (96, -168, 2), (119, -132, -14), (136, -88, -26), (150, -42, -50), (158, -4, -105), (160, 48, -140), (143, 112, -136), (140, 192, -108), (137, 268, -84)],
    [(1, -215, -12), (32, -229, -14), (72, -216, -24), (108, -186, -40), (133, -146, -58), (147, -98, -80), (157, -45, -108), (167, 5, -136), (164, 55, -156), (146, 108, -156), (154, 176, -138), (150, 240, -106)],
    [(1, -229, -62), (34, -235, -66), (76, -221, -80), (113, -186, -100), (135, -140, -114), (147, -88, -134), (156, -30, -158), (163, 25, -174), (155, 72, -182), (146, 108, -190), (156, 140, -204), (182, 152, -222)],
    [(1, -232, -114), (34, -235, -132), (74, -221, -162), (102, -186, -194), (117, -134, -217), (121, -74, -226), (126, -15, -234), (126, 36, -236), (120, 84, -234), (118, 134, -230), (134, 178, -224), (140, 214, -214)],
    [(0, -228, -152), (0, -220, -190), (0, -199, -222), (0, -164, -248), (0, -116, -264), (0, -60, -269), (0, -5, -272), (0, 50, -266), (0, 100, -254), (0, 150, -244), (0, 195, -238), (0, 232, -234)]], float)
_VG = np.stack([catmull(g, 220) for g in GUIAS])   # guías muestreadas a lo largo


def melena(u, v, lado=1):
    """Punto y normal de la superficie del pelo: u de la cortina (0) a la nuca (1), v de la raya (0) a la punta (1)."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); fu, fv = u.ravel(), np.clip(v.ravel(), 0, 1)
    def S(a, b):
        k = np.clip(b * 220, 0, 219.999); i = k.astype(int); f = (k - i)[:, None]; g = _VG[:, i] * (1 - f) + _VG[:, i + 1] * f; m = len(GUIAS) - 1; g = np.concatenate([2 * g[:1] - g[1:2], g, g[-2:-1] * np.array([-1, 1, 1])]); x = a * m; j = np.clip(np.floor(x).astype(int), 0, m - 1); t = (x - j)[:, None]; w = np.arange(len(a)); p, q, r_, s = g[j, w], g[j + 1, w], g[j + 2, w], g[j + 3, w]
        return .5 * (2 * q + (r_ - p) * t + (2 * p - 5 * q + 4 * r_ - s) * t * t + (3 * q - p - 3 * r_ + s) * t ** 3)
    e = 4e-3; P = S(fu, fv); du = S(fu + e, fv) - S(fu - e, fv); dv = S(fu, np.minimum(fv + e, 1)) - S(fu, np.maximum(fv - e, 0)); N = np.cross(dv, du); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); c = np.array([0, 20, -140]); N *= np.where(((P - c) * N).sum(1) < 0, -1, 1)[:, None]
    q = np.array([lado, 1, 1]); return (P * q).reshape(*u.shape, 3), (N * q).reshape(*u.shape, 3)


class Mechones:
    """Reúne mechones cerrados de sección de lente en una malla, con UV (a lo ancho, a lo largo) y el grupo «linea»."""
    def __init__(s): s.v = []; s.f = []; s.uv = []; s.g = []; s.k = []; s.n = 0
    def pon(s, P, N, medio, grosor, tono=.5, sec=14, linea=None, v0=0.0, v1=1.0):
        """P, N: centro y normal por sección; medio: medio ancho; grosor: abombado. También admite P de (secciones, sec, 3) ya hecho."""
        n = len(P); a = 2 * np.pi * np.arange(sec) / sec
        if P.ndim == 2:
            d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); N = N - d * (N * d).sum(1, keepdims=True); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); la = np.cross(d, N); c, e = np.cos(a), np.sin(a); P = P[:, None] + la[:, None] * (medio[:, None] * c)[..., None] + N[:, None] * (grosor[:, None] * np.where(e > 0, e, .45 * e))[..., None]
        k = s.n; s.v.append(P.reshape(-1, 3)); s.n += n * sec; i = np.arange(n - 1)[:, None] * sec + np.arange(sec); j = np.arange(n - 1)[:, None] * sec + (np.arange(sec) + 1) % sec; s.f += (k + np.stack([i, j, j + sec, i + sec], -1).reshape(-1, 4)).tolist(); vv = v0 + (v1 - v0) * np.arange(n) / (n - 1); u = .5 + .5 * np.cos(a)
        for q in range(n - 1): s.uv += [x for b in range(sec) for x in ((u[b], vv[q]), (u[(b + 1) % sec], vv[q]), (u[(b + 1) % sec], vv[q + 1]), (u[b], vv[q + 1]))]
        s.f += [list(range(k, k + sec))[::-1], list(range(k + (n - 1) * sec, k + n * sec))]; s.uv += [(.5, v0)] * sec + [(.5, v1)] * sec; w = np.clip(medio / max(medio.max(), 1e-6), 0, 1) if linea is None else linea; s.g += np.repeat(w, sec).tolist(); s.k += [tono] * (n * sec)
    def hecho(s, nombre, mat):
        import bmesh
        me = bpy.data.meshes.new(nombre); me.from_pydata(mundo(np.concatenate(s.v)).tolist(), [], s.f); me.polygons.foreach_set("use_smooth", [True] * len(s.f)); me.uv_layers.new(name="UV").data.foreach_set("uv", np.array(s.uv, np.float32).ravel()); me.attributes.new("tono", "FLOAT", "POINT").data.foreach_set("value", np.array(s.k, np.float32)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); g = o.vertex_groups.new(name="linea")
        for i, w in enumerate(s.g): g.add([i], float(min(1, max(.02, w))), "REPLACE")
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o


def pelo(mat, semilla=4):
    """Melena con raya en medio: mechones anchos sobre la superficie de las guías, que se separan en puntas hacia los hombros."""
    rr = random.Random(semilla); M = Mechones(); r = rr.uniform
    def mechon(s, u0, u1, v0, v1, sube, grosor, punta=.62, curva_=0.0, n=44, tono=.5, exp=1.5, raiz=1.0, sec=16):
        t = np.linspace(0, 1, n); v = v0 + (v1 - v0) * t; q = np.clip((t - punta) / (1 - punta), 0, 1); w = (1 - q ** exp) ** .9 * (raiz + (1 - raiz) * paso(t, 0, .25)); w = np.maximum(w, .015); uc = (u0 + u1) / 2 + curva_ * q ** 1.4; a = 2 * np.pi * np.arange(sec) / sec; c, e = np.cos(a), np.sin(a)
        P, N = melena(uc[:, None] + (u1 - u0) / 2 * w[:, None] * c, np.broadcast_to(v[:, None], (n, sec)), s); al = np.where(e > 0, e, .5 * e) * grosor * (w ** .55)[:, None] * (.35 + .65 * paso(t, 0, .10))[:, None]; P = P + N * (sube - 9 + al)[..., None]
        # El forro queda bajo la cortina. En la sien, el pelo rodea el pabellón por detrás.
        if tono == 0:
            P[..., 2] -= 46 * paso(v[:, None], .48, .63) * paso(P[..., 2], -208, -144)
        # Solapar las raíces y afinar la tinta en la raya salvo en los encuentros de los mechones.
        P[..., 0] -= s * 3.4 * paso(v[:, None], .10, 0)
        tinta = np.clip(w * 1.6, .12, 1) * paso(v, .008, .09) * (tono > 0)   # el forro no lleva contorno: su borde de abajo se leía como una raya recta tras la oreja
        M.pon(P, None, w, None, tono, sec, tinta, v0, v1)
    for s in (1, -1):
        d = lambda k: s * k   # pequeñas diferencias entre lados
        # forro: tapa huecos entre mechones y hace de pelo interior, en sombra
        mechon(s, .06, 1.03, .0, .775, -7, 3, .985, n=46, tono=0.0, sec=40)
        # caída: mechones de media melena a la punta, con el camino, la cara y el medio ancho medidos en las vistas
        for pts, nn, an, pu in (([(112, 70, -260), (112, 125, -240), (114, 175, -232), (121, 218, -222)], (.4, 0, -.9), 24, .42), ([(70, 60, -262), (72, 130, -252), (69, 182, -244), (76, 230, -236)], (.2, 0, -1), 25, .45), ([(24, 60, -270), (26, 130, -258), (23, 190, -248), (32, 240, -240)], (.08, 0, -1), 26, .45), ([(48, 90, -262), (50, 150, -252), (47, 205, -243), (42, 246, -236)], (.15, 0, -1), 14, .4),
                                ([(140, 60, -200), (141, 115, -206), (150, 158, -204), (163, 184, -192), (166, 206, -178)], (.7, 0, .5), 17, .42), ([(158, 20, -160), (155, 70, -176), (147, 104, -184), (152, 132, -200), (165, 148, -215), (184, 151, -226)], (.55, -.1, .6), 14, .45), ([(150, 40, -146), (149, 95, -158), (146, 145, -150), (152, 188, -132), (156, 218, -114), (150, 240, -102)], (.82, 0, .55), 20, .42),
                                ([(136, 100, -146), (137, 160, -134), (135, 196, -122), (141, 224, -110)], (.75, 0, .6), 9, .35), ([(140, 4, -172), (146, 72, -147), (137, 126, -136), (121, 176, -114), (123, 226, -96), (138, 268, -82)], (.75, 0, .65), 25, .46), ([(118, 26, -187), (117, 105, -151), (101, 150, -104), (96, 186, -88), (104, 229, -73)], (.75, 0, .65), 12, .42),
                                ([(150, -62, -76), (160, -18, -104), (159, 28, -128), (150, 78, -142), (141, 128, -140), (138, 172, -126)], (.80, 0, .60), 24, .55)):   # el último une la cortina con la caída, por detrás de la oreja
            q = np.array([s, 1, 1]); P = catmull([(x + r(-2, 2), y + r(-4, 4), z) for x, y, z in pts], 48); t = np.linspace(0, 1, 49); w = an * np.minimum(.03 + .97 * paso(t, -.04, .32), 1 - .985 * np.clip((t - pu) / (1 - pu), 0, 1) ** 1.25); N = np.tile(np.array(nn), (49, 1)); P = (P - N * 23 * (1 - paso(t, 0, .38))[:, None]) * q; M.pon(P, N * q, w, np.minimum(7, .5 * w + .3), r(.3, .7), 16, np.clip(w / an * 1.5, .12, 1), .5, 1)
        # mechones grandes, de atrás adelante: cada uno monta un poco sobre el anterior y se afina sobre la caída
        for u0, u1, v1, sube, gr, pu, cu in ((.80, 1.02, .90, 0, 7, .62, .0), (.62, .84, .88, 1, 8, .60, .02), (.44, .66, .86, 2.5, 8, .60, .02), (.27, .47, .84, 4, 8, .60, .02), (.095, .30, .84, 5.5, 8, .62, .02), (-.012, .125, .80, 6, 6, .66, .02)): mechon(s, u0, u1, 0, v1 + r(-.01, .01), sube, gr, pu, cu + r(-.006, .006), tono=r(.35, .65), exp=1.7)
        # hebras sueltas de la sien y del lado
        for pts, an in (([(146, -96, -34), (160, -62, -40), (170, -28, -67), (168, 4, -113), (163, 21, -143)], 6.5), ([(158, -25, -96), (171, 8, -112), (175, 34, -126), (168, 58, -136), (156, 82, -142)], 7.0)):
            P = catmull([(s * (x + r(-2, 2)), y + r(-3, 3), z) for x, y, z in pts], 24); t = np.linspace(0, 1, 25); w = an / 2 * np.minimum(paso(t, -.05, .35), (1 - t) ** .75 + .02); M.pon(P, P - np.array([0, 20, -140]), w, w * .6, .55, 10, None, .3, .8)
    for P in M.v:
        x, y, z = P.T
        sien = paso(y, -32, 16) * paso(y, 96, 42) * paso(np.abs(x), 169, 138)
        z -= sien * 37 * paso(z, -200, -124)
        # Menos volumen en las puntas y en la curva de la coronilla.
        x *= 1 - .055 * campana(y, 105, 43)
        y += 8 * paso(y, -150, -219) * paso(np.abs(x), 12, 64)
        # Coronilla y vuelo de la sien en tres cuartos, conservando el ancho frontal.
        y -= 5 * paso(y, -154, -211) * paso(z, -80, -165)
        z -= 5 * paso(y, -148, -199) * paso(z, -90, -164)
        z += 9 * paso(x, 78, 125) * paso(z, -80, -22) * paso(y, -225, -152) * paso(y, 8, -55)
        # La cortina derecha del dibujo es algo más estrecha.
        x -= paso(x, 84, 156) * (7 + 6 * campana(y, 103, 43))
    return M.hecho("Pelo", mat)


def sombra_pelo(nu=40, nv=40):
    """Superficie lisa algo por dentro del pelo: da su sombra sobre la cara y los hombros sin manchar los propios mechones. La cámara no la ve."""
    V, F = [], []
    for s in (1, -1):
        u, v = np.meshgrid(np.linspace(-.01, 1.0, nu), np.linspace(0, .84, nv), indexing="ij"); P, N = melena(u, v, s); k = len(V) * nu * nv; V.append((P - N * 19).reshape(-1, 3)); F += [(k + i * nv + j, k + (i + 1) * nv + j, k + (i + 1) * nv + j + 1, k + i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    me = bpy.data.meshes.new("Sombra del pelo"); me.from_pydata(mundo(np.concatenate(V)).tolist(), [], F); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(T.plano("Tinta parda", TINTA, "Sol")); o.visible_camera = False; return o


def material_pelo(nombre="Pelo", color=PELO):
    """Pelo a tinta: dos tonos planos, brillo pintado en dientes a lo largo de cada mechón y hebras oscuras finas."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); to = g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"]; s = g.por(to, 37)
    hebra = g.suma(g.por(g.ruido(g.vec(g.suma(g.por(u, 4.2), s), g.por(v, 1.2), 0), 1), .80), g.por(g.ruido(g.vec(g.suma(g.por(u, 12), s), g.por(v, 2.4), 5), 1), .20)); o = T.nodo_figura(g, color, **AJ_PELO); n = o["Color"].node; g.con(g.por(g.resta(hebra, .5), 1.1), n.inputs["Luz extra"]); luz = o["Luz"]; c = o["Color"]
    # En UV, v sigue el pelo. Cada diente comparte su origen y su inclinación con la mecha.
    corte = g.suma(g.por(u, 5.8), g.por(s, .41))
    diente = g.m("ABSOLUTE", g.resta(g.m("FRACT", corte), .46))
    ritmo = g.ruido(g.vec(g.por(u, 3.8), s, 7), 1)
    centro = g.suma(.315, g.por(g.resta(ritmo, .5), .28))
    centro = g.suma(centro, g.por(g.resta(hebra, .5), .16))
    ancho = g.suma(.014, g.por(diente, .118))
    distancia = g.resta(g.m("ABSOLUTE", g.resta(v, centro)), ancho)
    banda = g.por(g.rampa(distancia, .006, -.004), g.rampa(hebra, .41, .48))
    reflejo = g.por(g.rampa(hebra, .53, .60), g.rampa(g.m("ABSOLUTE", g.resta(v, .77)), .10, .015))
    banda = g.m("MAXIMUM", banda, g.por(reflejo, .52))
    c = g.mezcla(g.por(banda, g.suma(.18, g.por(luz, .82))), c, T.tono(color, "Claro", 1.37))
    raiz = g.suma(v, g.por(g.resta(hebra, .5), .28))
    destello = g.por(g.rampa(g.m("ABSOLUTE", g.resta(raiz, .123)), .056, .022), g.rampa(ritmo, .44, .59))
    c = g.mezcla(g.por(destello, .74), c, T.tono(color, "Claro", 1.27))
    c = g.mezcla(g.por(.63, g.rampa(raiz, .116, .008)), c, T.tono(color, "Medio"))
    li = g.ruido(g.vec(g.suma(g.por(u, 2.2), s), g.por(v, .7), 11), 1); an = g.por(g.rampa(g.ruido(g.vec(g.por(v, 4), s, 2), 1), .46, .64), .010); c = g.mezcla(g.rampa(g.m("ABSOLUTE", g.resta(li, .5)), an, g.por(an, .6)), c, T.tono(TINTA, "Sombra")); c = g.mezcla(g.rampa(to, .02, .005), c, g.mezcla(g.por(g.rampa(hebra, .44, .40), .35), T.tono(color, "Sombra"), T.tono(TINTA, "Sombra")))
    T._sale(g, c); m.diffuse_color = T.lin_de(color); m["gama"] = f"{color}, {TINTA}"; return m


def barba(mat, semilla=9):
    """Mechones cortos que rompen la silueta de la barba: puntas hacia abajo y hacia fuera, con la central más larga."""
    rr = random.Random(semilla); M = Mechones(); r = rr.uniform; SIL = np.array([(107, 98, -92), (102, 114, -84), (91, 136, -68), (78, 153, -56), (59, 178, -38), (41, 199, -20), (27, 209, -10), (13, 216, -4), (0, 221, -2)], float)
    def tufo(p, d, l, an, gr=4.5): t = np.linspace(0, 1, 12); c = np.asarray(p) + np.outer(t, d) * l; w = an / 2 * np.minimum(paso(t, -.25, .3), (1 - np.clip((t - .35) / .65, 0, 1) ** 1.3) + .03); M.pon(c, np.tile(np.array([p[0] * .5, .25 * p[1] - 20, 60.0]), (12, 1)), w, w * gr / an * 2, .5, 10, paso(t, .72, 1.0))
    for s in (1, -1):
        for i, t in enumerate(np.linspace(.32, .97, 16)):
            p = catmull(SIL, t=[min(1, t + r(-.03, .03))])[0]; h = np.array([p[0] * .50, 70, 8 - .05 * p[2]]); d = h / np.linalg.norm(h); l = r(12, 20); p = p + d * r(-1, 2.5) - np.array([1.5, 1.5, 0]); tufo((p - d * l) * np.array([s, 1, 1]), d * np.array([s, 1, 1]), l, r(4, 8), 2.4)
    for s in (1, -1):   # patilla: baja por delante de la oreja, de la sien a la barba
        c = catmull([(106, -42, -80), (109, -14, -84), (110, 20, -82), (108, 56, -80), (104, 92, -73), (94, 122, -66)], 24) * np.array([s, 1, 1]); t = np.linspace(0, 1, 25); w = 4.5 * np.minimum(paso(t, -.12, .22), 1.02 - paso(t, .55, 1.0)); M.pon(c, np.tile(np.array([s * .72, 0, .69]), (25, 1)), w, np.minimum(4.5, w * .7), .5, 12, None)
    for x, l in ((-7, 22), (6, 20), (0, 30)): tufo((x, 194, 6), np.array([-x * .010, 1, .0]), l, 13, 3.5)
    o = M.hecho("Barba", mat); q = np.concatenate(M.v); o.shape_key_add(name="Base")
    for n, d in JAW.items(): k = o.shape_key_add(name=n); k.value = 0; k.data.foreach_set("co", mundo(mandibula(q, d)).astype(np.float32).ravel())
    return o


def material_barba(color=BARBA): m = bpy.data.materials.new("Barba"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); b = T.nodo_figura(g, color, **AJ_BARBA); r = g.ruido(g.vec(g.por(u, 5), g.por(v, 1.2), 0), 1); T._sale(g, g.mezcla(g.por(g.rampa(r, .45, .36), .6), b["Color"], T.tono(color, "Sombra"))); m.diffuse_color = T.lin_de(color); m["gama"] = color; return m


def construir(r=None):
    c = craneo(); mc = material_cara(); c.data.materials.append(mc); contorno = c.vertex_groups.new(name="Contorno de piel")
    for v in c.data.vertices:
        y = (OJO_Z - v.co.z) / U
        contorno.add([v.index], min(1., max(.04, (118 - y) / 33)), "REPLACE")
    T.linea(c, TINTA, .0011, 1, contorno.name)
    os_ = rasgos(c); p = pelo(material_pelo()); b = barba(material_barba()); os_.append(c); os_.append(b); ore = []
    pab = bpy.data.materials.new("Piel de la oreja")
    g = G(arbol=pab.node_tree)
    tono = T.nodo_figura(g, PIEL, **dict(AJ_PIEL, Sol=T.tono(PIEL, "Medio", 1.5), Umbral=.91,
                                        Suavidad=.16, Contacto=.75, Radio=.012, Fuerza_del_brillo=0.))
    sombra = g.n("ShaderNodeAttribute", attribute_name="concha").outputs["Fac"]
    T._sale(g, g.mezcla(g.rampa(sombra, .18, .72), tono["Color"], T.tono(PIEL, "Sombra")))
    pab["gama"] = PIEL
    for s in (1, -1):
        o, l = oreja(s)
        o.data.materials.append(pab)
        T.linea(o, TINTA, .0009, 1)
        ore += [o, *l]
    ore.append(sombra_pelo()); p.visible_shadow = False
    T.linea(p, TINTA, .00079, 1, "linea").thickness_vertex_group = .01; todo = [c, p, b, *[o for o in os_ if o not in (c, b)], *ore]
    if r:
        controlar(r, os_); M = r.matrix_world @ r.data.bones["cabeza"].matrix_local @ Matrix.Translation((0, r.data.bones["cabeza"].length, 0))
        for o in todo: o.parent = r; o.parent_type = "BONE"; o.parent_bone = "cabeza"; o.matrix_parent_inverse = M.inverted()
    return todo
