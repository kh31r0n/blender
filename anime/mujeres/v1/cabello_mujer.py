"""Pelo largo de las mujeres, en piezas sueltas: el casquete con la raya en medio y los barridos que pasan sobre la oreja, y la melena que cae por la espalda.

Medido en referencia/maria_pelo_cejas.jpeg, en píxeles de cara (ver rostro_mujer.py): x desde el eje, y hacia abajo desde el iris, z hacia quien mira. Cada mechón es una lista de puntos por
donde pasa; el lado derecho sale en espejo, con pequeñas diferencias. Para otro peinado, copia LARGO y cambia sus listas.

    Pelo      casquete, barridos, patillas y mechones del pecho: es lo que se ve también con el manto
    Melena    la espalda y los mechones de fuera: solo sin manto
    Pelo bajo el manto    lo que cae por delante de la oreja: solo con manto
"""
import math, random
import hojas as H
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import colores_mujer, rostro_mujer as RM, cuerpo_mujer as CM, acabado as A, tema_anime as T
from craneo import t_
from cabeza import curva, paso, campana, catmull
from tema_anime import G

# ---- casquete y fondo: una capa abierta por delante, como una capucha, cuyo borde es el nacimiento del pelo ----------------
ANCHO = t_((-207, 0), (-206, 16), (-201, 40), (-191, 63), (-178, 83), (-160, 106), (-145, 121), (-128, 134), (-105, 146), (-80, 151.5), (-40, 154), (0, 156), (40, 155), (90, 152), (140, 152), (190, 156), (240, 162), (300, 168), (360, 170), (430, 160), (520, 136), (600, 96))
CENTRO = t_((-207, -126), (-100, -126), (0, -132), (90, -168), (160, -186), (260, -210), (400, -250), (600, -300))
DELANTE = t_((-207, -126), (-206, -96), (-201, -58), (-191, -20), (-178, 6), (-165, 17), (-150, 20), (-128, 22), (-60, 32), (0, 30), (90, 0), (600, 0))
DETRAS = t_((-207, -126), (-206, -156), (-201, -182), (-191, -210), (-178, -234), (-155, -263), (-128, -284), (-90, -297), (-40, -303), (0, -306), (50, -309), (100, -315), (150, -330), (200, -348), (260, -368), (320, -384), (400, -396), (480, -400), (600, -396))
FORMA = t_((-207, 2.0), (0, 2.05), (120, 2.1), (240, 2.3), (600, 2.3))
FILO = [(-131, 0, 9), (-133.5, 14, 9), (-132, 32, 6), (-121, 47, 4), (-100, 59, 0), (-76, 72, -2), (-54, 90, -6), (-38, 104, -18), (-18, 122, -42), (-3, 128, -74), (7, 136, -108), (16, 146, -146), (28, 151, -180), (62, 149, -204), (120, 145, -204), (165, 128, -190), (205, 114, -178), (260, 120, -190), (330, 126, -222), (420, 118, -262), (520, 92, -300), (600, 50, -340)]   # (y, x, z)


def ajustar_filo(cab):
    """El nacimiento del pelo, sobre la piel de esta cabeza. cab: (puntos en píxeles de cara, caras)."""
    b = BVHTree.FromPolygons([Vector(q) for q in cab[0]], cab[1]); global FILO
    FILO = [(y, x, float(h.z) + 4.5) if x < 95 and y < 0 and (h := b.ray_cast(Vector((x, y, 300)), Vector((0, 0, -1)))[0]) else (y, x, z) for y, x, z in FILO]
    FILO = [(y, max(x, float(h.x) + 4.5), z) if -45 < y < 12 and (h := b.ray_cast(Vector((300, y, z)), Vector((-1, 0, 0)))[0]) else (y, x, z) for y, x, z in FILO]; return b   # de la ceja a la oreja, por el perfil


