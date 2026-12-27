"""Ropa de Jesús: túnica de lino, manto sobre el hombro izquierdo, cíngulo de cuerda y líneas de tinta de los pliegues.

    blender -b construido/cuerpo_v3.blend --factory-startup -P ropa.py -- --salida construido/ropa_v3.npz

Se modela con el cuerpo en la pose «Con el manto» y sobre los píxeles de la imagen de cuerpo entero (referencia/jesus_cuerpo.jpg): px(x, y, p) pasa un
punto del dibujo, con p metros hacia quien mira, al mundo. jesus.py deshace la pose con los pesos y guarda la ropa en reposo.
"""
import math, os, random, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI] if AQUI not in sys.path else []
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import poses
from cabeza import catmull, paso, campana

MM, EJE, SUELO = .00166, 433, 1088   # metros por píxel de la imagen en el plano y = 0, eje del cuerpo y suelo
DC, ZC = 5.8, 1.55   # cámara del dibujo: distancia y altura, sacadas de las suelas de las sandalias
POSE = "Con el manto"
GROSOR_TUNICA, GROSOR_MANTO = .0030, .0042


def px(x, y, p=0.0):
    """Punto del dibujo que está p metros por delante del plano del cuerpo."""
    k = 1 - p / DC; return np.array([(x - EJE) * MM * k, -p, ZC + ((SUELO - y) * MM - ZC) * k])


def ver(P): k = 1 + P[:, 1] / DC; return np.stack([P[:, 0] / k / MM + EJE, SUELO - (ZC + (P[:, 2] - ZC) / k) / MM], 1)   # del mundo al píxel


def rayo(bvh, x, y, s=-1):
    """Primer punto de la superficie en ese píxel, visto por delante (s = -1) o por detrás (s = 1)."""
    a, b = px(x, y, .8), px(x, y, -.8); a, b = (a, b) if s < 0 else (b, a); return bvh.ray_cast(Vector(a), Vector(b - a).normalized())[:2]


# ---- herramientas de malla --------------------------------------------------------------------------------------
def aplica(o): me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); v = o.data; o.data = me; bpy.data.meshes.remove(v); return o


def anillos(bm, an, n=96, pliegue=None):
    """Cuerpo cerrado por secciones (centro, eje u, eje v, ru, rv). pliegue(i, ángulo) multiplica el radio."""
    fil = []
    for i, (c, u, v, a, b) in enumerate(an):
        k = [1 + (pliegue(c[2], 2 * math.pi * j / n) if pliegue else 0) for j in range(n)]; fil.append([bm.verts.new(Vector(c) + Vector(u) * (a * k[j] * math.cos(2 * math.pi * j / n)) + Vector(v) * (b * k[j] * math.sin(2 * math.pi * j / n))) for j in range(n)])
    for p, q in zip(fil, fil[1:]):
        for j in range(n): bm.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j]))
    bm.faces.new(fil[0][::-1]); bm.faces.new(fil[-1])


def cortar(o, campo):
    """Quita la zona donde campo(v) > 0 con un borde limpio: parte las aristas justo donde el campo vale 0."""
    bm = bmesh.new(); bm.from_mesh(o.data); f = {v: campo(v.co) for v in bm.verts}
    for v in f:
        if abs(f[v]) < 1e-5: f[v] = -1e-5
    nuevos = set()
    for e in [e for e in bm.edges if f[e.verts[0]] * f[e.verts[1]] < 0]:
        a, b = e.verts; t = f[a] / (f[a] - f[b]); _, n = bmesh.utils.edge_split(e, a, min(.98, max(.02, t))); f[n] = 0.0; nuevos.add(n)
    for c in list(bm.faces):
        q = [v for v in c.verts if v in nuevos]
        if len(q) == 2 and not bm.edges.get(q):
            try: bmesh.utils.face_split(c, *q)
            except ValueError: pass
        elif len(q) == 4:
            i = list(c.verts); k = sorted(i.index(v) for v in q); bmesh.utils.face_split(c, i[k[0]], i[k[1]]) if not bm.edges.get((i[k[0]], i[k[1]])) else None
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if f.get(v, 0) > 0], context="VERTS"); bmesh.ops.dissolve_degenerate(bm, dist=.0007, edges=bm.edges); vis = set(); islas = []
    for v in bm.verts:
        if v in vis: continue
        pila = [v]; vis.add(v); isla = []
        while pila:
            q = pila.pop(); isla.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in vis: vis.add(w); pila.append(w)
        islas.append(isla)
    islas.sort(key=len, reverse=True); [bmesh.ops.delete(bm, geom=i, context="VERTS") for i in islas[1:] if len(i) < .2 * len(islas[0])]; bm.to_mesh(o.data); bm.free(); return o


def datos(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float), [tuple(p.vertices) for p in o.data.polygons]


class Vecinos:
    """Media de los vecinos de cada vértice, rápida, para suavizar posiciones, pesos y campos."""
    def __init__(s, n, F): e = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])})); d = np.concatenate([e, e[:, ::-1]]); d = d[np.argsort(d[:, 0], kind="stable")]; s.src = d[:, 1]; s.ini = np.searchsorted(d[:, 0], np.arange(n)); s.gr = np.bincount(d[:, 0], minlength=n); s.n = n; s.e = e
    def media(s, X): Y = X.reshape(s.n, -1); r = np.add.reduceat(Y[s.src], np.minimum(s.ini, len(s.src) - 1), axis=0) / np.maximum(s.gr, 1)[:, None]; return np.where(s.gr[:, None] > 0, r, Y).reshape(X.shape)
    def suave(s, X, n, k=.5, fijo=None):
        for _ in range(n): Y = X + k * (s.media(X) - X); X = Y if fijo is None else np.where(fijo.reshape(-1, *[1] * (X.ndim - 1)), X, Y)
        return X


def aristas_borde(F):
    q = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): k = (min(a, b), max(a, b)); q[k] = q.get(k, 0) + 1
    return [k for k, c in q.items() if c == 1]


def bordes(F): return {v for k in aristas_borde(F) for v in k}


