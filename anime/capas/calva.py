"""Cabeza calva, cuello y hombros de Jesús: la malla anatómica del cuerpo deformada hasta que sus contornos caen sobre los dibujos.

    blender -b --factory-startup -P capas/calva.py -- --salida construido/calva.npz

Trabaja en los ejes de cabeza.py: x hacia la derecha del dibujo, y hacia abajo desde el iris, z hacia quien mira, en píxeles del dibujo de frente (0,6 mm).
Las cámaras F, A y B son las de medidas/cara.json; la del perfil P solo tiene escala, y su origen se resuelve durante el ajuste.
"""
import json, math, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [ANIME, os.path.join(ANIME, "medidas")]
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import cabeza as K, cuerpo as C, resolver_cara as RC

U, OY, OZ = K.U, K.OJO_Y, K.OJO_Z
a_q = lambda P: np.stack([P[:, 0] / U, (OZ - P[:, 2]) / U, (OY - P[:, 1]) / U], 1)
a_mundo = K.mundo
paso, campana = K.paso, K.campana
CAM = json.load(open(os.path.join(ANIME, "medidas/cara.json")))["camaras"]
ESC_P = .504   # escala del perfil respecto al frente, por la altura de coronilla, ojos, boca y barba
OJO = (.0329, -.1218, 1.5737, .0139)   # centro y radio del ojo de la malla de partida


def camaras(x0p=278.7):
    c = {v: (CAM[v][0], RC.giro(*CAM[v][1:4]), np.array(CAM[v][4:])) for v in "FAB"}
    c["P"] = (ESC_P, np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]), np.array([x0p, 255.0])); return c   # visto desde la derecha del personaje: la cara mira a la derecha del papel


# ---- malla de partida -------------------------------------------------------------------------------------------
def base():
    """Cuerpo entero con cabeza; el hueco de los párpados se cierra con una superficie suave (el ojo se dibuja encima)."""
    with bpy.data.libraries.load(C.BASE) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.asset_clear(); o.modifiers.clear(); o.parent = None; o.matrix_world = Matrix(); bm = bmesh.new(); bm.from_mesh(o.data)
    for s in (1, -1):
        ce = Vector((s * OJO[0], OJO[1], OJO[2])); q = [f for f in bm.faces if (f.calc_center_median() - ce).length < OJO[3] * 1.035 or ((f.calc_center_median() - ce).length < OJO[3] * 1.25 and f.calc_center_median().y > ce.y - OJO[3] * .35)]; bmesh.ops.delete(bm, geom=q, context="FACES")
        cer = [e for e in bm.edges if e.is_boundary and (e.verts[0].co - ce).length < OJO[3] * 1.8]; lazos = []; quedan = set(cer)
        while quedan:
            e = quedan.pop(); l = [e.verts[0], e.verts[1]]
            while True:
                n = next((k for k in l[-1].link_edges if k in quedan), None)
                if not n: break
                quedan.discard(n); l.append(n.other_vert(l[-1]))
            lazos.append(l[:-1] if l[0] is l[-1] else l)
        l = max(lazos, key=len); print("CALVA borde del ojo", len(l), "de", [len(k) for k in lazos]); m = sum((v.co for v in l), Vector()) / len(l); ant = l
        for k in (.72, .44, .18):
            an = []
            for v in l: p = m + (v.co - m) * k; an.append(bm.verts.new(p + Vector((0, -.0016 * (1 - k * k), 0))))
            for i in range(len(l)): j = (i + 1) % len(l); bm.faces.new((ant[i], ant[j], an[j], an[i]))
            ant = an
        c = bm.verts.new(m + Vector((0, -.0018, 0)))
        for i in range(len(l)): bm.faces.new((ant[i], ant[(i + 1) % len(l)], c))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); vistos = set(); islas = []
    for v in bm.verts:
        if v in vistos: continue
        pila, isla = [v], []; vistos.add(v)
        while pila:
            q = pila.pop(); isla.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in vistos: vistos.add(w); pila.append(w)
        islas.append(isla)
    for i in sorted(islas, key=len)[:-1]: bmesh.ops.delete(bm, geom=i, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); me = o.data; P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P); return P.reshape(-1, 3), [tuple(p.vertices) for p in me.polygons]