def seccion(y, av, n):
    """Punto de la capa a la altura y y a av de la espalda (0) al borde (1)."""
    w, c, de, at, fo = (curva(q, y) for q in (ANCHO, CENTRO, DELANTE, DETRAS, FORMA)); fy, fx, fz = catmull(np.array(FILO, float), 500).T; o = np.argsort(fy, kind="stable"); xe, ze = np.interp(y, fy[o], fx[o]), np.interp(y, fy[o], fz[o]); den = y >= FILO[0][0]; xe = np.where(den, xe, 0); ini = np.where(den, np.clip(np.arctan2(xe / np.maximum(w, 1), (ze - c) / np.maximum(de - c, 1)), 0, 2.4), 0)
    an = ini + (np.pi - ini) * (1 - av) ** .95; si, co = np.sin(an), np.cos(an); f = (np.abs(si) ** fo + np.abs(co) ** fo) ** (-1 / fo); X = w * f * si; Z = c + np.where(co > 0, de - c, c - at) * f * co; f0 = (np.abs(np.sin(ini)) ** fo + np.abs(np.cos(ini)) ** fo) ** (-1 / fo); X0, Z0 = w * f0 * np.sin(ini), c + np.where(np.cos(ini) > 0, de - c, c - at) * f0 * np.cos(ini); k = np.exp(-((1 - av) / .12) ** 1.6) * den; return X + (xe - X0) * k, Z + (ze - Z0) * k


def capa(y0, y1, nu, nv, sube=0.0, roto=None):
    """Trozo de la capa entre dos alturas. Devuelve puntos (nu, nv, 3) en píxeles."""
    v = np.linspace(-1, 1, nv); av = np.abs(v); t = np.linspace(0, 1, nu); ys = y0 + (y1 - y0) * (t ** 1.9 if y0 < -200 else t); Y = np.repeat(ys[:, None], nv, 1); Y = Y if roto is None else y0 + (roto(v) - y0)[None] * t[:, None]; X, Z = seccion(Y, np.broadcast_to(av, Y.shape), 2); X = X * np.where(v < 0, -1, 1); m = np.array([0, 0, -150.0]); P = np.stack([X, Y, Z], -1)
    # la raya: un surco en medio, de la frente a la coronilla
    P[..., 1] += 5 * np.exp(-(X / 9) ** 2) * paso(-Y, 118, 170) * paso(Z, -230, -150)
    if sube: d = P * [1, .35, 1] - m * [1, 0, 1]; P = P + d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6) * sube
    return P


def espalda(x, y): """Fondo (z) de la capa por detrás, a x píxeles del eje."""; w, c, at, n = (curva(q, y) for q in (ANCHO, CENTRO, DETRAS, FORMA)); return c + (at - c) * np.clip(1 - np.clip(np.abs(x) / w, 0, .985) ** n, 0, 1) ** (1 / n)