def normales(P, F):
    N = np.zeros_like(P); q = np.array([f if len(f) == 4 else (*f[:3], f[2]) for f in F if len(f) in (3, 4)]); n = np.cross(P[q[:, 2]] - P[q[:, 0]], P[q[:, 3]] - P[q[:, 1]]); t = q[:, 2] == q[:, 3]; n[t] = np.cross(P[q[t, 1]] - P[q[t, 0]], P[q[t, 2]] - P[q[t, 0]])
    for i in range(4): np.add.at(N, q[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def alisar_picos(P, F, V, pasadas=6):
    """Quita los picos sueltos: puntos cuya normal se aparta más de 60° de la de su zona. No toca los bordes ni el resto de la malla."""
    bo = np.zeros(len(P), bool); bo[list(bordes(F))] = True; libre = V.suave(bo.astype(float), 8) < .05
    for _ in range(pasadas):
        N = normales(P, F); M = V.suave(N, 25); M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9); m = ((N * M).sum(1) < .5) & libre
        if not m.any(): break
        w = np.clip(V.suave(m.astype(float), 10) * 12, 0, 1)[:, None] * ~bo[:, None]; P = P + w * (V.suave(P, 14, .5, bo) - P)
    return P


def separar(P, V, F, d, pasadas=3, hondo=.05, dire=None, canto=True):
    """Saca los puntos que tocan o atraviesan la superficie (V, F): quedan al menos a «d» por fuera. Con canto=False no empuja lo que cae más allá de una orilla, como el pelo dentro del escote."""
    b = BVHTree.FromPolygons([Vector(v) for v in V], F); P = P.copy()
    for _ in range(pasadas):
        for i, p in enumerate(P):
            q, n, _, l = b.find_nearest(Vector(p), .06)
            if q is not None:
                s = (Vector(p) - q).dot(n)
                if not canto and l > .002 and abs(s) < .7 * l: continue
                if s < d and (s > 0 or l < hondo): P[i] = p + np.array(n) * (d - s)
    return P


def onda(t): t = np.mod(t, 1.0); return np.sin(np.pi * t ** .72) ** .75   # pliegue de cuchillo: valle afilado en t = 0, lomo redondo


# ---- pliegues dibujados -----------------------------------------------------------------------------------------
# puntos en píxeles de la imagen, ancho de la sombra (px, + a la derecha de la línea, - a la izquierda), hondura (mm) y grosor de la línea (px; 0 = solo sombra)
PLIEGUES = [([(328, 300), (325, 335), (331, 385), (334, 425), (328, 455)], -16, 7, 2.0), ([(314, 317), (319, 345), (329, 372), (334, 392)], 9, 5, 1.6), ([(308, 362), (313, 398), (326, 432)], 9, 5, 1.5), ([(294, 430), (305, 456), (322, 474)], 10, 5, 1.7), ([(301, 460), (313, 500), (318, 540), (316, 575)], 14, 4, 0),
            ([(296, 365), (297, 395)], 5, 2, 1.0), ([(283, 420), (282, 440)], 5, 2, 1.0), ([(345, 456), (357, 462), (366, 474), (377, 481)], 7, 4, 1.8), ([(371, 480), (384, 476), (398, 471)], -6, 3, 1.7), ([(431, 417), (420, 436), (406, 452), (397, 459)], 9, 4, 1.3), ([(355, 382), (362, 415), (380, 446), (398, 460)], 12, 4, 0), ([(396, 355), (402, 390), (418, 418)], 12, 4, 0), ([(341, 372), (344, 410), (340, 446)], 9, 3, 0),
            ([(388, 262), (396, 288), (404, 316)], 7, 2, 0), ([(465, 268), (456, 285), (448, 304)], -8, 2, 1.0), ([(368, 262), (362, 285)], 8, 2, 0), ([(340, 505), (337, 530)], 7, 3, 1.0), ([(352, 505), (356, 530)], 7, 3, 0),
            ([(370, 700), (374, 755), (381, 815), (388, 880)], -11, 6, 1.8), ([(420, 640), (418, 720), (412, 800), (414, 890)], -14, 6, 1.6), ([(327, 745), (326, 800), (320, 880)], 10, 5, 1.6), ([(395, 700), (400, 760), (411, 830)], 14, 5, 0), ([(350, 760), (352, 860), (346, 960)], 9, 4, 0), ([(452, 850), (456, 920), (452, 1000)], 16, 5, 0), ([(500, 860), (508, 930), (520, 1000)], 13, 5, 1.2), ([(541, 850), (549, 920), (556, 990)], 14, 5, 1.4), ([(541, 560), (548, 680), (558, 800)], 9, 3, 1.0)]
DETRAS = [([(x + dx * 0, 500), (x + dx * .4, 640), (x + dx * .8, 820), (x + dx, 985)], 12, 6, l) for x, dx, l in ((370, -26, 1.5), (395, -14, 0), (418, -6, 1.6), (446, 6, 0), (470, 14, 1.5), (498, 26, 1.3))]


def marcar(P, N, lista, lado):
    """Hunde la tela a lo largo de cada pliegue dibujado y devuelve la sombra de su lado como distancia (0,5 = borde). lado: +1 delante, -1 detrás."""
    Q = ver(P); hu, so = np.zeros(len(P)), np.zeros(len(P)); cara = paso(-N[:, 1] * lado, -.15, .15)
    for pts, an, ho, _ in lista:
        C = catmull(pts, 16); me = np.full(len(P), 1e9); t_, sg = np.zeros(len(P)), np.zeros(len(P)); cerca = np.nonzero(((Q > C.min(0) - 40) & (Q < C.max(0) + 40)).all(1) & (cara > 0))[0]
        if not len(cerca): continue
        q0 = Q[cerca]
        for i, (a, b) in enumerate(zip(C, C[1:])): d = b - a; L = np.hypot(*d); t = np.clip(((q0 - a) @ d) / L ** 2, 0, 1); r = q0 - a - t[:, None] * d; q = np.hypot(*r.T); g = q < me[cerca]; k = cerca[g]; me[k] = q[g]; t_[k] = (i + t[g]) / (len(C) - 1); sg[k] = np.sign(d[0] * r[g, 1] - d[1] * r[g, 0])
        w = np.sin(np.pi * np.clip(t_, .015, .985)) ** .6; hu = np.maximum(hu, ho * .001 * w * np.exp(-(me / (abs(an) * .55)) ** 2) * cara); s_ = -sg * np.sign(an) * (1 if C[-1, 1] > C[0, 1] else -1) * me; s_ = np.where(me > 1e8, -1e9, s_); so = np.maximum(so, np.clip(.5 + np.minimum(s_, abs(an) * w - np.abs(s_)) / 9, 0, 1) * cara)
    return hu, so


def tinta_en(bvh, lista, s=-1, sal=.0016, forma="fino"):
    """Cintas de tinta sobre la superficie, siguiendo las líneas del dibujo."""
    out = []
    for pts, _, _, g in lista:
        if not g: continue
        C, Nn = [], []
        largo = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        for x, y in catmull(pts, max(18, int(largo / 2))):
            q, n = rayo(bvh, x, y, s)
            if q is not None and (not C or (q - C[-1]).length < .05): C.append(q); Nn.append(n)
        if len(C) > 6:
            C, Nn = np.array(C), np.array(Nn)
            for _ in range(3): C[1:-1], Nn[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4, (Nn[:-2] + 2 * Nn[1:-1] + Nn[2:]) / 4
            out.append(tira_tinta(C, Nn / np.linalg.norm(Nn, axis=1, keepdims=True), g * MM, forma, sal))
    return out


def tira_tinta(C, N, g, forma="fino", sal=.0016):
    """Cinta de tinta por los puntos C (n, 3) con normales N y grosor g en metros: (vértices, caras)."""
    n = len(C); t = np.linspace(0, 1, n); w = {"fino": np.sin(np.pi * np.clip(t, .03, .97)) ** .6, "cae": np.minimum(1, (1 - t) * 1.6) ** .8, "igual": np.ones(n)}[forma] * g / 2 + .0001; d = np.gradient(C, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); la = np.cross(d, N); la /= np.maximum(np.linalg.norm(la, axis=1, keepdims=True), 1e-9)
    return np.stack([C + N * sal + la * w[:, None], C + N * sal - la * w[:, None]], 1).reshape(-1, 3), [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]


def asentar_tinta(lineas, P, F, grosor):
    """Ajusta las cintas al relieve final, incluida la pared opuesta de los pliegues estrechos."""
    v, f = junta(lineas)
    bvh = BVHTree.FromPolygons([Vector(p) for p in P], F)
    for par in v.reshape(-1, 2, 3):
        # Corregir los dos lados juntos mantiene el ancho del trazo al recorrer un valle.
        centro = Vector(par.mean(axis=0))
        p = centro.copy()
        for _ in range(12):
            q, normal, _, _ = bvh.find_nearest(p)
            falta = grosor + .00055 - (p - q).dot(normal)
            if abs(falta) < .0001:
                break
            p += normal * falta
        par += np.array(p - centro)
    return v, f


def junta(piezas):
    V, F, k = [], [], 0
    for v, f in piezas: V.append(v); F += [tuple(i + k for i in c) for c in f]; k += len(v)
    return np.concatenate(V), F


# ---- túnica -----------------------------------------------------------------------------------------------------
SEC = [(.150, .012, .034, .243, .236), (.30, .011, .030, .229, .217), (.50, .008, .021, .212, .190), (.70, .004, .012, .196, .163), (.85, .0, .010, .181, .148), (.94, .0, .008, .167, .134), (.990, .0, .006, .152, .121), (1.012, .0, .006, .149, .118), (1.032, .0, .006, .153, .122), (1.056, .0, .006, .171, .141), (1.10, .0, .007, .172, .142), (1.20, .0, .010, .172, .138), (1.30, .0, .012, .165, .122), (1.36, .0, .015, .138, .098)]


def fuera_tronco(p, holgura):
    """> 0 si el punto queda por delante del volumen del tronco (secciones SEC con holgura): sirve para distinguir la manga del pecho."""
    S = np.array(SEC); cx, cy, a, b = (np.interp(p[2], S[:, 0], S[:, i]) for i in (1, 2, 3, 4)); return min((math.hypot((p[0] - cx) / (a + holgura), (p[1] - cy) / (b + holgura)) - 1) * (b + holgura), 1.24 - p[2], cy - p[1])


def tunica(cu, r, voxel=.0066):
    """Volumen del vestido sobre el cuerpo ya posado, con las mangas de la imagen, unido con un remallado; después, escote, puños, bajo y pliegues."""
    bm = bmesh.new(); bm.from_mesh(cu.data); bm.normal_update(); b = r.pose.bones; J = {L: [np.array(b[f"{n}.{L}"].head) for n in ("brazo", "antebrazo", "mano")] for L in "LR"}
    for v in bm.verts: v.co += v.normal * .008
    def lejos(p):   # solo tronco y hombros: lo demás lo ponen las secciones
        return p.z < 1.06 or any(np.linalg.norm(np.array(p) - J[L][2]) < .16 for L in "LR") or any((p.x > 0) == (L == "L") and np.dot(np.array(p) - J[L][0], J[L][1] - J[L][0]) > (.024 if L == "R" else .033) for L in "LR") or p.z > 1.425
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if lejos(v.co)], context="VERTS"); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); X, Y = (1, 0, 0), (0, 1, 0)
    pl = lambda z, a: float(np.interp(z, (.15, .55, .93, .985), (.050, .034, .020, .012))) * (onda(a * 13 / (2 * math.pi) + .22 * math.sin(2 * a) + .15 * math.sin(5 * a)) - .5) if z < 1.0 else float(np.interp(z, (1.0, 1.03, 1.09, 1.16), (.012, .035, .022, 0))) * (onda(a * 21 / (2 * math.pi) + .3 * math.sin(3 * a)) - .5)
    zz = np.concatenate([np.linspace(.150, .97, 34), np.linspace(.99, 1.10, 12), np.linspace(1.13, 1.36, 8)]); S = np.array(SEC); anillos(bm, [((np.interp(z, S[:, 0], S[:, 1]), np.interp(z, S[:, 0], S[:, 2]), z), X, Y, np.interp(z, S[:, 0], S[:, 3]), np.interp(z, S[:, 0], S[:, 4])) for z in zz], 260, pl)
    def tubo(pts, n=40, pasos=26):   # pts: (centro, medio ancho horizontal, medio alto)
        C = catmull([p for p, *_ in pts], pasos); a = catmull([[u, v] for _, u, v in pts], pasos); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); an = []
        for c, (u, v), d in zip(C, a, D): h = np.cross(d, (0, 1, 0)) if abs(d[2]) > .75 else np.cross((0, 0, 1), d); h /= np.linalg.norm(h); k = np.cross(d, h); an.append((c, h, k, u, v))
        anillos(bm, an, n)
    h, c, m = J["R"]; d1, d2 = (c - h) / np.linalg.norm(c - h), (m - c) / np.linalg.norm(m - c); at = np.array([0, .012, 0])
    tubo([(h - d1 * .004 + [.035, 0, 0], .044, .040), (h + d1 * .055, .055, .060), (h * .5 + c * .5 + at + [.012, 0, 0], .051, .072), (c + at * .6 + [.025, 0, 0], .044, .082), (c * .45 + m * .55 + at + [.007, 0, 0], .049, .088), (m + d2 * .010 + at * 1.2 + [-.004, 0, 0], .049, .095), (m + d2 * .069 + at * 1.35 + [-.004, 0, 0], .050, .097)])
    h, c, m = J["L"]; d1, d2 = (c - h) / np.linalg.norm(c - h), (m - c) / np.linalg.norm(m - c); ab = np.array([0, 0, -1.0])
    tubo([(h - d1 * .004 - [.035, 0, 0], .044, .040), (h + d1 * .06, .044, .052), (h * .4 + c * .6, .046, .064), (c * .92 + h * .08 + [0, .012, -.006], .060, .078)]); tubo([(c - d2 * .055 + ab * .004, .056, .068), (c + d2 * .04 + ab * .022 + [.016, -.010, 0], .041, .070), (c * .5 + m * .5 + ab * .038 + [.016, -.020, 0], .044, .080), (m - d2 * .035 + ab * .050 + [.006, -.019, 0], .042, .091), (m + d2 * .018 + ab * .055 + [0, -.015, 0], .042, .096)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("Túnica"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("Túnica", me); bpy.context.scene.collection.objects.link(o)
    q = o.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = voxel; q = o.modifiers.new("s", "SMOOTH"); q.factor = .5; q.iterations = 4; aplica(o)
    dR, dL = (J["R"][2] - J["R"][1]) / np.linalg.norm(J["R"][2] - J["R"][1]), (J["L"][2] - J["L"][1]) / np.linalg.norm(J["L"][2] - J["L"][1])
    def campo(v):
        p = np.array(v); an = math.atan2(p[0], -(p[1] - .012)); f = [.180 + .008 * math.sin(3 * an + .6) + .009 * math.sin(6 * an + 1.2) - p[2]]
        for q, d, cu_, rad, lim in ((J["R"][2], dR, .022 - (J["R"][2][0] - p[0]) * .18, .123, 9.0), (J["L"][2], dL, -.008 + (p[2] - J["L"][2][2]) * .17 - .006 * float(paso(J["L"][2][2] - p[2], .09, .14)), .175, fuera_tronco(p, .014))):   # puños: el corte solo alcanza a su manga
            a = np.dot(p - q, d); f.append(min(a - cu_, rad - np.linalg.norm(p - q - d * a), .14 - a, lim))
        x = p[0] + .006
        # Detrás del cuello mantiene el arco; delante sigue el escote y la V exactos de jesus_cuerpo.jpg.
        f.append(max(min(p[2] - (1.352 + .040 * min(1.4, abs(x) / .084) ** 2.2), p[1] - .010), min(p[2] - 1.392, .125 - abs(x))))
        k_ = 1.0 + p[1] / DC; xp = p[0] / k_ / MM + EJE; yp = SUELO - (ZC + (p[2] - ZC) / k_) / MM
        y_esc = float(np.interp(xp, (366, 378, 390, 405.5, 411, 416, 425, 434.5, 450, 466, 480, 492), (247, 265, 274, 281.5, 305, 325.5, 303, 282.5, 276, 268, 258, 247)))
        f.append(min((y_esc - yp) * MM, .020 - p[1], .135 - abs(x)))
        return max(f)
    cortar(o, campo); P, F = datos(o)
    # La manga derecha sale del hombro sin escalón: se alisa la unión del tubo con el cuerpo.
    V = Vecinos(len(P), F); h, c, _ = J["R"]; d = (c - h) / np.linalg.norm(c - h); t = (P - h) @ d; w = paso(t, -.035, .0) * paso(t, .125, .075) * paso(P[:, 0], -.10, -.13) * paso(P[:, 2], 1.12, 1.17)
    P = P + w[:, None] * (V.suave(P, 70) - P)
    # El labio interior del puño queda detrás de la muñeca, libre de la base del pulgar.
    x, y = ver(P).T
    borde = paso(x, 467, 485) * paso(x, 518, 483) * paso(-P[:, 1], .14, .18) * paso(-P[:, 1], .238, .212)
    borde *= paso(y, 418, 445) * paso(y, 540, 486)
    P[:, 0] += .017 * borde
    P[:, 1] += .015 * borde
    # El borde exterior del puño baja casi vertical junto al dorso y llega al pico inferior del dibujo (525, 555).
    exterior = paso(-P[:, 1], .211, .241) * paso(x, 482, 506) * paso(y, 560, 500)
    P[:, 0] -= (.008 + .007 * paso(y, 446, 480)) * exterior
    P[:, 1] -= .011 * exterior
    pico_puno = paso(x, 495, 518) * paso(x, 552, 526) * paso(y, 508, 535) * paso(-P[:, 1], .13, .17)
    P[:, 0] += .008 * pico_puno
    P[:, 2] -= .011 * pico_puno
    N = normales(P, F); V = Vecinos(len(P), F); fr, sf = marcar(P, N, PLIEGUES, 1); de, sd = marcar(P, N, DETRAS, -1); bo = np.zeros(len(P), bool); bo[list(bordes(F))] = True; P = alisar_picos(V.suave(P - N * (fr + de)[:, None], 2, .4, bo), F, V); so = np.maximum(sf, sd); an = np.arctan2(P[:, 0], -(P[:, 1] - .012))
    b_ = BVHTree.FromPolygons([Vector(v) for v in P], F); lin = tinta_en(b_, PLIEGUES, -1, .0042) + tinta_en(b_, DETRAS, 1, .0042)
    return o, P, F, dict(sombra=so, hilo_u=an * .19 + np.where(np.abs(P[:, 0]) > .19, P[:, 0], 0), hilo_v=P[:, 2]), lin, J


# ---- manto ------------------------------------------------------------------------------------------------------
# caídas desde el hombro izquierdo: cada fila va del cuello al bajo (x, y de la imagen y metros hacia quien mira). De la orilla del pecho, por el brazo y la espalda, a la cadera derecha
# Las columnas A y B son el pliegue de cuchillo del bajo. Un cuarto valor fija en qué altura (0-9) va el punto; sin él, van en orden.
CAIDA = [[(486, 247, .02), (478, 266, .085), (463, 308, .137), (449, 365, .152), (441, 420, .162), (439, 470, .186), (437, 540, .212), (434, 640, .216), (431, 720, .222), (430, 771, .226)],
         [(490, 243, .0), (492, 266, .075), (484, 310, .130), (470, 365, .152), (456, 425, .168), (452, 474, .192), (457, 545, .222), (459, 650, .226), (460, 735, .232), (458, 779, .236)],
         [(492, 242, -.003), (500, 263, .066), (496, 310, .122), (482, 365, .149), (465, 425, .169), (458, 474, .194), (483, 545, .228), (487, 650, .234), (491, 735, .242), (494, 797, .248)],   # A
         [(493, 242, -.004), (504, 262, .062), (501, 310, .119), (488, 365, .146), (470, 425, .166), (461, 474, .188), (480, 545, .211), (473, 650, .212), (465, 745, .218), (460, 822, .226)],   # B
         [(495, 241, -.005), (510, 260, .055), (508, 310, .112), (496, 365, .142), (476, 425, .164), (466, 474, .186), (493, 548, .207), (496, 660, .210), (499, 755, .214), (502, 842, .219)],
         [(498, 236, -.009), (515, 251, .050), (524, 308, .100), (514, 363, .131), (492, 420, .152), (478, 471, .174), (512, 552, .192), (519, 660, .197), (527, 752, .202), (532, 843, .206)],
         [(500, 235, -.012), (526, 248, .042), (540, 305, .088), (530, 362, .120), (506, 416, .138), (488, 468, .160), (528, 556, .172), (538, 660, .180), (547, 750, .184), (556, 822, .186)],
         [(502, 234, -.016), (536, 252, .035), (558, 304, .068), (566, 362, .098), (554, 418, .122), (575, 462, .112, 4.8), (590, 510, .098, 5.4), (597, 572, .084, 6.2), (610, 612, .076, 6.8), (623, 646, .070, 7.2), (610, 674, .066, 7.55), (595, 698, .062, 7.9), (591, 724, .060, 8.25), (600, 750, .056, 8.6), (606, 777, .052, 9)],
         [(502, 235, -.022), (544, 259, .021), (568, 300, .044), (587, 360, .068), (600, 415, .080), (614, 470, .078), (621, 545, .066), (631, 640, .040), (616, 715, .026), (608, 778, .018)],
         [(500, 235, -.030), (539, 255, -.006), (565, 266, .006, 1.35), (571, 280, .003, 1.55), (582, 305, -.002, 2), (601, 365, .008, 3), (614, 420, .014, 4), (626, 480, .014, 5), (622, 550, .006, 6), (627, 640, -.010, 7), (612, 715, -.018, 8), (585, 800, -.026, 9)],
         [(501, 238, -.040), (539, 258, -.050), (570, 310, -.066), (586, 370, -.078), (598, 430, -.088), (613, 490, -.094), (613, 560, -.102), (608, 640, -.112), (595, 725, -.118), (571, 822, -.124)],
         [(500, 242, -.050), (528, 263, -.088), (546, 315, -.118), (551, 375, -.135), (553, 435, -.146), (553, 500, -.156), (552, 575, -.176), (552, 655, -.200), (552, 745, -.222), (548, 828, -.238)],
         [(495, 244, -.055), (495, 273, -.100), (482, 330, -.134), (472, 390, -.146), (464, 450, -.150), (460, 515, -.160), (456, 590, -.184), (453, 670, -.212), (450, 755, -.236), (447, 832, -.254)],
         [(490, 246, -.055), (465, 280, -.102), (430, 340, -.140), (400, 400, -.148), (375, 455, -.146), (357, 515, -.150), (347, 590, -.170), (341, 665, -.194), (339, 745, -.212), (340, 818, -.226)],
         [(486, 249, -.048), (446, 284, -.100), (396, 345, -.130), (356, 405, -.118), (336, 460, -.096), (329, 512, -.088), (326, 580, -.095), (322, 650, -.105), (320, 710, -.115), (325, 760, -.120)]]
PECHO, BRAZO = 6, 7   # última columna de la caída del pecho y primera del brazo: entre las dos, bajo el codo, está abierto y sale la manga
NPLI = [0, 0, 0, 0, 0, 0, 0, .15, .6, 1.5, 2.6, 4.2, 6.1, 8.0, 9.2]   # pliegues de cálculo acumulados: solo el costado y la espalda; los de delante son los del dibujo
PLIEGUES_MANTO = [([(506, 239), (516, 246), (528, 250), (541, 257), (556, 262), (565, 269)], 10, 4, 0),
                  ([(565, 269), (558, 268), (549, 277), (540, 295), (529, 325), (526, 346), (524, 358), (520, 392), (518, 424)], -12, 8, 2.05), ([(526, 248), (514, 260), (505, 281), (492, 299), (472, 335)], -12, 6, 1.4), ([(540, 255), (528, 285), (508, 330), (491, 368), (482, 398), (478, 421)], -11, 6, 1.25), ([(494, 350), (472, 384), (461, 411), (458, 422)], 9, 5, 1.6), ([(597, 380), (575, 401), (545, 414), (530, 423)], 11, 8, 2.0), ([(524, 434), (550, 420), (576, 416), (598, 424), (615, 440)], -9, 7, 2.3),
                  ([(560, 352), (545, 372), (531, 395), (524, 414)], 12, 5, 0), ([(572, 325), (588, 362), (600, 398)], -9, 3, 0), ([(610, 470), (620, 505), (625, 540)], -8, 4, 1.4), ([(548, 285), (556, 312), (553, 340)], 8, 3, 0), ([(457, 503), (459, 530), (461, 562)], 6, 4, 1.5), ([(470, 500), (471, 560), (474, 600), (477, 673), (481, 753), (487, 788)], -10, 4, 1.4), ([(498, 530), (496, 600), (500, 690)], 8, 4, 0), ([(510, 535), (512, 575), (506, 640), (500, 710)], 9, 5, 0), ([(527, 560), (523, 640), (527, 740), (531, 815)], -10, 6, 1.7),
                  ([(459, 573), (463, 673), (467, 755)], 10, 4, 0), ([(538, 590), (547, 707), (552, 785)], 8, 4, 0), ([(444, 520), (443, 620), (440, 730)], 6, 3, 0)]
# vuelta por la cadera derecha: cada fila va de la espalda a la mano; de la orilla de arriba a la de abajo
VUELTA = [[(400, 505, -.130), (344, 520, -.088), (322, 547, -.0), (330, 553, .098), (365, 531, .150), (405, 499, .166), (440, 472, .172)], [(400, 550, -.142), (335, 565, -.096), (315, 592, .0), (325, 602, .108), (368, 573, .165), (410, 523, .178), (444, 478, .176)],
          [(400, 600, -.150), (330, 615, -.100), (312, 640, .0), (322, 655, .116), (366, 623, .176), (414, 549, .187), (448, 483, .177)], [(400, 650, -.160), (326, 665, -.104), (310, 690, .0), (319, 706, .122), (366, 666, .184), (418, 577, .192), (452, 488, .175)],
          [(400, 700, -.170), (325, 712, -.108), (312, 730, .0), (318, 744, .118), (364, 698, .188), (424, 600, .194), (455, 493, .172)], [(400, 748, -.176), (326, 755, -.112), (315, 762, .0), (320, 758, .112), (362, 714, .189), (429, 612, .195), (458, 498, .168)]]


def rejilla(K, nu, nv):
    """Superficie suave por las filas de puntos K: (nu, nv, 3), con u a través de las filas y v a lo largo."""
    fil = []; m = max(len(f) if len(f[-1]) < 4 else f[-1][3] + 1 for f in K) - 1; v = np.linspace(0, m, nv)
    for f in K: C = catmull([px(*p[:3]) for p in f], 24 * (len(f) - 1)); t = np.interp(np.linspace(0, len(f) - 1, len(C)), np.arange(len(f)), [p[3] if len(p) > 3 else i for i, p in enumerate(f)]); fil.append(np.stack([np.interp(v, t, C[:, i]) for i in range(3)], 1))
    u = np.linspace(0, len(K) - 1, 24 * (len(K) - 1) + 1); D = catmull(np.stack(fil), len(u) - 1); return np.stack([np.stack([np.interp(np.linspace(0, len(K) - 1, nu), u, D[:, j, i]) for i in range(3)], 1) for j in range(nv)], 1)


def caras(nu, nv, quita=None): return [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1) if not (quita and quita(i, j))]


def _norm_rej(P, eje=(0.02, .01)):
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12); f = P[..., :2] - np.array(eje); s = np.sign((N[..., :2] * f).sum(-1)); return N * np.where(np.median(s) < 0, -1, 1)


def en_rejilla(P, u, v): nu, nv = P.shape[:2]; a, b = np.clip(u, 0, 1) * (nu - 1), np.clip(v, 0, 1) * (nv - 1); i, j = np.minimum(a.astype(int), nu - 2), np.minimum(b.astype(int), nv - 2); f, g = (a - i)[:, None], (b - j)[:, None]; return (P[i, j] * (1 - f) + P[i + 1, j] * f) * (1 - g) + (P[i, j + 1] * (1 - f) + P[i + 1, j + 1] * f) * g


def borde_sombra(c, ancho): f = np.mod(c - ancho / 2 + .5, 1.0) - .5; return np.clip(.5 + (ancho / 2 - np.abs(f)) * 3.5, 0, 1)   # sombra al salir de cada valle, como distancia


def orienta(P, F, N): return F if np.sum(normales(P, F) * N) > 0 else [f[::-1] for f in F]


def manto(T_, semilla=5):
    """Las dos piezas del manto por encima de la túnica (V, F): vuelta de la cadera y caída del hombro. Devuelve sus mallas, campos y líneas."""
    rr = random.Random(semilla); out = []; lin = []; Vt, Ft = T_
    # vuelta: pliegues a lo largo, que se juntan en la mano
    derecha = np.array([p[0] < .0 and p[2] < 1.12 and fuera_tronco(p, .018) > -.004 for p in Vt]); Fv = [c for c in Ft if not all(derecha[i] for i in c)]   # sin la manga derecha: cuelga por delante y no empuja la tela
    nu, nv = 110, 130; P = rejilla(VUELTA, nu, nv); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); F = caras(nu, nv); ve = Vecinos(nu * nv, F); Q = alisar_picos(ve.suave(separar(P.reshape(-1, 3), Vt, Fv, .006), 4), F, ve).reshape(P.shape); N = _norm_rej(Q)
    cu = lambda u_, v_: 5.0 * u_ + .30 * np.sin(2.6 * v_ + 5 * u_) - .35 * v_; f = onda(cu(u, v)); am = .017 * paso(v, .02, .30) * (1 - .72 * paso(v, .55, 1.0)) * paso(u, -.02, .06); Q = Q + N * (am * f)[..., None]; so = borde_sombra(cu(u, v), .32 * paso(v, .16, .42) * paso(1.0 - v, .0, .25))
    out.append((Q.reshape(-1, 3), F, dict(sombra=so.ravel(), hilo_u=(u * .42).ravel(), hilo_v=(v * .75).ravel()))); vs = np.linspace(0, 1, 90)
    for k in range(0, 6):   # líneas en los valles
        us = np.array([np.interp(k, cu(np.linspace(0, 1, 300), x), np.linspace(0, 1, 300), left=-1, right=-1) for x in vs]); ok = (us > .03) & (us < .97) & (vs > .24 + .08 * rr.random()) & (vs < .97 - .22 * rr.random())
        if ok.sum() > 12: a = np.nonzero(ok)[0]; a = a[:np.argmax(np.diff(a) > 1) + 1] if (np.diff(a) > 1).any() else a; C = en_rejilla(Q, us[a], vs[a]); lin.append(tira_tinta(C, en_rejilla(_norm_rej(Q), us[a], vs[a]), 2.2 * MM, sal=.0056))
    # caída: por encima de la túnica y de la vuelta; el antebrazo sale entre la caída del pecho y la del brazo
    nu, nv = 340, 170; P = rejilla(CAIDA, nu, nv); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); m = len(CAIDA) - 1; corte = lambda i, j: j / (nv - 1) < .03 or PECHO / m <= i / (nu - 1) < BRAZO / m and j / (nv - 1) > .475; F = caras(nu, nv, corte)
    P2 = P.reshape(-1, 3); a = u.ravel() < (PECHO + .02) / m; man = np.array([p[0] > .0 and p[2] > .86 and fuera_tronco(p, .018) > 0 for p in Vt]); Fs = [c for c in Ft if not all(man[i] for i in c)]   # el pecho no choca con la manga del antebrazo
    # El pliegue pasa por detrás del puño y vuelve hacia delante bajo la manga.
    x, y = ver(P2).T
    bajo = paso(x, 458, 506) * paso(y, 462, 520) * paso(y, 625, 546)
    P2[a, 1] += .070 * bajo[a]
    P2[a] = separar(P2[a], *junta([(Vt, Fs), out[0][:2]]), .008); P2[~a] = separar(P2[~a], *junta([(Vt, Ft), out[0][:2]]), .006); ve = Vecinos(nu * nv, F); Q = ve.suave(P2, 3).reshape(P.shape); N = _norm_rej(Q); N = ve.suave(N.reshape(-1, 3), 6).reshape(N.shape)
    cu2 = lambda u_, v_: np.interp(u_, np.linspace(0, 1, m + 1), NPLI) + (.10 * np.sin(3.1 * v_ + 9 * u_) + .12 * np.sin(17 * u_)) * paso(u_ * m, BRAZO, BRAZO + 1.5); f = onda(cu2(u, v)); lado = paso(u * m, BRAZO + .6, BRAZO + 2.2); am = (.004 * paso(v, .03, .15) + .005 * paso(v, .15, .45) + .011 * paso(v, .5, 1)) * lado * paso(1 - u, -.01, .03); Q = Q + N * (am * f)[..., None]
    Fo = orienta(Q.reshape(-1, 3), F, N.reshape(-1, 3)); Q1 = Q.reshape(-1, 3); Nn = normales(Q1, Fo); hu, so = marcar(Q1, Nn, PLIEGUES_MANTO, 1); fuera = np.zeros(nu * nv, bool); usa = sorted({i for c in F for i in c}); fuera[usa] = True; bo = np.zeros(nu * nv, bool); bo[list(bordes(F))] = True; Q1 = ve.suave(Q1 - Nn * hu[:, None], 2, .4, bo); so = np.maximum(so, (borde_sombra(cu2(u, v), .30 * paso(v, .08, .24)) * (lado > .3)).ravel())
    out.append((Q1, Fo, dict(sombra=so, hilo_u=(u * 2.2).ravel(), hilo_v=(v * 1.15).ravel()))); Q = Q1.reshape(Q.shape); Nq = Nn.reshape(Q.shape); vs = np.linspace(0, 1, 140); lin += tinta_en(BVHTree.FromPolygons([Vector(p) for p in Q1], Fo), PLIEGUES_MANTO, -1, .0056)
    for k in range(1, 10):
        for a, b in ((.10 + .10 * rr.random(), .50 - .08 * rr.random()), (.56 + .05 * rr.random(), .98 - .25 * rr.random())):
            us = np.array([np.interp(k, cu2(np.linspace(0, 1, 900), x), np.linspace(0, 1, 900)) for x in vs]); ok = (vs > a) & (vs < b) & (us > (BRAZO + 2.8) / m) & (us < .992)
            if ok.sum() > 14: q = np.nonzero(ok)[0]; lin.append(tira_tinta(en_rejilla(Q, us[q], vs[q]), en_rejilla(Nq, us[q], vs[q]), (1.6 + rr.random()) * MM, sal=.0056))
    return out, lin