# ---- álgebra ------------------------------------------------------------------------------------------------------
class Malla:
    def __init__(s, P, F):
        s.F = F; s.n = len(P); E = set(); T = []
        for f in F:
            T += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
            for a, b in zip(f, f[1:] + f[:1]): E.add((min(a, b), max(a, b)))
        s.E = np.array(sorted(E)); s.T = np.array(T); s.gr = np.bincount(s.E.ravel(), minlength=s.n).astype(float); kd = KDTree(s.n)
        for i, p in enumerate(P): kd.insert(p, i)
        kd.balance(); s.esp = np.array([kd.find((-p[0], p[1], p[2]))[1] for p in P])
    def suma(s, i, X): return np.stack([np.bincount(i, X[:, k], s.n) for k in range(3)], 1)
    def L(s, X): a, b = s.E.T; return (s.suma(a, X[b]) + s.suma(b, X[a])) / s.gr[:, None] - X
    def Lt(s, Y): Z = Y / s.gr[:, None]; a, b = s.E.T; return s.suma(a, Z[b]) + s.suma(b, Z[a]) - Y
    def normales(s, X):
        a, b, c = X[s.T].transpose(1, 0, 2); n = np.cross(b - a, c - a); N = sum(s.suma(s.T[:, k], n) for k in range(3)); return -N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)   # los ejes del dibujo son un reflejo del mundo: hacia fuera es al revés
    def espejar(s, D): return .5 * (D + D[s.esp] * np.array([-1, 1, 1]))


def resolver(m, filas, lam, ancla, D0, rig, its=220):
    """min Σ w (Σ b_k d_k·g − r)² + λ |L d|² + Σ ancla |d|²  por gradiente conjugado."""
    I, B, Gd, r, w = filas; at = lambda v: sum(m.suma(I[:, k], (w * B[:, k] * v)[:, None] * Gd) for k in range(I.shape[1])); ax = lambda X: sum(B[:, k] * (X[I[:, k]] * Gd).sum(1) for k in range(I.shape[1]))
    A = lambda X: at(ax(X)) + lam * m.Lt(rig[:, None] * m.L(X)) + ancla[:, None] * X
    dg = ancla[:, None] + lam * 1.3 * rig[:, None] + sum(m.suma(I[:, k], (w * B[:, k] ** 2)[:, None] * Gd ** 2) for k in range(I.shape[1])); X = D0.copy(); R = at(r) - A(X); Z = R / dg; p = Z.copy(); rz = (R * Z).sum()
    for _ in range(its):
        q = A(p); al = rz / (p * q).sum(); X += al * p; R -= al * q; Z = R / dg; n = (R * Z).sum()
        if n < 1e-9 * max(1, rz) and n < 1e-6: break
        p = Z + n / rz * p; rz = n
    return X