# ---- mechones ---------------------------------------------------------------------------------------------------------------
# nombre: puntos (x, y, z), medio ancho por tramo, grueso, hueso ("cabeza" o "cae")
DELANTEROS = {
    "barrido 1": ([(4, -158, 16), (26, -149, 20), (50, -123, 14), (76, -92, 2), (100, -60, -20), (120, -34, -56), (134, -15, -98), (147, 0, -140), (158, 20, -182), (160, 50, -212), (152, 86, -230)], (5, 15, 20, 21, 20, 19, 18, 17, 15, 11, .6), 8, "cabeza"),
    "barrido 2": ([(4, -186, -8), (38, -178, 4), (78, -142, -10), (110, -98, -46), (138, -58, -102), (157, -24, -164), (166, 14, -216), (164, 66, -246), (158, 120, -250)], (6, 18, 25, 26, 25, 23, 20, 14, .6), 8, "cabeza"),
    "barrido 3": ([(5, -199, -60), (48, -192, -56), (96, -161, -78), (133, -112, -120), (153, -58, -176), (164, 0, -226), (170, 66, -262), (168, 140, -274)], (7, 18, 24, 26, 26, 24, 17, .6), 6, "cabeza"),
    "patilla": ([(112, -24, -92), (120, 6, -104), (120, 36, -100), (114, 70, -88), (117, 108, -96), (120, 146, -110), (112, 186, -104), (104, 222, -90), (112, 258, -100)], (8, 14, 13, 10.5, 9.5, 9, 7.5, 5, .4), 5, "cabeza"),
    "pecho 1": ([(150, -8, -178), (150, 44, -196), (145, 98, -188), (138, 168, -172), (128, 232, -140), (120, 290, -96), (113, 345, -58), (121, 398, -44), (112, 446, -30), (124, 492, -34)], (10, 18, 23, 26, 27, 25, 21, 16, 10, .4), 9, "cae"),
    "pecho 2": ([(136, 120, -170), (128, 200, -156), (116, 270, -112), (102, 330, -66), (100, 376, -44), (110, 412, -34), (134, 430, -36)], (8, 13, 15, 14, 11, 7, .4), 7, "cae"),
}
SUELTOS = {
    "lado 0": ([(112, -120, -132), (150, -58, -176), (168, 14, -212), (172, 84, -226), (174, 150, -236), (190, 216, -244), (212, 280, -248), (214, 344, -254), (196, 398, -262), (202, 446, -268), (230, 470, -276)], (3, 20, 30, 34, 34, 34, 32, 27, 19, 11, .4), 10, "cae"),
    "hombro": ([(150, 30, -198), (164, 104, -206), (184, 170, -200), (208, 220, -180), (224, 256, -146), (216, 292, -112), (222, 322, -92), (240, 338, -84)], (8, 18, 23, 24, 21, 16, 9, .4), 9, "cae"),
    "lado 1": ([(152, 20, -206), (158, 100, -232), (168, 190, -256), (184, 270, -280), (197, 336, -290), (190, 396, -286), (180, 446, -282), (192, 484, -286), (220, 492, -294)], (14, 26, 30, 29, 25, 20, 15, 9, .4), 9, "cae"),
    "lado 2": ([(150, 40, -226), (168, 104, -246), (188, 166, -262), (194, 212, -270), (182, 256, -276), (160, 296, -280)], (3, 7, 8.5, 8, 6, .4), 4.5, "cae"),
    "lado 3": ([(172, 232, -308), (200, 276, -326), (215, 322, -336), (210, 366, -336), (196, 398, -330), (182, 420, -326)], (3, 7.5, 9, 8.5, 6, .4), 5, "cae"),
    "lado 4": ([(150, 130, -262), (158, 220, -286), (170, 310, -306), (166, 392, -314), (158, 452, -314), (164, 510, -316), (146, 552, -318)], (12, 26, 28, 25, 19, 12, .4), 9, "cae"),
}
# caída de la espalda: (x arriba, x a media altura, punta (x, y), medio ancho, fase, y de arranque)
CAIDA = [(0, 6, (-22, 642), 34, .2, -40), (30, 44, (32, 604), 32, 1.5, 10), (-32, -42, (-52, 606), 32, 4.6, 0), (62, 84, (92, 592), 34, .6, -30), (-64, -86, (-100, 594), 34, 3.6, -20), (94, 124, (134, 556), 34, 2.2, 0), (-96, -126, (-140, 552), 34, 5.4, 10), (14, 24, (6, 560), 24, 3.0, 120), (-18, -20, (-34, 552), 24, 1.0, 140), (48, 66, (66, 566), 24, 4.4, 90), (-50, -66, (-76, 566), 24, 2.2, 110), (112, 146, (160, 520), 28, 4.0, 60), (-114, -148, (-164, 518), 28, 1.0, 70)]
# con el manto puesto, el pelo cae por delante de la oreja: tapa el hueco entre la mejilla y la capucha
CUBIERTOS = {
    "bajo el manto 1": ([(54, -122, 12), (84, -74, -26), (108, -30, -74), (122, 24, -104), (120, 82, -108), (128, 140, -106), (124, 198, -92), (112, 256, -68), (114, 306, -48), (124, 346, -38), (114, 384, -30)], (4, 18, 24, 25, 24, 24, 22, 19, 14, 8, .4), 8, "cae"),
    "bajo el manto 2": ([(128, -40, -110), (138, 30, -136), (134, 96, -140), (140, 160, -138), (138, 222, -122), (126, 280, -92), (132, 330, -66), (146, 366, -54)], (6, 20, 24, 24, 23, 18, 10, .4), 7, "cae"),
}
LARGO = dict(delanteros=DELANTEROS, sueltos=SUELTOS, cubiertos=CUBIERTOS, caida=CAIDA)