# líneas del cuello (esternocleidomastoideos y clavículas) y de la mano que sujeta el manto (entre los dedos y nudillos)
CUELLO = [([(416, 240), (421, 262), (427, 277)], 5, 0, 1.1), ([(449, 243), (440, 262), (433, 277)], -5, 0, 1.0), ([(382, 264), (396, 264), (409, 268), (420, 275)], 4, 0, 1.2), ([(476, 263), (461, 264), (449, 268), (439, 274)], 4, 0, 1.2),
          ([(427, 460.5), (432, 459), (439, 458), (444, 458)], 3, 0, 1.05),
          ([(429, 472), (437, 471), (445, 471), (449, 470)], 3, 0, 1.0),
          ([(435, 482), (444, 483), (450, 483), (455, 482)], 3, 0, .9),
          ([(447, 451), (453, 450), (458, 452)], 3, 0, .9),
          ([(449, 458), (454, 456.5), (459, 457)], 3, 0, .75),
          ([(465, 468), (473, 467), (479, 468)], 3, 0, .65)]


# ---- cíngulo ----------------------------------------------------------------------------------------------------
def cuerda(C, radio=.0078, paso_=.030, lados=10, cierra=False):
    """Cuerda de tres cabos torcidos por los puntos C (n, 3). La cuarta columna de los vértices es el surco entre cabos, que va en tinta."""
    C = np.asarray(C, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); n = max(8, int(L[-1] / .0030)); C = np.stack([np.interp(np.linspace(0, L[-1], n), L, C[:, i]) for i in range(3)], 1); s = np.linspace(0, L[-1], n); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); ref = np.array([0, 0, 1.0]) if abs(D[:, 2]).mean() < .7 else np.array([0, 1.0, 0]); A = np.cross(D, ref); A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9); B = np.cross(D, A); vuelta = L[-1] / max(1, round(L[-1] / paso_)); piezas = []
    for k in range(3):
        a = 2 * np.pi * (s / vuelta + k / 3); E = C + (A * np.cos(a)[:, None] + B * np.sin(a)[:, None]) * radio * .52; T1 = np.gradient(E, axis=0); T1 /= np.linalg.norm(T1, axis=1, keepdims=True); U1 = np.cross(T1, ref); U1 /= np.maximum(np.linalg.norm(U1, axis=1, keepdims=True), 1e-9); W1 = np.cross(T1, U1); b = 2 * np.pi * np.arange(lados) / lados
        V = (E[:, None] + (U1[:, None] * np.cos(b)[None, :, None] + W1[:, None] * np.sin(b)[None, :, None]) * radio * .56).reshape(-1, 3); V = np.column_stack([V, np.clip(.5 + (.94 - np.linalg.norm(V - np.repeat(C, lados, 0), axis=1) / radio) * 2.4, 0, 1)]); F = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(n - 1) for j in range(lados)] + ([] if cierra else [tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))]); piezas.append((V, F))
    return junta(piezas)