# ---- rasgos -------------------------------------------------------------------------------------------------------
# punto de la malla de partida, en metros (x, y, z), y dónde está en cada dibujo. D = derecha del dibujo de frente (izquierda del personaje, x > 0), I = izquierda, C = eje
_o = RC.P; RC_PUNTOS = json.load(open(os.path.join(ANIME, "medidas/cara.json")))["puntos"]
RASGOS = {
    "ojo fuera": ((.0468, -.122, 1.5725), _o["ojo fuera"], 1), "ojo dentro": ((.0188, -.130, 1.5703), _o["ojo dentro"], 1), "iris": ((.0329, -.1365, 1.5737), _o["iris"], .25),
    "base nariz": ((0, -.158, 1.5305), _o["base nariz"], 1), "aleta": ((.0193, -.139, 1.5375), _o["aleta"], .6), "comisura": ((.0287, -.133, 1.5015), _o["comisura"], 1), "boca": ((0, -.1515, 1.5027), _o["boca"], 1),
    "bajo el labio": ((0, -.1484, 1.4897), {"F": {"C": (280, 431)}, "A": {"C": (899, 436)}, "B": {"C": (1280, 430)}}, .8), "labio de arriba": ((0, -.1551, 1.5088), {"F": {"C": (280, 408)}, "A": {"C": (901, 414.5)}, "B": {"C": (1272, 407)}}, .4),
    "oreja arriba": ((.083, -.036, 1.5795), {"F": {"I": (150, 264), "D": (404, 264)}, "A": {"I": (706, 283)}, "B": {"D": (1458, 271)}}, .4), "lóbulo": ((.0755, -.046, 1.5262), {"F": {"I": (170, 354), "D": (384, 354)}, "A": {"I": (733, 369)}, "B": {"D": (1431, 359.5)}}, .4),
    "oreja delante": ((.0765, -.0475, 1.5685), {"A": {"I": (729, 298)}, "B": {"D": (1438, 284)}}, .7),
}
# contornos interiores: la forma tapa lo que tiene detrás. Puntos en orden, con la figura a la derecha del trazo según se avanza
INTERIOR = {
    "F": [[(374, 402), (370, 409), (360, 422), (340, 446), (320, 470), (310, 478), (300, 482), (280, 484), (260, 482), (250, 478), (240, 470), (220, 448), (200, 424), (187, 408), (182, 400)]],
    "A": [[(919, 455), (915, 470), (905, 480), (890, 485), (876, 488), (862, 485), (850, 477), (830, 465), (800, 450), (780, 438), (766, 428), (760, 420), (752, 400), (747, 380), (743, 367)], [(909, 310), (913, 325), (917, 345), (923, 365), (927, 378), (922, 388), (906, 392)]],
    "B": [[(1424, 360), (1421, 375), (1417, 395), (1410, 410), (1400, 421), (1380, 437), (1360, 450), (1340, 462), (1320, 475), (1305, 482), (1295, 483.5), (1280, 482), (1262, 477), (1254, 468), (1250, 458)], [(1271, 381), (1262, 380), (1254, 375), (1249, 366), (1253, 355), (1258, 338), (1262, 315), (1266, 298)]]}


TRAZO = 2.5   # grosor de la línea dibujada: la piel acaba en su borde de dentro y el contorno de la malla ocupa el resto
CORONILLA = 4.7   # el dibujo de frente tiene la coronilla 9,4 px más baja que los de tres cuartos: se reparte a medias


def objetivos():
    """Contornos de cada vista: (x, y, normal hacia fuera, peso)."""
    C_ = json.load(open(os.path.join(AQUI, "contornos.json"))); sal = {}
    for v in "FABP":
        q = np.array(C_[v]); x, y = q[:, 0], q[:, 1]; w = np.ones(len(q))
        if v == "A": w[(y > 442) & (x < 740)] = 0; w[(y > 446) & (x > 921)] = 0
        if v == "B": w[(y > 430) & (x > 1400)] = 0; w[(y > 460) & (x < 1251)] = 0
        if v == "F": w[(y > 540)] = .5
        if v != "P": q[:, :2] += q[:, 2:4] * (-TRAZO + (CORONILLA if v == "F" else -CORONILLA) * paso(-q[:, 3], .35, 1.0) * (y < 260))[:, None]
        if v == "P": w[(y < 208) | (y > 295)] = 0; w *= .6
        q = np.c_[q, w][w > 0]
        for n_, tr in enumerate(INTERIOR.get(v, [])):
            c = K.catmull(tr, 60); d = np.gradient(c, axis=0); n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); c = c - n * TRAZO / 2; q = np.r_[q, np.c_[c, n, np.full(len(c), 2.5 if n_ else .8)]]
        sal[v] = q
    return sal


def generador(m, X, N, cam):
    """Puntos de la malla donde la superficie se vuelve de perfil para esa cámara: aristas (i, j), peso b y normal 2D."""
    s, M, t = cam; f = N @ M[2]; a, b = m.E.T; k = f[a] * f[b] < 0; a, b = a[k], b[k]; u = f[a] / (f[a] - f[b]); p = X[a] * (1 - u)[:, None] + X[b] * u[:, None]; n = N[a] * (1 - u)[:, None] + N[b] * u[:, None]; q = p @ M.T; nn = (n @ M.T)[:, :2]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); return a, b, u, s * q[:, :2] + t, nn