class Haz:
    """Reúne piezas de pelo en una malla: puntos, caras, UV (a lo ancho, a lo largo), tono propio, línea y pesos."""
    def __init__(s): s.v, s.f, s.uv, s.t, s.l, s.w, s.n = [], [], [], [], [], [], 0
    def rejilla(s, P, tono, cierra, linea, cae, borde=False):
        nu, nv = P.shape[:2]; m = nv if cierra else nv - 1; i = s.n + np.arange(nu * nv).reshape(nu, nv); s.f += [(int(i[a, b]), int(i[a, (b + 1) % nv]), int(i[a + 1, (b + 1) % nv]), int(i[a + 1, b])) for a in range(nu - 1) for b in range(m)]
        if cierra: s.f += [tuple(int(q) for q in i[0][::-1]), tuple(int(q) for q in i[-1])]
        a = 2 * np.pi * np.arange(nv) / nv; u = .5 + .5 * np.cos(a) if cierra else np.full(nv, .6); s.uv.append(np.stack(np.meshgrid(u, np.linspace(0, 1 if cierra else .3, nu)), -1).reshape(-1, 2)); s.v.append(P.reshape(-1, 3)); s.t.append(np.broadcast_to(tono, (nu, nv)).ravel()); s.l.append(np.broadcast_to(np.asarray(linea, float).reshape(-1, 1) if np.ndim(linea) == 1 else linea, (nu, nv)).ravel()); s.w.append(np.full(nu * nv, cae, float)); s.n += nu * nv
    def objeto(s, nombre, mat, tinta, grosor):
        Q = np.concatenate(s.v); me = bpy.data.meshes.new(nombre); me.from_pydata(RM.a_mundo(Q).tolist(), [], s.f); me.polygons.foreach_set("use_smooth", [True] * len(s.f)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); uv = np.concatenate(s.uv); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); me.uv_layers.new(name="UV").data.foreach_set("uv", uv[li].astype(np.float32).ravel())
        for n, a in dict(tono=np.concatenate(s.t), alto=Q[:, 1], giro=np.arctan2(Q[:, 0], Q[:, 2] + 150) * 150, largo=uv[:, 1]).items(): me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32))
        me.materials.append(mat); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); W = pesos(Q, np.concatenate(s.w)); CM.dar_pesos(o, np.stack(list(W.values()), 1), list(W)); g = o.vertex_groups.new(name="Contorno"); l = np.concatenate(s.l)
        for i, k in enumerate(l): g.add([i], float(np.clip(k, 0, 1)), "REPLACE")
        T.linea(o, tinta, grosor, 1, "Contorno").thickness_vertex_group = 0; o.visible_shadow = False; return o


def pesos(Q, cae):
    """Arriba manda la cabeza; hacia los hombros, el cuello y el pecho. cae = 0: todo con la cabeza."""
    y = Q[:, 1]; pe = paso(y, 175, 330) * cae; cu = paso(y, 70, 190) * cae * (1 - pe); return {"cabeza": 1 - pe - cu, "cuello": cu, "pecho": pe}


def lente(C, N, w, g, sec=14):
    """Secciones de lente a lo largo de C: medio ancho w, abombado g hacia N."""
    d = np.gradient(C, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); N = N - d * (N * d).sum(1, keepdims=True); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); la = np.cross(d, N); a = 2 * np.pi * np.arange(sec) / sec; c, e = np.cos(a), np.sin(a); return C[:, None] + la[:, None] * (w[:, None] * c)[..., None] + N[:, None] * (g[:, None] * np.where(e > 0, e, .45 * e))[..., None]