def borla(p, largo=.068, semilla=1):
    """Nudo y flecos al final de un cordón que cuelga de p."""
    rr = random.Random(semilla); pie = []; a = np.linspace(0, 2 * np.pi, 13)[:-1]
    for z0, r0 in ((.004, .0105), (-.006, .0105)): pie.append(cuerda([p + np.array([math.cos(t) * r0 * .55, math.sin(t) * r0 * .55, z0]) for t in np.linspace(0, 2 * np.pi, 16)], .0058, .016))
    for i in range(11):
        t = 2 * np.pi * i / 11; r1 = .0085 + .004 * rr.random(); l = largo * (.80 + .22 * rr.random()); C = catmull([p + np.array([math.cos(t) * .005, math.sin(t) * .005, -.008]), p + np.array([math.cos(t) * r1, math.sin(t) * r1, -.35 * l]), p + np.array([math.cos(t) * r1 * 1.15, math.sin(t) * r1 * 1.15, -.75 * l]), p + np.array([math.cos(t) * r1 * 1.2, math.sin(t) * r1 * 1.2, -l])], 9); q = np.linspace(0, 1, 10); ra = .0036 * np.minimum(1, (1 - q) * 2.6 + .30); b = 2 * np.pi * np.arange(6) / 6; V = np.stack([C + np.stack([np.cos(x) * ra, np.sin(x) * ra, 0 * ra], 1) for x in b], 1).reshape(-1, 3); V = np.column_stack([V, np.repeat(paso(q, .06, .0) * .9, 6)]); pie.append((V, [(k * 6 + j, k * 6 + (j + 1) % 6, (k + 1) * 6 + (j + 1) % 6, (k + 1) * 6 + j) for k in range(9) for j in range(6)] + [tuple(range(6))[::-1], tuple(range(54, 60))]))
    return junta(pie)