def alisar(m, X, libre, its=400):
    """Superficie de mínima curvatura en los vértices «libre», unida con suavidad a los de alrededor."""
    f = libre[:, None].astype(float); A = lambda Y: f * m.Lt(m.L(f * Y)) + 1e-9 * Y; R = -f * m.Lt(m.L(X * (1 - f))) - A(f * X); Y = f * X; p = R.copy(); rr = (R * R).sum()
    for _ in range(its):
        q = A(p); al = rr / max((p * q).sum(), 1e-30); Y += al * p; R -= al * q; n = (R * R).sum()
        if n < 1e-10: break
        p = R + n / rr * p; rr = n
    return X * (1 - f) + Y


def cavidades(P, m):
    """Vértices escondidos dentro de la boca y de la nariz: casi ninguna dirección sale al aire."""
    b = BVHTree.FromPolygons([Vector(p) for p in P], m.F); N = -m.normales(P * [1, 1, 1]); i = np.arange(90) + .5; f = np.arccos(1 - 2 * i / 90); g = math.pi * (1 + 5 ** .5) * i; di = np.stack([np.cos(g) * np.sin(f), np.sin(g) * np.sin(f), np.cos(f)], 1); c = np.zeros(m.n, bool)
    for k in np.where((P[:, 2] > 1.47) & (P[:, 2] < 1.56) & (P[:, 1] < -.045) & (np.abs(P[:, 0]) < .04))[0]: o = Vector(P[k] + N[k] * 2e-4); c[k] = sum(b.ray_cast(o, Vector(d), .4)[0] is None for d in di if d @ N[k] > 0) < 6
    a, e = m.E.T; r = c.copy(); r[a[c[e]]] = True; r[e[c[a]]] = True; return r


def tapar(m, X, c, its=500):
    """Tapa las cavidades con una membrana tensa."""
    X = X.copy()
    for _ in range(its): X[c] = (X + .95 * m.L(X))[c]
    return X


def placa(p, v, q, suave=0.0):
    """Superficie de placa fina z = f(x, y) que pasa por los puntos p con valores v, evaluada en q."""
    k = lambda a, b: (lambda r2: r2 * np.log(r2 + 1e-9))(((a[:, None] - b[None]) ** 2).sum(2)); n = len(p); A = np.zeros((n + 3, n + 3)); A[:n, :n] = k(p, p) + np.diag(np.broadcast_to(suave, n)); A[:n, n:] = np.c_[np.ones(n), p]; A[n:, :n] = A[:n, n:].T; c = np.linalg.solve(A, np.r_[v, 0, 0, 0]); return k(q, p) @ c[:n] + np.c_[np.ones(len(q)), q] @ c[n:]


def alisar_ojos(m, X, P):
    """Los párpados modelados se cambian por una superficie lisa que pasa por el borde de la cuenca, los rabillos y el iris: la forma del ojo la ponen las tiras."""
    X = X.copy(); T3 = {k: RC_PUNTOS[k] for k in ("ojo fuera", "ojo dentro", "iris")}
    for s in (1, -1):
        r = np.sqrt(((s * P[:, 0] - .0333) / .0215) ** 2 + ((P[:, 2] - 1.5735) / .0128) ** 2); f = (P[:, 1] < -.095) & (s * P[:, 0] > .004); den = f & (r < 1); an = f & (r >= 1) & (r < 1.5); u = X[an]; k_ = np.array([[s * a[0], a[1], a[2]] for a in T3.values()])
        # dentro, las posiciones (x, y) se relajan para que no queden pliegues y la profundidad sale de la placa
        for _ in range(300): X[den] = (X + .9 * m.L(X))[den]
        X[den, 2] = placa(np.r_[u[:, :2], k_[:, :2]], np.r_[u[:, 2], k_[:, 2]], X[den, :2], 2.0)
    return X


