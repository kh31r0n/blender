"""La superficie de la melena, ajustada a los contornos de las seis vistas.

    blender -b --factory-startup -P capas/melena.py -- --salida construido/melena.npz

Una sola malla abierta, de la cortina derecha a la izquierda pasando por la nuca: u va de borde a borde y v, de la raya a más abajo de las puntas.
Arranca de las guías de cabeza.py y se deforma con el mismo ajuste que la cabeza (calva.resolver). Las puntas las recorta después peinar.py con las máscaras de los dibujos.
"""
import json, math, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [AQUI, ANIME, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import cabeza as K, calva as CA, vistas as V

NU, NV = 56, 100   # muestras por lado (u) y a lo largo (v)
# las guías se alargan por debajo de las puntas; el recorte viene después
BAJO = [[(122, 262, -84), (130, 308, -72), (134, 345, -66)], [(142, 300, -78), (146, 335, -72), (148, 365, -70)], [(156, 290, -98), (160, 330, -92), (161, 370, -90)], [(168, 210, -214), (166, 280, -205), (160, 370, -196)], [(140, 260, -236), (134, 310, -246), (124, 372, -254)], [(0, 280, -258), (0, 330, -272), (0, 385, -282)]]
# borde delantero de la cortina, trazado en cada dibujo (R = derecha del personaje, x < 0). Varios tramos: donde lo tapa la oreja no se ve
_FR = [(280, 169), (262, 152), (250, 142), (240, 137), (230, 139), (219, 148), (211, 160), (205, 176), (198, 195), (192, 215), (186, 235), (178, 252), (168, 266), (157, 278), (148, 288)]
_CL = [[(127, 185), (131, 200), (138, 220), (147, 238), (160, 250), (170, 254), (190, 266), (205, 279), (215, 290)], [(214, 300), (212, 320), (212, 350), (210, 380), (205, 400), (195, 415), (185, 427), (176, 442)]]
PESO_BORDE = {"F": 1.2, "A": 1.2, "B": 1.2, "C": .5, "D": .5}
BORDE = {("F", "R"): [_FR], ("F", "L"): [[(560 - x, y) for x, y in _FR]],
         ("A", "R"): [[(895, 186), (880, 167), (862, 156), (850, 162), (840, 178), (832, 190), (826, 205), (820, 225), (812, 248), (800, 270), (785, 285), (765, 300), (755, 306), (735, 315), (715, 325), (701, 336)], [(738, 375), (739, 405), (741, 430), (746, 455), (757, 475), (768, 495), (776, 520)]],
         ("A", "L"): [[(895, 186), (910, 168), (933, 146), (945, 156), (953, 175), (960, 200), (965, 225), (968, 250), (962, 275), (950, 295)]],
         ("B", "L"): [[(1279, 171), (1295, 150), (1316, 138), (1332, 147), (1350, 172), (1360, 195), (1368, 220), (1376, 245), (1384, 268), (1395, 285), (1410, 297), (1433, 305), (1450, 313), (1464, 321)], [(1428, 380), (1427, 410), (1422, 440), (1412, 465), (1404, 485), (1400, 505)]],
         ("B", "R"): [[(1279, 171), (1262, 150), (1240, 137), (1222, 158), (1212, 185), (1205, 215), (1200, 245), (1203, 268), (1213, 290)]],
         ("C", "L"): _CL, ("D", "R"): [[(V.ANCHO - x, y) for x, y in l] for l in _CL]}
PESO = {"F": 1.0, "A": 1.0, "B": 1.0, "C": .8, "N": .5, "D": .8, "P": .5}
PERFIL = [(280, 152), (262, 145), (240, 140), (200, 137), (170, 143), (152, 157), (138, 173), (126, 196), (119, 225), (117, 250), (116, 280), (115, 305), (114, 322)]   # la espalda del pelo en la hoja de perfil, sin la hebra ni el vuelo

# por fuera de estas líneas no puede asomar nada (donde el contorno del dibujo ya son puntas): puntos y hacia dónde es fuera
LIMITE = {"F": [([(130, 410), (126, 450), (126, 490), (134, 540)], (-1, 0)), ([(430, 410), (434, 450), (434, 490), (426, 540)], (1, 0))], "A": [([(652, 415), (643, 450), (639, 490), (640, 530)], (-1, 0))], "B": [([(1500, 410), (1508, 450), (1518, 480), (1520, 520)], (1, 0))],
          "C": [([(408, 385), (414, 420), (412, 460), (400, 500), (380, 530)], (1, 0))], "N": [([(934, 385), (932, 400), (905, 415), (900, 432)], (1, 0)), ([(683, 385), (685, 400), (712, 415), (717, 432)], (-1, 0))]}
LIMITE["D"] = [([(V.ANCHO - x, y) for x, y in LIMITE["C"][0][0]], (-1, 0))]

# por detrás de la oreja el borde no se ve entero: puntos que cuadran a la vez en los tres cuartos de delante y de atrás (|x|, y, z)
TRAS_OREJA = [(136, -14, -140), (137, 20, -151), (130, 60, -147), (117, 100, -129), (108, 140, -114)]

# hasta dónde llega el pelo hacia la cara en esos dibujos: (y, posición de lado a lado); la diagonal de la cortina que cruza la oreja
OREJA = [(-34, -30), (-26, 3), (-4, 44), (26, 78), (50, 81), (110, 0)]


def tras_oreja(P):
    """Cuánto le falta a cada punto para dejar ver la oreja desde los tres cuartos de espalda, y hacia dónde moverlo."""
    s = np.sign(P[:, 0]); g = np.stack([-.396 * s, 0 * s, -.918 * np.ones(len(P))], 1); y = P[:, 1]; f = np.interp(y, *np.array(OREJA).T) - (P * g).sum(1); return np.maximum(f, 0) * (np.abs(P[:, 0]) > 95) * (y > -34) * (y < 110), g


def partida():
    """Superficie de las guías alargadas: (2·NU−1) × NV puntos."""
    G = [np.r_[g, np.array(b, float)] for g, b in zip(K.GUIAS, BAJO)]; C = np.stack([K.catmull(g, NV * 4) for g in G]); L = []
    for c in C:   # reparto por longitud
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; L.append(np.stack([np.interp(np.linspace(0, s[-1], NV), s, c[:, k]) for k in range(3)], 1))
    L = np.array(L); L[..., 2] -= 11 * CA.paso(L[..., 1], -205, -150) * CA.paso(L[..., 0], 70, 10) * CA.paso(L[..., 2], 0, 22)   # el perfil lleva la raya más atrás que los tres cuartos: término medio
    m = len(L) - 1; ex = np.concatenate([2 * L[:1] - L[1:2], L, L[-2:-1] * [-1, 1, 1]]); u = np.linspace(0, 1, NU) * m; j = np.clip(u.astype(int), 0, m - 1); t = (u - j)[:, None, None]; p, q, r, s = ex[j], ex[j + 1], ex[j + 2], ex[j + 3]
    S = .5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3); S[-1, :, 0] = 0; R = S * [-1, 1, 1]; return np.concatenate([R, S[-2::-1]])