def cingulo(T_, todo):
    """Dos vueltas de cuerda sobre la túnica, el nudo a un lado y dos cordones con borla que caen por encima del manto."""
    bt = BVHTree.FromPolygons([Vector(v) for v in T_[0]], T_[1]); ba = BVHTree.FromPolygons([Vector(v) for v in todo[0]], todo[1]); pie = []; R_ = .0082
    def aro(z):   # desde el eje hacia fuera, para no chocar con las mangas
        out = []
        for t in np.linspace(0, 2 * np.pi, 91): d = np.array([math.sin(t), -math.cos(t), 0]); q = bt.ray_cast(Vector((0, .006, z)), Vector(d))[0]; out.append((np.array(q) if q else np.array([0, .006, z]) + d * .15) + d * R_ * .8)
        return np.array(out)
    for y in (482.5, 492.5): A = aro(px(EJE, y, .13)[2]); A[:-1] = Vecinos(90, [(i, (i + 1) % 90) for i in range(90)]).suave(A[:-1], 6); A[-1] = A[0]; pie.append(cuerda(A, R_, .030, cierra=True))
    def delante(x, y, s=0.0): q = rayo(ba, x, y)[0]; return px(x, y, (-q.y if q is not None else .12) + R_ + s)
    k = -delante(361, 488)[1] + .004
    n = lambda q: [px(x, y, k + s) for x, y, s in q]
    pie += [cuerda(catmull(n([(370, 499, .0), (366, 487, .006), (359, 478, .008), (353, 481, .004), (353, 492, .003), (358, 500, .0)]), 40), .0088, .030), cuerda(catmull(n([(348, 490, .002), (356, 489, .012), (365, 489, .013), (373, 485, .004)]), 24), .0088, .030)]
    for q, sem, l in (([(354, 498), (347, 520), (342, 550), (341, 585), (339, 612)], 1, .070), ([(368, 499), (367, 530), (366, 570), (365, 605), (364, 632)], 2, .078)):
        C = np.array([delante(x, y, .0065) for x, y in catmull(q, 40)]); 
        for _ in range(1500): C[1:-1, 1] = np.minimum(C[1:-1, 1], (C[:-2, 1] + C[2:, 1]) / 2)   # cuerda tensa por fuera de la tela
        pie += [cuerda(C, .0074, .028), borla(C[-1] + np.array([0, -.003, -.008]), l, sem)]
    return junta(pie)