def alisar_boca(m, X, P, cav):
    """Los labios son una superficie lisa, sin surco ni comisuras hundidas: la raya de la boca la pone una tira y el resto, la tinta."""
    X = X.copy(); cb = cav & (P[:, 2] < 1.515); r = np.sqrt((X[:, 0] / 70) ** 2 + ((X[:, 1] - 116) / 19) ** 2); f = (X[:, 2] > -60) & (P[:, 1] < -.09) & (P[:, 2] < 1.525); den = (f & (r < 1)) | cb; an = f & ~cb & (r >= 1) & (r < 1.5); Z0 = X[:, 2].copy(); XY = X[:, :2].copy()
    for _ in range(600): X[den] = (X + .9 * m.L(X))[den]
    lab = f & ~cb & (r < 1); lab[lab] = [Z0[i] >= Z0[lab & (np.hypot(*(XY - XY[i]).T) < 3)].max() - 1.0 for i in np.where(lab)[0]]   # solo la piel que se ve de frente
    c = np.array(RC_PUNTOS["comisura"]); b = np.array(RC_PUNTOS["boca"]); fijos = np.array([c, c * [-1, 1, 1], (c + b * [1, 1, 1]) / 2 + [0, 0, 2.5], ((c + b) / 2 + [0, 0, 2.5]) * [-1, 1, 1], b])   # la raya de la boca, resuelta con los tres dibujos
    p = np.r_[XY[an], XY[lab], fijos[:, :2]]; X[den, 2] = placa(p, np.r_[Z0[an], Z0[lab], fijos[:, 2]], X[den, :2], np.r_[np.full(an.sum(), 5.0), np.full(lab.sum(), 4000.0), np.full(len(fijos), 5.0)]); return X