def caras(nu, nv): i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij"); k = i * nv + j; return np.stack([k, k + 1, k + nv + 1, k + nv], -1).reshape(-1, 4)


def contornos():
    C = json.load(open(os.path.join(AQUI, "contornos_pelo.json"))); sal = {}
    for v, q in C.items():
        q = np.array(q); x, y = q[:, 0], q[:, 1]; w = np.full(len(q), PESO[v]); den = {"F": (x > 140) & (x < 420) & (y > 120), "A": (x > 698) & (x < 947) & (y > 145), "B": (x > 1206) & (x < 1468) & (y > 130)}.get(v, np.zeros(len(q), bool)); den |= {"A": (x > 800) & (y > 130) & (q[:, 2] < -.2), "B": (x < 1350) & (y > 130) & (q[:, 2] > .2)}.get(v, den); w[den | (y > (418 if v in "FAB" else 392))] = 0; w[(y < 100)] *= 1.6 if v in "FAB" else .3; q[:, :2] -= q[:, 2:] * (CA.TRAZO + 5 * CA.paso(y, 240, 330) * (1 if v in "FAB" else .77))[:, None];
        sal[v] = np.c_[q, w][w > 0]
    l = np.array(PERFIL, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]; t = np.arange(0, s[-1], 1.5); l = np.stack([np.interp(t, s, l[:, k]) for k in (0, 1)], 1); d = np.gradient(l, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([d[:, 1], -d[:, 0]], 1); n *= np.sign(-n[-1, 0]); sal["P"] = np.c_[l - n * CA.TRAZO * .5, n, np.full(len(l), PESO["P"])]; return sal


def choques(X, b, margen):
    """Puntos dentro del cuerpo o demasiado cerca: índice, dirección de salida y cuánto les falta."""
    sal = []
    for i, p in enumerate(X):
        c, n, _, d = b.find_nearest(Vector(p)); n = -n; s = (Vector(p) - c).dot(n)   # las normales salen al revés: los ejes del dibujo son un reflejo
        if s < margen and (s < 0 or d < margen) and d < 90: sal.append((i, *n, margen - s))
    return np.array(sal).reshape(-1, 5)


def ajustar(traza=True):
    S0 = partida(); nu, nv = S0.shape[:2]; X0 = S0.reshape(-1, 3); F = caras(nu, nv); m = CA.Malla(X0, [tuple(f) for f in F.tolist()]); N = m.normales(X0); cen = np.array([0, 0, -130.]); sig = np.sign(np.median(((X0 - cen) * N).sum(1))); print("MELENA vértices", len(X0), "signo", sig); cam = V.camaras(); obj = contornos(); D = np.zeros_like(X0)
    z = np.load(os.path.join(ANIME, "construido/calva.npz")); cu = CA.a_q(z["v"].astype(float)); cuerpo = BVHTree.FromPolygons([Vector(p) for p in cu], [tuple(int(i) for i in f if i >= 0) for f in z["f"]]); ancla = np.full(len(X0), 1e-3); idx = np.arange(nu * nv).reshape(nu, nv); ancla[idx[:, 0]] = 400; bor = {"R": idx[0], "L": idx[-1]}; rig = np.ones(len(X0)); tr = {k: [np.concatenate([a + (b - a) * np.linspace(0, 1, 5, endpoint=False)[:, None] for a, b in zip(np.array(t[:-1], float), np.array(t[1:], float))]) for t in l] for k, l in BORDE.items()}
    for it, (lam, radio) in enumerate([(2000, 60), (2000, 50), (1200, 45), (800, 40), (500, 36), (300, 32), (200, 30), (140, 28), (100, 26), (60, 24), (40, 24), (28, 22), (24, 22), (40, 22)]):
        X = X0 + D; N = m.normales(X) * sig; I, B, G, r, w, err = [], [], [], [], [], {}
        for v, q in obj.items():
            a, b, u, p, nn = CA.generador(m, X, N, cam[v]); d2 = ((p[None] - q[:, None, :2]) ** 2).sum(2); al = nn @ q[:, 2:4].T; d2 = d2 + (1 - al.T) * 250; d2[al.T < .4] = 1e9
            j = d2.argmin(1); di = np.hypot(*(p[j] - q[:, :2]).T); ok = (d2[np.arange(len(q)), j] < 1e8) & (di < radio); s, M, t = cam[v]; g = s * (q[:, 2:3] * M[0] + q[:, 3:4] * M[1]); e = ((q[:, :2] - p[j]) * q[:, 2:4]).sum(1); err[v] = (np.abs(e[ok]).mean().round(1), np.percentile(np.abs(e[ok]), 95).round(1), round(1 - ok.mean(), 2)); jj = j[ok]
            I.append(np.stack([a[jj], b[jj]], 1)); B.append(np.stack([1 - u[jj], u[jj]], 1)); G.append(g[ok]); r.append(e[ok] + (D[a[jj]] * g[ok]).sum(1) * (1 - u[jj]) + (D[b[jj]] * g[ok]).sum(1) * u[jj]); w.append(q[ok, 4] * (250 / len(q)) ** .5)
        # lo que asoma por fuera del contorno, aunque no sea el pliegue más cercano, vuelve adentro
        fuera = 0
        for v, q in obj.items():
            s, M, t = cam[v]; P = s * X @ M.T[:, :2] + t; g_ = []
            for l, n in LIMITE.get(v, ()): l = np.array(l, float); y = np.arange(l[:, 1].min(), l[:, 1].max(), 4); g_.append(np.c_[np.interp(y, l[:, 1], l[:, 0]), y, np.tile(n, (len(y), 1)), np.full(len(y), PESO[v])])
            q = np.concatenate([q, *g_]) if v != "P" else q; d = P[None] - q[:, None, :2]; al = (d * q[:, None, 2:4]).sum(2); la = np.abs(d[..., 0] * q[:, None, 3] - d[..., 1] * q[:, None, 2]); al[(la > 4) | (al > 70)] = -1; j = al.argmax(1); e = al[np.arange(len(q)), j]; ok = e > 1.0; j, e, q = j[ok], e[ok], q[ok]; g = s * (q[:, 2:3] * M[0] + q[:, 3:4] * M[1]); fuera = max(fuera, e.max() if len(e) else 0)
            I.append(np.stack([j, j], 1)); B.append(np.tile([1.0, 0.0], (len(j), 1))); G.append(g); r.append(-e + (D[j] * g).sum(1)); w.append(q[:, 4] * 1.0)
        err["asoma"] = (round(float(fuera), 1),)
        eb = []
        for (v, lado), l in tr.items():
            s, M, t = cam[v]; k = bor[lado]; P = s * X[k] @ M.T[:, :2] + t; a, b = P[:-1], P[1:]; ab = b - a
            for q in l:
                h = np.clip(((q[:, None] - a[None]) * ab[None]).sum(2) / np.maximum((ab ** 2).sum(1), 1e-9)[None], 0, 1); c = a[None] + ab[None] * h[..., None]; d2 = ((q[:, None] - c) ** 2).sum(2); j = d2.argmin(1); n_ = np.arange(len(q)); c, h = c[n_, j], h[n_, j]; e = q - c; ok = np.hypot(*e.T) < radio * 1.6; eb.append(np.hypot(*e[ok].T).mean()); y = P[j]
                for ax in (0, 1): I.append(np.stack([k[j], k[j + 1]], 1)[ok]); B.append(np.stack([1 - h, h], 1)[ok]); g = np.tile(s * M[ax], (ok.sum(), 1)); G.append(g); r.append(e[ok, ax] + ((D[k[j]] * (1 - h)[:, None] + D[k[j + 1]] * h[:, None])[ok] * g).sum(1)); w.append(PESO_BORDE[v] * (1 - (.85 * CA.paso(np.hypot(*(q[ok] - q[0]).T), 45, 12) if v in "AB" and np.ptp(q[:, 1]) < 230 and len(q) > 40 else 0)) * np.ones(ok.sum()))
        if it >= 3:
            q = choques(X, cuerpo, 8.0); k = q[:, 0].astype(int); I.append(np.stack([k, k], 1)); B.append(np.tile([1.0, 0.0], (len(k), 1))); G.append(q[:, 1:4]); r.append(q[:, 4] + (D[k] * q[:, 1:4]).sum(1)); w.append(np.full(len(k), .5)); err["choques"] = (len(k),)
        e, g = tras_oreja(X); k = np.where(e > 0)[0]; I.append(np.stack([k, k], 1)); B.append(np.tile([1.0, 0.0], (len(k), 1))); G.append(g[k]); r.append(e[k] + (D[k] * g[k]).sum(1)); w.append(np.full(len(k), 1.0)); err["oreja"] = (len(k), round(float(e.max()), 1))
        for lado, sx in (("R", -1), ("L", 1)):
            for col in (0, 2, 4, 6):
              k = idx[col if sx < 0 else nu - 1 - col]; P = X[k]   # las columnas de al lado siguen hacia atrás, sin doblarse sobre la oreja
              for q in K.catmull(np.array(TRAS_OREJA, float), 14):
                if col and q[1] < 25: continue
                q = (q + col * np.array([1.6, 0, -4.2])) * [sx, 1, 1]; j = k[nv // 4 + np.abs(P[nv // 4:, 1] - q[1]).argmin()]
                for ax in range(3): I.append(np.array([[j, j]])); B.append(np.array([[1., 0]])); G.append(np.eye(3)[ax:ax + 1]); r.append(np.array([q[ax] - X0[j, ax]])); w.append(np.array([12.0 if col == 0 else 5.0]))
        D = CA.resolver(m, (np.concatenate(I).astype(int), np.concatenate(B), np.concatenate(G), np.concatenate(r), np.concatenate(w)), lam, ancla, D, rig, 260)
        if it < 12: d3 = D.reshape(nu, nv, 3); D = ((d3 + d3[::-1] * [-1, 1, 1]) / 2).reshape(-1, 3)   # los dibujos son casi un espejo: solo al final se separan los lados
        if traza and it % 3 == 1 or it == 13: print("MELENA", it, {k: tuple(float(x) for x in e) for k, e in err.items()}, "borde %.1f" % np.mean(eb), flush=True)
    return (X0 + D).reshape(nu, nv, 3), sig


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; t = time.time(); X, sig = ajustar(); sal = os.path.abspath(A[A.index("--salida") + 1] if "--salida" in A else os.path.join(ANIME, "construido/melena.npz")); np.savez_compressed(sal, x=X.astype(np.float32), sig=sig); print("MELENA guardada", sal, round(time.time() - t, 1), "s")