# ---- pesos ------------------------------------------------------------------------------------------------------
def pesos_cuerpo(cu, r):
    """Matriz de pesos del cuerpo, con manos y pies pasados al antebrazo y la pierna, y sin cabeza."""
    gs = [g.name for g in cu.vertex_groups if g.name in r.data.bones]; ix = {g.index: gs.index(g.name) for g in cu.vertex_groups if g.name in gs}; W = np.zeros((len(cu.data.vertices), len(gs)))
    for v in cu.data.vertices:
        for g in v.groups:
            if g.group in ix: W[v.index, ix[g.group]] = g.weight
    Wt = W / np.maximum(W.sum(1, keepdims=True), 1e-9); W = W.copy()   # Wt: sin tocar, para las líneas dibujadas sobre la piel
    for j, n in enumerate(gs):
        b, L = n.split(".") if "." in n else (n, ""); d = f"pierna.{L}" if b in ("pie", "dedos") else f"antebrazo.{L}" if b == "mano" or b[-1].isdigit() else "pecho" if n in ("cuello", "cabeza") else None
        if d: W[:, gs.index(d)] += W[:, j]; W[:, j] = 0
    return gs, W / np.maximum(W.sum(1, keepdims=True), 1e-9), Wt


def copiar(P, F, base, W, n=60):
    """Pesos del punto más cercano de otra malla (vértices base), suavizados por la prenda."""
    k = KDTree(len(base)); [k.insert(Vector(p), i) for i, p in enumerate(base)]; k.balance(); i = np.array([k.find(Vector(p))[1] for p in P]); X = W[i]; X = Vecinos(len(P), F).suave(X, n) if n else X; X[X < .004] = 0; return X / np.maximum(X.sum(1, keepdims=True), 1e-9)