def ajustar(P, F, traza=True):
    m = Malla(P, F); cav = cavidades(P, m); print("CALVA cavidades", cav.sum(), "vértices"); Q = tapar(m, a_q(P), cav); obj = objetivos(); kd = KDTree(len(P))
    for i, p in enumerate(P): kd.insert(p, i)
    kd.balance(); ras = []
    for n, (p, d, w) in RASGOS.items():
        for v, l in d.items():
            for lado, xy in l.items(): ras.append((n, v, kd.find((p[0] * {"D": 1, "I": -1, "C": 0}[lado], p[1], p[2]))[1], xy, w))
    # arranque: escala y traslación por ejes de la cabeza entera, que se apagan hacia el pecho
    cam = camaras(); A, r = [], []
    for n, v, i, xy, w in ras:
        s, M, t = cam[v]; q = Q[i]
        for e in (0, 1): A.append(np.r_[s * M[e] * q, s * M[e]] * w); r.append((xy[e] - t[e]) * w)
    A += [[2000, 0, -2000, 0, 0, 0]]; r += [0]; sol = np.linalg.lstsq(np.array(A), np.array(r), rcond=None)[0]; k = paso(P[:, 2], 1.36, 1.47)[:, None]; X0 = Q + k * (Q * sol[:3] + sol[3:] - Q); print("CALVA arranque: escalas", sol[:3].round(3), "traslado", sol[3:].round(1))
    ancla = 1e-4 + 5.0 * paso(P[:, 2], 1.36, 1.30) + 3.0 * paso(np.abs(P[:, 0]), .19, .23); D = np.zeros_like(X0); x0p = None
    ore = campana(np.abs(P[:, 0]) - .083, 0, .012) * campana(P[:, 1], -.035, .028) * campana(P[:, 2], 1.553, .036)
    rig = 1 + 60 * np.maximum(paso(P[:, 2], 1.592, 1.622), paso(P[:, 2], 1.49, 1.53) * paso(P[:, 1], -.055, -.02)) * (1 - np.clip(1.6 * ore, 0, 1))   # el cráneo se mueve entero, sin crestas; la cara y las orejas, no
    # el interior de la boca y de la nariz sigue a la piel: no participa en los contornos
    for it, (lam, radio, wr, sim) in enumerate([(400, 34, 4, 1), (400, 30, 4, 1), (200, 28, 4, 1), (100, 26, 3, 1), (50, 24, 3, 1), (25, 22, 2, 1), (15, 20, 2, 1), (10, 20, 2, 1), (8, 18, 2, 1), (6, 18, 2, 1), (5, 16, 2, 1), (5, 16, 2, 1), (4, 16, 2, 1), (4, 16, 2, 1), (4, 14, 2, 0), (4, 14, 2, 0), (4, 14, 2, 0)]):
        X = X0 + D; N = m.normales(X); cam = camaras(x0p if x0p is not None else 262.0); I, B, G, r, w = [], [], [], [], []; err = {}
        for v, q in obj.items():
            a, b, u, p, nn = generador(m, X, N, cam[v]); 
            if v == "P" and x0p is None:   # origen del perfil: el que centra las diferencias
                o_ = [];
                for c in q: k_ = np.abs(p[:, 1] - c[1]) < 2.5; k_ &= nn[:, 0] > .3; o_ += [c[0] - p[k_, 0].max()] if k_.any() else []
                p = p + [np.median(o_), 0]; cam[v][2][0] += np.median(o_)
            d2 = ((p[None] - q[:, None, :2]) ** 2).sum(2); al = nn @ q[:, 2:4].T; d2 = d2.T + (1 - al) * 120; d2[al < .55] = 1e9; j = d2.argmin(0); di = np.sqrt(((p[j] - q[:, :2]) ** 2).sum(1)); ok = (d2[j, np.arange(len(q))] < 1e8) & (di < radio); s, M, t = cam[v]; g = s * (q[:, 2:3] * M[0] + q[:, 3:4] * M[1]); e = ((q[:, :2] - p[j]) * q[:, 2:4]).sum(1); err[v] = (np.abs(e[ok]).mean(), np.percentile(np.abs(e[ok]), 95), 1 - ok.mean())
            jj = j[ok]; I.append(np.stack([a[jj], b[jj]], 1)); B.append(np.stack([1 - u[jj], u[jj]], 1)); G.append(g[ok]); base_ = (D[a[jj]] * g[ok]).sum(1) * (1 - u[jj]) + (D[b[jj]] * g[ok]).sum(1) * u[jj]; r.append(e[ok] + base_); w.append(q[ok, 4] * (300 / len(q)) ** .5)
            if v == "P": x0p = cam[v][2][0] + float(np.median(q[ok, 0] - p[jj, 0])) * .5
        er = []
        for n, v, i, xy, wn in ras:
            s, M, t = cam[v]; q = s * M[:2] @ X[i] + t
            for e_ in (0, 1): I.append([[i, i]]); B.append([[1., 0.]]); G.append([s * M[e_]]); r.append([xy[e_] - q[e_] + s * M[e_] @ D[i]]); w.append([wn * wr])
            er.append(math.hypot(xy[0] - q[0], xy[1] - q[1]))
        filas = (np.concatenate(I).astype(int), np.concatenate(B), np.concatenate(G), np.concatenate(r), np.concatenate(w)); D = resolver(m, filas, lam, ancla, D, rig); si = 1.0 if sim else np.clip(2.5 * ore, 0, 1)[:, None]; D = m.espejar(D) * si + D * (1 - si)   # la cara acaba asimétrica como el dibujo; las orejas, iguales
        if traza: print("CALVA", it, "contorno medio/p95/sin pareja", {k_: tuple(round(float(x), 2) for x in e) for k_, e in err.items()}, "rasgos %.2f" % np.mean(er), "perfil x0", round(x0p, 1), flush=True)
    X = alisar_boca(m, tapar(m, alisar_ojos(m, X0 + D, P), cav), P, cav)
    nariz = cav & (P[:, 2] > 1.515); a, e = m.E.T
    for _ in range(2): nariz[a[nariz[e]]] = True; nariz[e[nariz[a]]] = True
    X = alisar(m, X, nariz, 900)   # sin agujeros de nariz: los pone la tinta
    cam = camaras(x0p); peor = sorted(((round(math.hypot(*(cam[v][0] * cam[v][1][:2] @ X[i] + cam[v][2] - np.array(xy))), 1), n, v) for n, v, i, xy, _ in ras), reverse=True)[:8]; print("CALVA rasgos más lejos (px)", peor); return X, x0p, m


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); P, F = base(); print("CALVA malla", len(P), "vértices", round(time.time() - t, 1), "s"); X, x0p, m = ajustar(P, F); W = a_mundo(X)
    sal = os.path.abspath(A[A.index("--salida") + 1] if "--salida" in A else "calva.npz"); np.savez_compressed(sal, v=W.astype(np.float32), v0=P.astype(np.float32), f=np.array([list(f) + [-1] * (4 - len(f)) for f in F if len(f) <= 4]), x0p=x0p); print("CALVA guardada", sal, round(time.time() - t, 1), "s")