def asentar(C, N, w, g, bvs, m):
    """El mechón descansa sobre la ropa: donde queda dentro o demasiado cerca de una prenda, sale por la normal de su tela. Cada prenda va en su propio árbol: con uno solo, la piel de debajo taparía a la túnica."""
    if not bvs: return C
    for _ in range(5):
        D = np.zeros_like(C)
        for i, p in enumerate(C):
            q = Vector(p); mg = m + .55 * g[i]
            for bv in bvs:
                h, n, _i, d = bv.find_nearest(q, 100)
                if h is None: continue
                k = (q - h).dot(n)
                if k < mg and (d < mg or abs(k) > .8 * d) and mg - k > np.linalg.norm(D[i]): D[i] = np.array(n) * (mg - k)
        for _k in range(3): D = np.pad(D, ((1, 1), (0, 0)), mode="edge"); D = (D[:-2] + 2 * D[1:-1] + D[2:]) / 4
        C = C + D
    return C


def alisa(P, n):
    for _ in range(n): q = np.pad(P, ((1, 1), (0, 0)), mode="edge"); q = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; q[0], q[-1] = P[0], P[-1]; P = q
    return P


def mechon(H_, pts, anchos, grueso, cae, s, r, bv=None, tono=.5, n=44, tinta=None, bc=None):
    P = np.array(pts, float); P[1:, :] += np.array([[r(-2.5, 2.5), r(-4, 4), 0] for _ in P[1:]]); C = catmull(P, n - 1); t = np.linspace(0, 1, n); w = np.interp(t, np.linspace(0, 1, len(anchos)), anchos); w = np.convolve(np.r_[w[0], w, w[-1]], [.25, .5, .25], "valid"); w[-1] = max(anchos[-1], .3); g = np.minimum(grueso, .55 * w + .2)
    N = C - np.stack([0 * t, np.minimum(C[:, 1], 40), np.where(C[:, 1] < 60, -130, -165.0)], 1); N[:, 1] *= .5; N /= np.linalg.norm(N, axis=1, keepdims=True); 
    if bc: C = asentar(C, N, w, 0 * g, [bc], 1.0); N = alisa(np.array([np.array(bc.find_nearest(Vector(p))[1]) for p in C]), 14); C = alisa(C, 4); g = g * (.12 + .88 * paso(t, .02, .30)); C = C - N * (3.2 * (1 - paso(t, 0, .22)))[:, None]   # nace hundido en la raya
    elif cae == "cae":
        C = asentar(C, N, w, g, bv, 3.0)
        if bv: q = [min((b.find_nearest(Vector(p)) for b in bv), key=lambda h: h[3] if h[0] is not None else 1e9) for p in C]; M = np.array([np.array(h[1]) if h[0] is not None and h[3] < 40 else n for h, n in zip(q, N)]); N = alisa(N + (M - N) * paso(C[:, 1], 200, 280)[:, None], 10)   # sobre la ropa, de plano
    q = np.array([s, 1, 1]); H_.rejilla(lente(C * q, N * q, w, g), tono, True, np.clip(w / max(w.max(), 1e-6) * 1.8, .10, 1) * (paso(t, 0, .10) if tinta is None else tinta), float(cae == "cae"))