def pesos_tunica(P, F, Pc, Wc, gs, J):
    """Las mangas siguen solo al brazo y el tronco no lo sigue nunca. Es manga lo que queda más cerca del eje del brazo que del volumen del tronco (secciones SEC)."""
    br = [j for j, n in enumerate(gs) if n.split(".")[0] in ("brazo", "antebrazo")]; ab = Wc[:, br].sum(1); S = np.array(SEC); cx, cy, a, b = (np.interp(P[:, 2], S[:, 0], S[:, i]) for i in (1, 2, 3, 4)); dt = (np.hypot((P[:, 0] - cx) / a, (P[:, 1] - cy) / b) - 1) * (a + b) / 2; da = np.full(len(P), 9.0)
    for L in "LR":
        h, c, m = J[L]; m = m + (m - c) * .35
        for p, q, ra, col in ((h, c, .055, 0), (c, m, .052, .045 if L == "L" else 0)):   # la manga izquierda cuelga por debajo del antebrazo
            t = np.clip((P - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1); e = P - p - t[:, None] * (q - p); e[:, 2] = np.where(e[:, 2] < 0, np.minimum(0, e[:, 2] + col), e[:, 2]); e[:, 2] *= .62 if p is c else 1; da = np.minimum(da, np.linalg.norm(e, axis=1) - ra)
    alto = P[:, 2] > 1.27; manga = ~alto & (da < dt); tronco = ~alto & ~manga; V = Vecinos(len(P), F); manga = V.suave(manga.astype(float), 12) > .5; manga &= ~alto; tronco = ~alto & ~manga; X = np.zeros((len(P), len(gs))); print("ROPA mangas", int(manga.sum()), "vértices", flush=True)
    for m, q in ((manga, ab > .6), (tronco, ab < .05), (alto, ab >= 0)):
        k = KDTree(int(q.sum())); ii = np.nonzero(q)[0]; [k.insert(Vector(Pc[i]), int(i)) for i in ii]; k.balance(); X[m] = Wc[[k.find(Vector(p))[1] for p in P[m]]]
    X = V.suave(X, 60)
    # Axila derecha: la tela que une manga y costado reparte el giro en más superficie, para no estirarse al levantar el brazo.
    zona = (P[:, 0] < -.04) & (P[:, 2] > 1.0) & (P[:, 2] < 1.36); ix = np.cumsum(zona) - 1; Vz = Vecinos(int(zona.sum()), [tuple(ix[list(f)]) for f in F if zona[list(f)].all()]); w = (paso(P[:, 2], 1.02, 1.075) * paso(P[:, 2], 1.36, 1.24) * paso(P[:, 0], -.04, -.12))[zona, None]; col = X[zona].max(0) > 0; X[np.ix_(zona, col)] += w * (Vz.suave(X[zona][:, col], 640) - X[zona][:, col])
    X[X < .004] = 0; return X / np.maximum(X.sum(1, keepdims=True), 1e-9)


def sin_brazo(W, gs, L="R"):
    """Los mismos pesos sin el brazo de ese lado: el manto no cuelga de él."""
    W = W.copy(); q = [j for j, n in enumerate(gs) if n in (f"brazo.{L}", f"antebrazo.{L}", f"clavicula.{L}")]; W[:, gs.index("columna")] += W[:, q].sum(1); W[:, q] = 0; return W


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; sal = os.path.abspath(A[A.index("--salida") + 1]); r, cu = bpy.data.objects["Esqueleto"], bpy.data.objects["Cuerpo"]; gs, Wc, Wt = pesos_cuerpo(cu, r); poses.aplicar(r, poses.POSES[POSE])
    me = bpy.data.meshes.new_from_object(cu.evaluated_get(bpy.context.evaluated_depsgraph_get())); po = bpy.data.objects.new("Posado", me); bpy.context.scene.collection.objects.link(po); Pc, Fc = datos(po); D = {}; me2 = po.copy(); me2.data = me.copy(); bpy.context.scene.collection.objects.link(me2)
    o, P, F, ca, li, J = tunica(me2, r); W = pesos_tunica(P, F, Pc, Wc, gs, J); print("ROPA túnica", len(P), "vértices", flush=True)
    def pon(n, P, F, W, **c): D.update({n + "_v": P.astype(np.float32), n + "_f": np.array([f if len(f) == 4 else (*f, -1) for f in F if len(f) in (3, 4)], np.int32), n + "_w": W.astype(np.float32), **{f"{n}_{k}": v.astype(np.float32) for k, v in c.items()}})
    F = [t for f in F for t in ([f] if len(f) <= 4 else [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)])]; pon("tunica", P, F, W, **ca); lv, lf = asentar_tinta(li, P, F, GROSOR_TUNICA); pon("tunica_tinta", lv, lf, copiar(lv, lf, P, W, 8))
    (vu, cai), lm = manto((P, F)); usa = sorted({i for c in cai[1] for i in c}); q = {a: b for b, a in enumerate(usa)}; cai = (cai[0][usa], [tuple(q[i] for i in c) for c in cai[1]], {k: v[usa] for k, v in cai[2].items()}); Pm, Fm = junta([vu[:2], cai[:2]]); Wr = sin_brazo(W, gs); Wl = sin_brazo(Wr, gs, "L"); Wm = np.concatenate([copiar(vu[0], vu[1], P, Wl, 80), copiar(cai[0], cai[1], P, Wr, 80)]); pon("manto", Pm, Fm, Wm, **{k: np.concatenate([vu[2][k], cai[2][k]]) for k in vu[2]}); lv, lf = asentar_tinta(lm, Pm, Fm, GROSOR_MANTO); pon("manto_tinta", lv, lf, copiar(lv, lf, Pm, Wm, 0)); print("ROPA manto", len(Pm), "vértices", flush=True)
    c, f = cingulo((P, F), junta([(P, F), (Pm, Fm)])); c, surco = c[:, :3], c[:, 3]; j = gs.index("pelvis"); Wx = np.eye(len(gs))[j]; pon("cuerda", c, f, np.broadcast_to(Wx, (len(c), len(gs))).copy(), sombra=surco); lc, fc = junta(tinta_en(BVHTree.FromPolygons([Vector(v) for v in Pc], Fc), CUELLO, -1, .0008)); pon("cuello_tinta", lc, fc, copiar(lc, fc, Pc, Wt, 0)); print("ROPA cuerda", len(c), "vértices", flush=True)
    np.savez_compressed(sal, huesos=np.array(gs), **D); print("ROPA guardada en", sal)


if __name__ == "__main__": main()
