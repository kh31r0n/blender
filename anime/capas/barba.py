"""Barba, bigote, patillas y cejas: superficies que salen de la piel, recortadas con las máscaras de los dibujos.

La barba es una malla esférica alrededor de la boca: radio de la piel + grueso, cerrada por debajo de la mandíbula, y ajustada a la silueta de los tres dibujos y del perfil.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [p for p in (AQUI, ANIME) if p not in sys.path]
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import cabeza as K, calva as CA, imagen as I, vistas as V

paso = CA.paso; C = np.array([0, 112, -75.]); NA, NE = 440, 300; A_, E0, E1 = 116, -86, 60
BAJA = [(0, 221), (20, 217), (45, 197), (70, 168), (90, 144), (116, 130)]   # hasta dónde baja la barba según el giro
GRUESO = [(0, 9), (45, 7), (75, 5), (116, 3.5)]
# silueta de abajo, sin los picos: puntos en cada hoja, de la patilla a la punta y vuelta
_F = [(176, 408), (186, 430), (198, 450), (214, 472), (232, 494), (250, 509), (266, 517), (280, 520)]
SILUETA = {"F": _F + [(560 - x, y) for x, y in _F[-2::-1]], "A": [(746, 418), (756, 436), (780, 459), (815, 484), (845, 501), (870, 512), (890, 519), (904, 522), (917, 508), (925, 480), (929, 452)],
           "B": [(1241, 470), (1245, 486), (1252, 502), (1264, 516), (1274, 520), (1300, 512), (1322, 502), (1345, 486), (1370, 467), (1392, 448), (1404, 436)], "P": [(302, 344), (300, 356), (294, 366), (284, 368), (268, 363), (250, 354), (230, 341), (212, 327)]}


def densa(l, paso_=2.5):
    l = np.array(l, float); q = K.catmull(np.c_[l, l[:, :1] * 0], 400)[:, :2]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, s[-1], paso_); q = np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([d[:, 1], -d[:, 0]], 1); m = q.mean(0) - [0, 60]; n *= np.sign(((q - m) * n).sum(1).mean()); return np.c_[q, n]


def distancia(laminas, v, Q, canal=3):
    """Distancia con signo (px) de cada punto al borde de la barba o la ceja en el dibujo v."""
    s, M, t = V.camaras()[v]; x0, y0, w, h = V.HOJA[v][1]; p = s * Q @ M.T[:, :2] + t - [x0, y0]; a = laminas[v]; return (I.muestrea(a[..., canal], p[:, 0] * 4 + 1.5, p[:, 1] * 4 + 1.5) * 255 - 128) / 127 * 21


def bvh(Q, F): return BVHTree.FromPolygons([Vector(p) for p in Q], F)


def normales(R):
    a, b = np.gradient(R, axis=0), np.gradient(R, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n * np.sign(np.median(((R - C) * n).sum(-1)))


def recorta(P, d, capas, F4):
    """Corta los triángulos de la malla por d = 0. P, d y capas (lista de campos por vértice) se interpolan en el corte."""
    T = np.concatenate([F4[:, [0, 1, 2]], F4[:, [0, 2, 3]]]); s = d > 0; k = s[T].sum(1); nuevos, mapa, sal = [], {}, T[k == 3].tolist(); n = len(P)
    def corte(a, b):
        q = (min(a, b), max(a, b))
        if q not in mapa: f = d[q[0]] / (d[q[0]] - d[q[1]]); mapa[q] = n + len(nuevos); nuevos.append((*q, f))
        return mapa[q]
    for t in T[(k == 1) | (k == 2)]:
        for r in range(3):
            a, b, c = t[r], t[(r + 1) % 3], t[(r + 2) % 3]
            if s[a] and not s[b] and not s[c]: sal.append((a, corte(a, b), corte(a, c))); break
            if not s[a] and s[b] and s[c]: x, y = corte(a, b), corte(a, c); sal += [(x, b, c), (x, c, y)]; break
    q = np.array(nuevos).reshape(-1, 3); a, b, f = q[:, 0].astype(int), q[:, 1].astype(int), q[:, 2]; mez = lambda X: np.concatenate([X, X[a] + (X[b] - X[a]) * (f[:, None] if X.ndim > 1 else f)]); X = [mez(P)] + [mez(c) for c in capas]; sal = np.array(sal, int); us, inv = np.unique(sal, return_inverse=True); return [x[us] for x in X], inv.reshape(-1, 3)


def piel_radial(b, al, ep):
    r = np.empty(al.shape)
    for i in np.ndindex(al.shape): a, e = np.radians(al[i]), np.radians(ep[i]); h = b.ray_cast(Vector(C), Vector((np.sin(a) * np.cos(e), -np.sin(e), np.cos(a) * np.cos(e))), 400); r[i] = h[3] if h[0] is not None else 400
    return r


def barba(b, laminas, traza=True):
    """b: BVH del busto en ejes del dibujo. Devuelve (puntos, normales, distancia al borde), caras."""
    al, ep = np.meshgrid(np.linspace(-A_, A_, NA), np.linspace(E0, E1, NE), indexing="ij"); r0 = piel_radial(b, al, ep); D = np.stack([np.sin(np.radians(al)) * np.cos(np.radians(ep)), -np.sin(np.radians(ep)), np.cos(np.radians(al)) * np.cos(np.radians(ep))], -1); g = np.interp(np.abs(al), *np.array(GRUESO, float).T) * (1 + .5 * paso(ep, 0, -30)); yb = np.interp(np.abs(al), *np.array(BAJA, float).T); tope = np.where(ep < -1, (yb - C[1]) / np.maximum(D[..., 1], 1e-3), 400); x, y = r0 + g, tope; k = 14; R = -k * np.log(np.exp(-x / k) + np.exp(-y / k)); R = np.where(ep < 2, R, x)
    # las orejas y el cuello no son barba: el radio no salta
    X0 = (C + D * R[..., None]).reshape(-1, 3); f = np.arange((NA - 1) * NE).reshape(NA - 1, NE)[:, :-1].ravel(); F4 = np.stack([f, f + 1, f + NE + 1, f + NE], 1); paso_a, paso_e = 6, 5; ia, ie = np.r_[np.arange(0, NA - 1, paso_a), NA - 1], np.r_[np.arange(0, NE - 1, paso_e), NE - 1]; G0 = X0.reshape(NA, NE, 3)[np.ix_(ia, ie)]; na, ne = G0.shape[:2]; q = np.arange((na - 1) * ne).reshape(na - 1, ne)[:, :-1].ravel(); m = CA.Malla(G0.reshape(-1, 3), [tuple(int(i) for i in t) for t in np.stack([q, q + 1, q + ne + 1, q + ne], 1)]); cam = V.camaras(); d = np.zeros((na * ne, 3)); sig = np.sign(np.median(((G0.reshape(-1, 3) - C) * m.normales(G0.reshape(-1, 3))).sum(1))); obj = {v: densa(l) for v, l in SILUETA.items()}; obj["P"] = densa(SILUETA["P"], 1.3)
    eg = np.repeat(ep[0][ie][None], na, 0).ravel(); ancla = np.where(eg > -4, 3.0, .01); ancla[eg < -66] = 20; util = eg > -62
    for it, (lam, rad) in enumerate([(200, 60), (120, 50), (60, 40), (30, 34), (15, 30), (8, 26), (6, 22), (5, 20)]):
        X = G0.reshape(-1, 3) + d; N = m.normales(X) * sig; Il, Bl, Gl, rl, wl, err = [], [], [], [], [], {}
        for v, q in obj.items():
            s, M, t = cam[v]; q = np.c_[q[:, :2] - q[:, 2:] * CA.TRAZO * s, q[:, 2:]]; P = s * X @ M.T[:, :2] + t; dd = P[None] - q[:, None, :2]; a = (dd * q[:, None, 2:4]).sum(2); l = np.abs(dd[..., 0] * q[:, None, 3] - dd[..., 1] * q[:, None, 2]); a[(l > 7 * s) | (a > rad * s) | ~util[None]] = -1e9; j = a.argmax(1); e = -a[np.arange(len(q)), j]; ok = np.abs(e) < rad * s; g = s * (q[:, 2:3] * M[0] + q[:, 3:4] * M[1]); err[v] = (np.abs(e[ok]).mean() / s).round(1); Il.append(np.stack([j, j], 1)[ok]); Bl.append(np.tile([1., 0], (ok.sum(), 1))); Gl.append(g[ok]); rl.append(e[ok] + (d[j[ok]] * g[ok]).sum(1)); wl.append(np.full(ok.sum(), .5))
        d = CA.resolver(m, (np.concatenate(Il), np.concatenate(Bl), np.concatenate(Gl), np.concatenate(rl), np.concatenate(wl)), lam, ancla, d, np.ones(len(d)), 200)
    if traza: print("BARBA silueta (px)", {k: float(x) for k, x in err.items()})
    # lo aprendido en la malla gruesa pasa a la fina
    d = d.reshape(na, ne, 3); fa, fe = np.interp(np.arange(NA), ia, np.arange(na)), np.interp(np.arange(NE), ie, np.arange(ne)); a, e = np.minimum(fa.astype(int), na - 2), np.minimum(fe.astype(int), ne - 2); u, w = (fa - a)[:, None, None], (fe - e)[None, :, None]; df = d[a][:, e] * (1 - u) * (1 - w) + d[a + 1][:, e] * u * (1 - w) + d[a][:, e + 1] * (1 - u) * w + d[a + 1][:, e + 1] * u * w; X = X0.reshape(NA, NE, 3) + df; piel = C + D * np.minimum(r0, 300)[..., None]
    N = normales(X); Q = X.reshape(-1, 3); Nq = N.reshape(-1, 3); fr = {v: np.clip(Nq @ cam[v][1][2], .02, 1) ** 5 * (1 if v == "F" else (1.3 * (Q[:, 0] < 0) + .02 if v == "A" else 1.3 * (Q[:, 0] > 0) + .02)) for v in "FAB"}; tot = sum(fr.values()); ds = sum(fr[v] * distancia(laminas, v, Q) for v in "FAB") / tot; abajo = paso(ep, -6, -22).ravel() * paso(Q[:, 1], 128, 150); lad = paso(np.abs(al), 60, 80).ravel() * paso(Q[:, 1], 100, 118); ds = np.maximum(ds, 21 * np.maximum(abajo * (np.abs(Q[:, 1] - 146) > -1) * (np.abs(Q[:, 0]) > -1) * (Q[:, 1] > 150), lad * 0) - 1e-3)
    ds = np.where((np.abs(al) > A_ - 1).ravel() | (Q[:, 2] < -152) | ((Q[:, 1] < 14) & (Q[:, 2] > -70)) | ((Q[:, 2] < -99) & (Q[:, 1] < 58)) | (Q[:, 1] < -24) | ((r0.ravel() > 260) & (ep.ravel() > -30)), -5, ds); ds = np.where(np.abs(Q[:, 0]) < 34, np.minimum(ds, (Q[:, 1] - 81) * 1.5), ds)   # bajo la nariz empieza donde acaba la base
    s = ds.reshape(NA, NE); r = s.copy(); atras = (paso(-Q[:, 2], 74, 92) * paso(Q[:, 1], 40, 62)).reshape(NA, NE)   # el borde de atrás, sin motas
    for _ in range(40): r[1:-1, 1:-1] = (r[1:-1, 1:-1] * 2 + r[:-2, 1:-1] + r[2:, 1:-1] + r[1:-1, :-2] + r[1:-1, 2:]) / 6
    ds = (s * (1 - atras) + r * atras).ravel()
    # hacia el borde la barba baja hasta la piel; por debajo de la mandíbula la silueta va en picos
    k = paso(ds, 0, 7)[:, None]; sube = ep.ravel() > -20; base = piel.reshape(-1, 3); Q = np.where(sube[:, None], (base + D.reshape(-1, 3) * .8) * (1 - k) + Q * k, Q); borde = np.exp(-((np.abs((D.reshape(-1, 3) * 0 + Nq)[:, 1] - .45)) / .24) ** 2) * paso(ep.ravel(), -8, -20); an = al.ravel(); pico = np.abs(((an + 3 * np.sin(an * .21)) / 5.6) % 1 - .35) ; pico = np.clip(1 - pico / .38, 0, 1) ** 1.4 * (.6 + .4 * np.sin(an * .9)); Q = Q + (np.array([0, 1, .15]) * .75 + Nq * .25) * (borde * pico * 9 * paso(np.abs(an), 112, 95))[:, None]
    (P, Nn, dd), F = recorta(Q, ds, [Nq, ds], F4); return P, Nn, dd, F


def ceja(b, laminas, lado, mueve=None, cejas=None):
    """Ceja recortada del dibujo de frente (y del de tres cuartos hacia la sien), con cuerpo de 3 px. mueve: función (x, y) -> (x, y) para las expresiones."""
    x, y = np.meshgrid(np.linspace(18, 112, 190), np.linspace(-56, -14, 86), indexing="ij"); 
    toca = lambda x, y: np.array([b.ray_cast(Vector((a * lado, c, 200)), Vector((0, 0, -1)), 500)[0] for a, c in zip(x.ravel(), y.ravel())])
    def pon(x, y):
        o = toca(x, y); a = o.reshape(*x.shape, 3); g = np.cross(np.gradient(a, axis=0), np.gradient(a, axis=1)); g /= np.linalg.norm(g, axis=2, keepdims=True); g *= np.sign(g[..., 2:3])
        for _ in range(8): g[1:-1, 1:-1] = (g[1:-1, 1:-1] * 2 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 6; g /= np.linalg.norm(g, axis=2, keepdims=True)
        return o, g.reshape(-1, 3)
    Q, N = pon(x, y); v = "A" if lado < 0 else "B"; k = paso(x.ravel(), 78, 98); d = distancia(laminas, "F", Q) * (1 - k) + distancia(laminas, v, Q) * k - .4; d = np.where(x.ravel() > 104, -5, d); e = np.sqrt(np.clip(d, 0, 6) / 6) * 3.0
    f = np.arange(189 * 86).reshape(189, 86)[:, :-1].ravel(); F4 = np.stack([f, f + 1, f + 87, f + 86], 1); campos = [N, d, np.stack([x.ravel(), y.ravel(), e], 1)]; (P, Nn, dd, xy), F = recorta(Q + N * (e + .5)[:, None], d, campos, F4); claves = {}
    for n, fn in (mueve or {}).items(): a, c = fn(xy[:, 0], xy[:, 1]); o = toca(a, c); claves[n] = o + Nn * (np.sqrt(np.clip(dd, 0, 6) / 6) * 3.0 + .5)[:, None]
    return P, Nn, dd, F, claves