def largo(color, tinta="Tinta oscura", ropa=None, cab=None, peinado=LARGO, semilla=5):
    """Los dos objetos del pelo. ropa: [(puntos en el mundo, caras)] de cada prenda sobre la que cae; cab: la cabeza, para el nacimiento del pelo."""
    rr = random.Random(semilla); r = rr.uniform; bv = [BVHTree.FromPolygons([Vector(q) for q in RM.a_cara(V)], [f[::-1] for f in F]) for V, F in ropa or []]   # al pasar a píxeles de cara, la orientación se invierte
    m = material("Pelo", color); den = material("Pelo de dentro", color, dentro=True); sal = {}
    # lo que se ve siempre
    pi = ajustar_filo(cab) if cab else None; fuera = lambda pts: [(max(x, float(h.x) + 3) if pi and y < 150 and (h := pi.ray_cast(Vector((300, y, z)), Vector((-1, 0, 0)))[0]) else x, y, z) for x, y, z in pts]   # la patilla, por fuera de la mejilla
    A_ = Haz(); P = capa(-206.8, 236, 116, 97); nu, nv = P.shape[:2]; f = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1) if P[i, j, 1] < 90]; V = P.reshape(-1, 3); c = np.array([V[list(q)].mean(0) for q in f]); q = np.array(f); k = (np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 2]] - V[q[:, 1]]) * (c - [0, -40, -130])).sum(); bc = BVHTree.FromPolygons([Vector(p) for p in V], f if k > 0 else [x[::-1] for x in f])
    av = np.abs(np.linspace(-1, 1, nv)); li = np.where(P[..., 1] < 20, paso(1 - av, 0, .02)[None] * 0 + 1, 0) * (P[..., 1] < 10); A_.rejilla(P, .5, False, li, 1.0)
    for s in (1, -1):
        for n, (pts, w, g, c) in peinado["delanteros"].items(): mechon(A_, fuera(pts) if n == "patilla" else pts, w, g, c, s, r, bv, r(.35, .65), bc=bc if n[:7] == "barrido" else None)
    o = A_.objeto("Pelo", m, tinta, .0014); o.data.materials.append(den); sal["Pelo"] = o; interior(o, len(P.reshape(-1, 3)))
    # la melena
    B_ = Haz(); f = random.Random(semilla + 1); dientes = lambda v: 452 + 34 * np.sin(v * 17 + 1) + 40 * (1 - np.abs(v)) ** 2; P = capa(214, 470, 40, 97, -3, dientes) * [.64, 1, 1]; B_.rejilla(asienta_capa(P, bv, 4), .1, False, np.zeros((40, 97)), 1.0)
    for s in (1, -1):
        for n, (pts, w, g, c) in peinado["sueltos"].items(): mechon(B_, pts, w, g, c, s, r, bv, r(.35, .65))
    for i, (x0, x1, (xt, yt), w, fa, y0) in enumerate(peinado["caida"]):
        t = np.linspace(0, 1, 60); y = y0 + (yt - y0) * t; x = np.where(y < 300, x0 + (x1 - x0) * paso(y, y0, 300), x1 + (xt - x1) * paso(y, 300, yt)); on = 16 * paso(y, 40, 240) * np.sin(2 * np.pi * (y - 60) / 215 + fa); x = x + on * (1 - .5 * paso(t, .9, 1)) + (1 if xt > 0 else -1) * 20 * paso(t, .84, 1) ** 2; z = espalda(x, y); hun = 9 * (1 - paso(t, .02, .34)); C = np.stack([x, y, z + hun - (2.5 + (i % 3) * 2.2)], 1); wi = w * np.minimum(.30 + .70 * paso(t, 0, .4), (1 - np.clip((t - .60) / .40, 0, 1) ** 1.5) + .01); g = np.minimum(8, .5 * wi + .2); N = np.stack([x * .8, 0 * x, z + 170], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); C = asentar(C, N, wi, g, bv, 4.0 + (i % 3) * 1.5); B_.rejilla(lente(C, N, wi, g, 16), r(.3, .7), True, np.clip(wi / w * 1.8, .1, 1) * paso(t, .10, .30), 1.0)
    sal["Melena"] = B_.objeto("Melena", m, tinta, .0014); sal["Melena"].data.materials.append(den); interior(sal["Melena"], 40 * 97)
    if peinado.get("cubiertos"):
        C_ = Haz()
        for s in (1, -1):
            for n, (pts, w, g, c) in peinado["cubiertos"].items(): mechon(C_, pts, w, g, c, s, r, bv, r(.35, .65))
        sal["Pelo bajo el manto"] = C_.objeto("Pelo bajo el manto", m, tinta, .0014)
    return sal


def asienta_capa(P, bv, m):
    if not bv: return P
    P = P.copy(); nu, nv = P.shape[:2]; D = np.zeros((nu, nv))
    for i in range(nu):
        for j in range(nv):
            d = Vector((P[i, j, 0], 0, P[i, j, 2] + 165)); L = d.length; d.normalize(); o = Vector((0, P[i, j, 1], -165))
            for b in bv[:1]:   # solo la túnica: las mangas quedan a los lados
                h = b.ray_cast(o + d * 420, -d, 420)[0]
                if h is not None: D[i, j] = max(D[i, j], (h - o).length + m - L)
    for _ in range(6): q = np.pad(D, 1, mode="edge"); D = np.maximum(D, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4)
    d = np.stack([P[..., 0], 0 * P[..., 0], P[..., 2] + 165], -1); return P + d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6) * D[..., None]


def bajo_manto(o, V, F, r=None, m=7.0):
    """Recoge el pelo por dentro de la capucha. V, F: el manto en la postura de la lámina. Con r (el esqueleto), en una forma «Bajo el manto» que sigue al control «manto»; sin él, en la propia malla."""
    b = BVHTree.FromPolygons([Vector(q) for q in RM.a_cara(V)], F); na, ny = 240, 130; an = np.linspace(-np.pi, np.pi, na, endpoint=False); ys = np.linspace(-190, 340, ny); L = np.full((ny, na), 1e3); eje = -130.0
    for i, y in enumerate(ys):
        for j, a in enumerate(an): h = b.ray_cast(Vector((0, y, eje)), Vector((math.sin(a), 0, math.cos(a))), 600); L[i, j] = h[3] if h[0] is not None else 1e3
    dy, da = .9 * (ys[1] - ys[0]), .9 * 150 * (an[1] - an[0])   # por delante de la orilla el límite se abre poco a poco: el pelo entra en la capucha sin escalón
    for _ in range(40): L = np.minimum.reduce([L, np.pad(L, ((1, 0), (0, 0)), mode="edge")[:-1] + dy, np.pad(L, ((0, 1), (0, 0)), mode="edge")[1:] + dy, np.roll(L, 1, 1) + da, np.roll(L, -1, 1) + da])
    for _ in range(4): q = np.pad(L, ((1, 1), (0, 0)), mode="edge"); L = np.minimum(L, (q[:-2] + q[2:] + np.roll(L, 1, 1) + np.roll(L, -1, 1)) / 4)
    P = np.array([v.co for v in o.data.vertices]); Q = RM.a_cara(P); x, y, z = Q[:, 0], Q[:, 1], Q[:, 2] - eje; ra = np.hypot(x, z); fj = (np.arctan2(x, z) + np.pi) / (2 * np.pi) * na; fi = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, ny - 1.001); i, j = fi.astype(int), np.floor(fj).astype(int); u, w = fi - i, fj - j; j0, j1 = j % na, (j + 1) % na
    lim = (L[i, j0] * (1 - w) + L[i, j1] * w) * (1 - u) + (L[i + 1, j0] * (1 - w) + L[i + 1, j1] * w) * u - m; k = np.where(ra > lim * .86, lim * (.86 + .14 * np.tanh((ra / np.maximum(lim, 1) - .86) / .14)), ra); k = ra + (k - ra) * paso(y, -188, -160) * (1 - paso(y, 250, 330)) * (lim < 500); f = k / np.maximum(ra, 1e-6); N = RM.a_mundo(np.stack([x * f, y, z * f + eje], 1))
    if r is None: o.data.vertices.foreach_set("co", N.astype(np.float32).ravel()); o.data.update(); return
    o.shape_key_add(name="Basis"); s = o.shape_key_add(name="Bajo el manto"); s.data.foreach_set("co", N.astype(np.float32).ravel()); d = s.driver_add("value").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "manto"; v.targets[0].id = r; v.targets[0].data_path = 'pose.bones["raiz"]["manto"]'; d.expression = "manto"


def interior(o, n):
    """La cara de dentro de la capa va del tono más oscuro: es el pelo que se ve por detrás del cuello."""
    m = o.modifiers.new("Interior", "SOLIDIFY"); m.thickness = .0012; m.offset = -1; m.material_offset = len(o.data.materials) - 1; m.material_offset_rim = 0; g = o.vertex_groups.new(name="Capa"); g.add(list(range(n)), 1.0, "REPLACE"); m.vertex_group = "Capa"; m.thickness_vertex_group = .02; o.modifiers.move(len(o.modifiers) - 1, 0)


def curva_nodo(g, x, pts):
    """Función a tramos de un valor, en nodos."""
    sal = pts[0][1]
    for (a, u), (b, v) in zip(pts, pts[1:]): sal = g.suma(sal, g.por(g.rampa(x, a, b), v - u))
    return sal


def material(nombre, color, dentro=False):
    """Pelo a tinta: un tono liso, sombra a un lado de cada mechón y hacia la punta, y dos bandas de brillo en picos."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); m["gama"] = color; m.diffuse_color = T.lin_de(color)
    if dentro: T._sale(g, T.tono(color, "Sombra")); return m
    at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]; u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0]); y, a, k = at("alto"), at("giro"), at("tono"); f = g.ruido(g.vec(g.por(y, .0055), g.por(k, 40), 2), 1); h = g.ruido(g.vec(g.por(a, .10), g.por(y, .006), k), 1)
    med, som, cla = T.tono(color, "Medio"), T.tono(color, "Sombra"), T.tono(color, "Claro"); c = T.tono(color, "Sol")
    lado = g.suma(u, g.suma(g.por(g.resta(f, .5), .55), g.por(g.rampa(v, .40, 1.0), -.16))); es = g.por(g.rampa(lado, .185, .165), g.rampa(y, 30, 90)); punta = g.por(g.rampa(g.suma(v, g.por(g.resta(u, .5), .16)), .90, .92), g.rampa(y, 200, 260)); c = g.mezcla(g.m("MAXIMUM", es, punta), c, med)
    hb = g.ruido(g.vec(g.por(g.resta(g.m("ABSOLUTE", a), g.por(y, .42)), .085), g.por(y, .004), k), 1)   # los brillos siguen la caída del mechón
    def banda(y0, al, um): p = g.rampa(hb, um, um + .30); q = g.ruido(g.vec(g.por(a, .021), 0, y0), 1); return g.por(g.rampa(g.resta(g.por(p, al), g.m("ABSOLUTE", g.resta(y, y0))), 1.5, 3.0), g.rampa(q, .47, .50))   # picos en grupos, no una tira
    c = g.mezcla(g.m("MAXIMUM", banda(-96, 32, .44), g.por(banda(285, 46, .45), g.rampa(u, .30, .36))), c, cla); r = lambda pts: curva_nodo(g, y, pts); di = g.suma(g.resta(math.pi * 150, g.m("ABSOLUTE", a)), g.por(g.resta(g.ruido(g.vec(g.por(y, .03), g.rampa(a, -1, 1), 7), 1), .5), 9)); pico = g.por(g.rampa(g.resta(r(((-24, 40), (30, 39), (90, 27), (150, 15), (210, 7), (262, 0), (300, -9))), di), 0, 1.5), g.rampa(g.resta(di, r(((-24, 39), (20, 28), (60, 13), (92, 0), (300, -9)))), 0, 1.5)); c = g.mezcla(pico, c, som)   # el pico oscuro del centro de la espalda, donde se separa el pelo
    c = g.mezcla(g.rampa(k, .16, .11), c, med); c = g.mezcla(g.rampa(k, .06, .02), c, som); T._sale(g, c); return m
