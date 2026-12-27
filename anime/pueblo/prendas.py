"""Ropa de los hombres del pueblo: túnica corta con sus mangas y su cordón, faja de tela con nudo, y calzón. Por secciones, con las medidas calcadas de la hoja (píxeles).

Todo se construye en la postura cuerpo_robusto.HOJA y se guarda en reposo. Cada prenda es una rejilla con su UV, así que sirve para cualquier color. En las tablas, «y» es la altura en
el papel; «ancho», píxeles desde el eje en la vista de frente; «p», píxeles del perfil (más grande = más adelante).
"""
import math, random
import papel as L
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from traje import Pieza, caras, t_, tira
from cabeza import catmull, curva, paso, campana
MM = L.MM

# ---- volumen de la túnica: media superelipse por altura -------------------------------------------------------------
ANCHO = t_((255, 38), (257, 42.5), (262, 55), (269, 70), (275, 79), (281, 83.5), (290, 83), (300, 80.5), (314, 76.5), (330, 72), (346, 68.5), (365, 65), (380, 64.6), (396, 66.4), (406, 67.2), (412, 64.6), (417, 59.6), (426, 58.4), (436, 59.6), (444, 66), (460, 70), (476, 73), (492, 75.6), (508, 78), (524, 80), (540, 82), (556, 84), (572, 86), (588, 87.6), (604, 88.6), (622, 89.4))
CENTRO = t_((255, 612), (281, 612), (325, 612), (372, 617), (406, 627), (436, 632), (480, 627), (560, 622), (622, 621))
DELANTE = t_((255, 626), (257, 628), (262, 636), (270, 648), (283, 663), (300, 672), (316, 677), (332, 681.5), (348, 683), (364, 684), (380, 685), (396, 687.4), (406, 690), (412, 688.6), (417, 684.6), (426, 683), (436, 682.6), (444, 685), (460, 686), (476, 687), (492, 688), (508, 689.5), (524, 691), (540, 692.6), (556, 694), (588, 696.6), (622, 697.5))
DETRAS = t_((255, 596), (257, 594), (262, 590), (270, 585), (282, 579), (294, 575), (305, 571.6), (316, 569.4), (332, 568.8), (348, 570.6), (364, 573.4), (380, 575.6), (396, 575), (406, 575.6), (412, 580), (417, 588), (426, 589.4), (436, 588), (444, 580), (460, 575), (476, 572.4), (492, 571), (508, 571), (524, 570), (540, 568), (556, 566), (572, 564.4), (588, 563.2), (622, 562.4))
FORMA = t_((255, 2.0), (300, 2.1), (372, 2.3), (436, 2.3), (500, 2.2), (622, 2.1))
HOMBRO_Y, HOMBRO_X = 279.8, 80.4
ESCOTE = [(0, 317), (2.6, 309), (5.6, 299), (8.6, 288), (10, 284.2), (16.5, 282.2), (28, 277), (36, 270.4), (41, 262.5), (42.5, 257)]   # del fondo de la abertura al hombro
ESCOTE_D = [(42.5, 257), (34, 258.4), (22, 260), (10, 260.8), (0, 261)]


# la tela y su línea suman unos dos píxeles hacia fuera: los contornos se meten lo mismo
for _t, _d in ((ANCHO, -2.0), (DELANTE, -1.8), (DETRAS, 1.8)): _t[1][:] = _t[1] + _d * np.interp(_t[0], [255, 270], [.4, 1])


def surf_p(x, y, atras=False):
    w, n, c = curva(ANCHO, y), curva(FORMA, y), curva(CENTRO, y); e = np.where(atras, curva(DETRAS, y), curva(DELANTE, y)); return c + (e - c) * np.clip(1 - np.clip(np.abs(x) / w, 0, 1) ** n, 0, 1) ** (1 / n)


def surf_x(p, y):
    w, n, c = curva(ANCHO, y), curva(FORMA, y), curva(CENTRO, y); e = np.where(np.asarray(p) < c, curva(DETRAS, y), curva(DELANTE, y)); return w * np.clip(1 - np.clip(np.abs((p - c) / (e - c)), 0, 1) ** n, 0, 1) ** (1 / n)


BAJO = t_((0, 613.5), (25, 616), (50, 614), (75, 606.5), (90, 603), (105, 605.5), (130, 612), (155, 615), (180, 612.5))   # orilla, por ángulo desde el frente
VENT, VENT_A = 552.0, 7.0   # abertura del costado: dónde empieza y lo que se abre cada lado


# ---- túnica -----------------------------------------------------------------------------------------------------------
def tunica(nv=216, na=46, nb=104, roto=False):
    """Cuerpo de la túnica, de la orilla al escote, en una sola rejilla cerrada. Las aberturas del costado parten la columna de los lados. roto: el escote, deshilachado."""
    q = np.linspace(-np.pi, np.pi, nv, endpoint=False); q = q + np.pi / nv * 0; s, c = np.sin(q), np.cos(q); at = np.abs(q) > np.pi / 2; a = np.abs(q)
    def aro(xs, ys, yf, yb, k=1.6): x = xs * np.abs(s); y = ys + np.where(at, yb - ys, yf - ys) * np.abs(c) ** k; return x, y
    # escote por ángulo: los primeros grados bajan por la abertura
    e1, e2 = catmull(np.array(ESCOTE, float), 400), catmull(np.array(ESCOTE_D, float), 200); u1 = np.interp(a, [0, .30, np.pi / 2], [0, .44, 1.0]); u2 = np.clip((a - np.pi / 2) / (np.pi / 2), 0, 1); E = np.where(at[:, None], e2[np.round(u2 * 200).astype(int)], e1[np.round(u1 * 400).astype(int)])
    aros = [E.T, aro(60, 264.8, 323, 276, 1.9), aro(HOMBRO_X, HOMBRO_Y, 333, 296), aro(74.5, 322, 348, 332, 1.3), aro(float(curva(ANCHO, 372.0)), 372, 372, 372)]; A = np.stack([np.stack(r, -1) for r in aros]); t = np.linspace(0, 1, na); sup = catmull(A.reshape(len(aros), -1), t=t).reshape(na, nv, 2)
    X, Y = sup[..., 0], sup[..., 1]; X = np.minimum(X, curva(ANCHO, Y)); X[0], Y[0] = E[:, 0], E[:, 1]
    yb = np.interp(np.linspace(0, 1, nb + 1)[1:], [0, .16, .42, .60, 1], [372, 398, 440, 480, 612]); bajo = curva(BAJO, np.degrees(a)); Yb = yb[:, None] + (bajo - 612)[None] * paso(yb, 500, 612)[:, None]; Xb = curva(ANCHO, Yb) * np.abs(s)
    X, Y = np.r_[X, Xb], np.r_[Y, Yb]; Pp = np.where(at[None], surf_p(X, Y, True), surf_p(X, Y)); lado = np.where(q < 0, -1, 1) * np.where(np.abs(s) < 1e-9, 0, 1)
    # tablas anchas que se abren hacia la orilla: el contorno no sale de compás
    f = paso(Y, 445, 610); on = 1.9 * np.sin(7 * q + .6) + 1.2 * np.sin(11 * q + 2.0); k = f * on; X = X + k * np.abs(s) * .8; Pp = Pp + k * c
    V = L.mundo(X * lado[None], Y, Pp); fi = np.arange(len(V))[:, None]; cr = np.clip(1 - np.abs(np.abs(q) - np.pi / 2) / .42, 0, 1)[None] ** .7 * paso(-fi, -na - 4, -na + 14)   # el lomo del hombro, redondo: con el doblez vivo la línea se cruza consigo misma
    for _ in range(14): V = V + (cr * .5)[..., None] * ((np.roll(V, 1, 1) + np.roll(V, -1, 1)) / 2 - V)
    if roto:   # cada columna baja su borde lo que esté roto ahí, y las primeras filas se reparten
        baja = np.clip(rota(q, 5, .45, ((-52, 4, 4.6), (-47, 2.4, 3.2), (31, 3, 5.2), (36, 2.4, 2.8), (74, 3, 3.6), (-84, 3, 3.0), (118, 4, 3.4), (124, 2.4, 2.2), (-128, 4, 3.6), (165, 3, 2.6), (-160, 3, 2.8))), 0, 7) * MM; R0 = 9; T0 = V[:R0 + 1].copy(); la = np.r_[np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(T0, axis=0), axis=2), 0)]
        for j in range(nv): d = np.linspace(min(baja[j], la[-1, j] * .7), la[-1, j], R0 + 1); V[:R0 + 1, j] = np.stack([np.interp(d, la[:, j], T0[:, j, e]) for e in range(3)], 1)
    nu = len(V); V = V.reshape(-1, 3); F = caras(nu, nv, True); uv = np.stack(np.meshgrid(np.arange(nv) / nv, np.linspace(0, 1, nu)), -1).reshape(-1, 2)
    # aberturas de los costados
    colu = np.arange(nu * nv) % nv; Yp = L.alto(V[:, 2]); nuevas, duv = [], []; F = np.array(F)
    for sg in (1, -1):
        j = int(np.argmin(np.abs(q - sg * (np.pi / 2 + .03)))); fil = [i for i in range(nu) if Yp[i * nv + j] > VENT]; dup = {i * nv + j: len(V) + len(nuevas) + k for k, i in enumerate(fil[1:])}; nuevas += [V[v].copy() for v in dup]; duv += [uv[v] for v in dup]
        # las caras del lado de atrás (|q| mayor) usan la copia
        cj = F % nv; det = ((cj == (j + sg) % nv).any(1)) & (cj == j).any(1); G = F[det]; F[det] = np.vectorize(lambda v: dup.get(int(v), int(v)))(G)
        for v, n in dup.items():
            k = np.clip((Yp[v] - VENT) / 60, 0, 1) ** .9 * VENT_A; nuevas[n - len(V)][1] += k * MM; V[v, 1] -= k * MM
    ve = np.array(nuevas); base_ = V.copy()
    for sg in (1, -1):   # las columnas vecinas acompañan
        j = int(np.argmin(np.abs(q - sg * (np.pi / 2 + .03))))
        for d in range(1, 7):
            for lado_, m in ((-sg, -1), (sg, 1)): i = np.arange(nu) * nv + (j + lado_ * d) % nv; k = np.clip((Yp[i] - VENT) / 60, 0, 1) ** .9 * VENT_A; V[i, 1] += m * k * MM * (1 - d / 7)
    V = np.r_[V, ve]; uv = np.r_[uv, np.array(duv)]; F = [tuple(int(v) for v in f) for f in F]; F = [f[::-1] for f in F]
    p = Pieza("Túnica", V, F, uv, None, "tunica", grosor=.0022, contorno=.0032, reves=True, nuv=(nu, nv), tubo=True); p.op["q"] = q; return p


# ---- mangas --------------------------------------------------------------------------------------------------------------
SISA = [(612, 279.4), (622, 282), (631, 288.6), (638, 299), (642.6, 313), (643.6, 330), (639, 350), (628, 366), (612, 372), (597, 367), (585, 352), (578.6, 334), (577.6, 318), (581.6, 303), (589, 291), (600, 282.6)]   # costura, de perfil (p, y), desde lo alto hacia delante
AROS = [((95.0, 303.6), (63.6, 373.6), 611, 32.2), ((104.2, 332.6), (63.6, 376.8), 610.4, 31.8), ((113.2, 357), (62.6, 380.2), 610.4, 33.0)]   # borde de fuera y de dentro (ancho, y), centro y medio fondo


def rota(a, semilla, hondo=2.2, rotos=()):
    """Orilla deshilachada: cuánto sube el borde en cada ángulo (píxeles). rotos: (ángulo en grados, ancho, hondura)."""
    rr = np.random.default_rng(semilla); f = np.zeros_like(a)
    for k in (5, 9, 14, 23): f += np.sin(k * a + rr.uniform(0, 6.3)) * hondo / k ** .55
    for g, w, h in rotos: d = np.abs((np.degrees(a) - g + 180) % 360 - 180); f += h * np.clip(1 - d / w, 0, 1) ** .8
    return f


def manga(s=-1, nu=46, nv=80):
    """Manga corta y ancha: nace en la costura, sobre la propia túnica, y se abre hasta la boca rota."""
    b = 2 * np.pi * np.arange(nv) / nv; S = catmull(np.array(SISA + SISA[:3], float), t=(np.arange(nv) / nv * len(SISA)) / (len(SISA) + 2)); x0 = surf_x(S[:, 0], S[:, 1]); R = [np.stack([x0, S[:, 1], S[:, 0]], -1)]
    n = 2.2; co, se = np.cos(b), np.sin(b); f = (np.abs(co) ** n + np.abs(se) ** n) ** (-1 / n)
    for (ox, oy), (ix, iy), pc, hw in AROS: R.append(np.stack([(ox + ix) / 2 + (ox - ix) / 2 * co * f, (oy + iy) / 2 + (oy - iy) / 2 * co * f, pc + hw * se * f], -1))
    R = np.stack(R); t = np.linspace(0, 1, nu); G = catmull(R.reshape(len(R), -1), t=np.interp(t, [0, 1], [0, 1])).reshape(nu, nv, 3)
    # boca: el borde sube donde está roto
    sube = rota(b, 7 if s < 0 else 8, 1.0, ((2, 9, 8.5), (150, 7, 3.0), (62, 6, 2.6), (300, 7, 3.0))); L_ = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0); fin = 1 - np.clip(sube, -1.5, 12) / L_; H = np.zeros_like(G)
    for j in range(nv): k = t * (1 + (fin[j] - 1) * paso(t, .55, 1.0)) * (nu - 1); i = np.minimum(k.astype(int), nu - 2); w = (k - i)[:, None]; H[:, j] = G[i, j] * (1 - w) + G[i + 1, j] * w
    V = L.mundo(s * H[..., 0], H[..., 1], H[..., 2]).reshape(-1, 3); F = caras(nu, nv, True); F = [f[::-1] for f in F] if s < 0 else F; uv = np.stack(np.meshgrid(np.arange(nv) / nv, t), -1).reshape(-1, 2)
    return Pieza(f"Manga.{'R' if s < 0 else 'L'}", V, F, uv, None, "tunica", grosor=.0022, contorno=.0032, reves=True, nuv=(nu, nv), tubo=True, sin_linea=1 - np.repeat(paso(t, .0, .06), nv))


# ---- cordón del escote ---------------------------------------------------------------------------------------------------
def cano(nombre, C, r, mat, k=7, contorno=.0014, uv=None, **op):
    """Tubo redondo por los puntos C del mundo, de radio r (uno o por punto)."""
    C = np.asarray(C, float); n = len(C); r = np.broadcast_to(r, n); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); ref = np.array([0, 1.0, 0]) if np.abs(D[:, 1]).mean() < .8 else np.array([0, 0, 1.0]); A = np.cross(D, ref); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(D, A); a = 2 * np.pi * np.arange(k) / k
    V = (C[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3); F = caras(n, k, True) + [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]; q = np.array([f[:3] for f in F]); m = V.mean(0); vol = np.einsum("ij,ij->i", V[q[:, 0]] - m, np.cross(V[q[:, 1]] - m, V[q[:, 2]] - m)).sum(); F = F if vol > 0 else [f[::-1] for f in F]
    return Pieza(nombre, V, F, np.stack(np.meshgrid(np.arange(k) / k, np.linspace(0, 1, n)), -1).reshape(-1, 2), None, mat, contorno=contorno, **op)


def cordon():
    """El cordel que cierra la abertura: dos cruces y sus vueltas en los bordes."""
    sal = []; e = lambda x, y, h: L.mundo(x, y, surf_p(np.asarray(x, float), np.asarray(y, float)) + h); pts = [[(-9.6, 293.6), (-5, 293.0), (0, 294.4), (6, 295.8), (11, 294.8)], [(-9.0, 295.4), (-3, 297.4), (3, 300.6), (7.4, 304.6)], [(9.6, 296.2), (4, 298.4), (-2, 301.6), (-7.0, 305.2)], [(-7.4, 306.2), (-2, 304.8), (3, 305.0), (7.8, 306.0)]]
    for i, p in enumerate(pts): c = catmull(np.array(p, float), 16); t = np.linspace(0, 1, 17); sal.append(cano(f"Cordón del escote {i + 1}", e(c[:, 0], c[:, 1], 1.3 + .9 * np.sin(np.pi * t) + .5 * (i % 2)), .0017, "cordel"))
    return sal


# ---- faja ----------------------------------------------------------------------------------------------------------------
def faja(nv=160, nu=17):
    """Tela enrollada a la cintura: tres vueltas con sus bordes, algo caída por delante."""
    q = 2 * np.pi * np.arange(nv) / nv; s, c = np.sin(q), np.cos(q); at = c < 0; t = np.linspace(0, 1, nu); ca = 2.4 * (c > 0) * np.abs(c) ** 1.4 + .6; y0 = 416.2 + ca + .5 * np.sin(3 * q + 1); y1 = 434.4 + ca * .8 + .6 * np.sin(2 * q); Y = y0 + (y1 - y0) * t[:, None]; ab = 1.0 + 1.2 * np.sqrt(np.clip(1 - (2 * t - 1) ** 4, 0, 1))[:, None] + .5 * np.cos(2 * np.pi * (t[:, None] * 3 + .12 * np.sin(q) + .5))
    y_ = np.full_like(Y, 426.0); X = curva(ANCHO, y_) * np.abs(s); P = np.where(at[None], surf_p(X, y_, True), surf_p(X, y_)); k = ab; V = L.mundo((X + k * np.abs(s)) * np.sign(s), Y, P + k * c).reshape(-1, 3); F = [f[::-1] for f in caras(nu, nv, True)]
    import pintura as PT; return Pieza("Faja", V, F, np.stack(np.meshgrid(np.arange(nv) / nv, t), -1).reshape(-1, 2), None, "faja", grosor=.0016, contorno=.0032, nuv=(nu, nv), tubo=True, pintado=PT.vueltas(2100, 130, ((.27, .05, .5, 1), (.52, .06, 2.4, 1), (.78, .05, 4.2, 1), (.40, .13, 1.2, .45), (.66, .14, 3.4, .40), (.14, .05, 5.0, .35)), .60, 2.2))


CABOS = [([(207, 436), (205.6, 455), (203.6, 478), (201.4, 500), (200, 519)], [(216, 436), (214.4, 458), (213.6, 482), (214.2, 508), (215, 533)], 3.4, 11), ([(219, 437), (222.4, 452), (223.8, 470), (224.6, 492), (225.2, 513)], [(228, 436), (231.4, 452), (234, 470), (236.4, 487), (238.2, 501)], 2.6, 12)]


def cabos(nu=40, nv=9):
    """Los dos extremos de la faja, que cuelgan del nudo por delante de la falda."""
    sal = []
    for i, (a, b, h, se) in enumerate(CABOS):
        A, B = catmull(np.array(a, float), nu - 1), catmull(np.array(b, float), nu - 1); v = np.linspace(0, 1, nv); t = np.linspace(0, 1, nu); G = A[:, None] * (1 - v)[None, :, None] + B[:, None] * v[None, :, None]; G[..., 1] += (rota(v * 5, se, 1.0) * paso(t, .75, 1)[:, None]); X, Y = G[..., 0] - L.EJE_F, G[..., 1]
        P = surf_p(X, np.maximum(Y, 440)) + 2.4 * paso(Y, 440, 612) * 0 + h + 1.1 * np.cos(np.pi * (2.5 * v + .2))[None] * paso(t, 0, .4)[:, None]; P = P + (surf_p(X, np.full_like(X, 430.0)) + 3.5 - P) * (1 - paso(t, 0, .16))[:, None]; V = L.mundo(X, Y, P).reshape(-1, 3); sal.append(Pieza(f"Cabo de la faja {i + 1}", V, [f[::-1] for f in caras(nu, nv)], np.stack(np.meshgrid(v, t), -1).reshape(-1, 2), None, "faja", grosor=.0016, contorno=.0030, reves=True, nuv=(nu, nv)))
    return sal


def nudo(m=18, n=26):
    """Nudo de la faja: una bola aplastada con la vuelta de tela por encima."""
    cx, cy = 217.6 - L.EJE_F, 428.0; pc = float(surf_p(np.array(cx), np.array(426.0))) + 4.5; th, fi = np.linspace(0, np.pi, m), 2 * np.pi * np.arange(n) / n; T_, F_ = np.meshgrid(th, fi, indexing="ij"); r = 1 + .06 * np.cos(3 * F_ + 1) + .05 * np.sin(5 * T_); x, y, p = cx + 8.0 * r * np.sin(T_) * np.cos(F_), cy - 9.0 * r * np.cos(T_), pc + 4.6 * r * np.sin(T_) * np.sin(F_); V = L.mundo(x, y, p).reshape(-1, 3); F = caras(m, n, True); q = np.array([f[:3] for f in F]); ce = V.mean(0); vol = np.einsum("ij,ij->i", V[q[:, 0]] - ce, np.cross(V[q[:, 1]] - ce, V[q[:, 2]] - ce)).sum()
    return Pieza("Nudo de la faja", V, F if vol > 0 else [f[::-1] for f in F], np.stack(np.meshgrid(np.arange(n) / n, np.linspace(0, 1, m)), -1).reshape(-1, 2), None, "faja", contorno=.0032, nuv=(m, n), tubo=True)


# ---- calzón ----------------------------------------------------------------------------------------------------------------
C_FUERA = t_((540, 66), (570, 69), (600, 71.4), (620, 72.4), (636, 73.4), (652, 75.6), (668, 76)); C_DENTRO = t_((540, 5), (570, 9), (600, 14), (620, 17.2), (636, 19.6), (652, 19.6), (668, 20.6))
C_DEL = t_((540, 660), (570, 660), (600, 657.4), (620, 654.8), (640, 649.2), (655, 645.6), (668, 644.4)); C_TRAS = t_((540, 586), (570, 590), (600, 595.4), (620, 595.6), (640, 592.6), (655, 589.6), (668, 588.2))


def pernera(s=-1, nu=52, nv=64):
    a = 2 * np.pi * np.arange(nv) / nv; co, se = np.cos(a), np.sin(a); t = np.linspace(0, 1, nu); ba = 667.0 - 6.5 * np.clip(co, 0, 1) ** 1.5 - 1.5 * np.clip(-se, 0, 1); ba -= rota(a, 21 if s < 0 else 22, 1.1, ((-2, 9, 12), (75, 7, 5.5), (118, 6, 5), (235, 7, 6), (305, 7, 4))); Y = 545 + (ba - 545)[None] * t[:, None]; f = (np.abs(co) ** 2.2 + np.abs(se) ** 2.2) ** (-1 / 2.2); fu, de, d, tr = (curva(q, Y) for q in (C_FUERA, C_DENTRO, C_DEL, C_TRAS)); pc = (d + tr) / 2
    ar = 1.0 * np.sin(Y / 7.5 + 2 * a) * paso(Y, 600, 640) * (se < .5); X = (fu + de) / 2 + (fu - de) / 2 * co * f + ar * co; P = pc + (d - tr) / 2 * se * f + ar * se; V = L.mundo(s * X, Y, P).reshape(-1, 3); F = caras(nu, nv, True); F = F if s > 0 else [x[::-1] for x in F]
    return Pieza(f"Calzón.{'R' if s < 0 else 'L'}", V, F, np.stack(np.meshgrid(np.arange(nv) / nv, t), -1).reshape(-1, 2), None, "calzon", grosor=.0020, contorno=.0030, reves=True, nuv=(nu, nv), tubo=True)


def orientar(p):
    """Caras hacia fuera en los tubos abiertos: se decide con el centro de cada sección."""
    if "nuv" not in p.op or not p.op.get("tubo"): return p
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); ce = np.repeat(V.mean(1), nv, 0); f = np.array([g for g in p.F if max(g) < nu * nv]); n = np.cross(p.V[f[:, 1]] - p.V[f[:, 0]], p.V[f[:, 2]] - p.V[f[:, 1]]); m = p.V[f].mean(1) - ce[f[:, 0]]
    if (n * m).sum() < 0: p.F = [g[::-1] for g in p.F]
    return p


# ---- pesos ----------------------------------------------------------------------------------------------------------------
def suave_rejilla(W, nu, nv, cierra, n):
    A = W[:nu * nv].reshape(nu, nv, -1)
    for _ in range(n):
        B = np.concatenate([A[:1], A, A[-1:]], 0); A = (B[:-2] + 2 * B[1:-1] + B[2:]) / 4; B = np.concatenate([A[:, -1:], A, A[:, :1]], 1) if cierra else np.concatenate([A[:, :1], A, A[:, -1:]], 1); A = (B[:, :-2] + 2 * B[:, 1:-1] + B[:, 2:]) / 4
    return A.reshape(nu * nv, -1)


def pesos_tunica(p):
    """Tronco por alturas, clavículas y algo de brazo en los hombros; la falda va con los muslos, cada vez más hacia la orilla."""
    x, y = p.V[:, 0] / MM, L.alto(p.V[:, 2]); pr = L.EJE_P - p.V[:, 1] / MM; pe = 1 - paso(y, 335, 392); pel = paso(y, 392, 432); co = np.clip(1 - pe - pel, 0, 1); W = {"pecho": pe, "columna": co, "pelvis": pel}
    for s, la in ((1, "L"), (-1, "R")):
        k = np.clip(s * x, 0, None); cl = .72 * paso(k, 30, 74) * paso(-y, -352, -300); br = .34 * paso(k, 56, 82) * paso(-y, -366, -300); mu = .97 * paso(y, 440, 535) * paso(s * x, -26, 26)
        for n, v, de in ((f"clavicula.{la}", cl, "pecho"), (f"brazo.{la}", br, "pecho"), (f"muslo.{la}", mu, "pelvis")): v = np.minimum(v, W[de] if n[0] != "m" else pel * paso(s * x, -26, 26)); W[de] = W[de] - v; W[n] = v
    return {k: np.clip(v, 0, 1) for k, v in W.items()}


def pesos_cerca(V, p, n=4):
    k = KDTree(len(p.V)); [k.insert(q, i) for i, q in enumerate(p.V)]; k.balance(); q = [k.find_n(v, n) for v in V]; I = np.array([[a[1] for a in f] for f in q]); D = 1 / (np.array([[a[2] for a in f] for f in q]) + 1e-5); D /= D.sum(1, keepdims=True); return {g: (w[I] * D).sum(1) for g, w in p.W.items()}


def mezclar(A, B, k): n = set(A) | set(B); return {g: A.get(g, 0) * (1 - k) + B.get(g, 0) * k for g in n}


def pesos_cuerpo(V, P, W, nombres, n=6):
    """Los del cuerpo en sus puntos más cercanos."""
    k = KDTree(len(P)); [k.insert(q, i) for i, q in enumerate(P)]; k.balance(); q = [k.find_n(v, n) for v in V]; I = np.array([[a[1] for a in f] for f in q]); D = 1 / (np.array([[a[2] for a in f] for f in q]) + .004); D /= D.sum(1, keepdims=True); M = (W[I] * D[..., None]).sum(1); M[M < .01] = 0; M /= np.maximum(M.sum(1, keepdims=True), 1e-9); return {g: M[:, i] for i, g in enumerate(nombres) if M[:, i].max() > 0}


def construir(P, W, nombres, roto=False):
    """Todas las prendas. P: puntos del cuerpo en la postura de la hoja; W y nombres: sus pesos."""
    tu = orientar(tunica(roto=roto)); tu.W = pesos_tunica(tu); sal = [tu]
    for s, la in ((-1, "R"), (1, "L")):
        m = orientar(manga(s)); nu, nv = m.op["nuv"]; b = np.array([n.endswith("." + la) and n.split(".")[0] in ("brazo", "antebrazo", "clavicula") or n == "pecho" for n in nombres]); q = (np.abs(P[:, 0]) > .10) & (np.sign(P[:, 0]) == s) & (W[:, b].sum(1) > .8); B = pesos_cuerpo(m.V, P[q], W[q], nombres, 10); t = np.repeat(np.linspace(0, 1, nu), nv); an = f"antebrazo.{la}"; B[f"brazo.{la}"] = B.get(f"brazo.{la}", 0) + .75 * B.get(an, 0); B[an] = .25 * B.get(an, 0) if an in B else 0 * t; m.W = mezclar(pesos_cerca(m.V, tu), B, paso(t, 0, .62)); g = list(m.W); M = suave_rejilla(np.stack([np.broadcast_to(m.W[k], len(t)) for k in g], 1), nu, nv, True, 6); z = pesos_cerca(m.V[:nv], tu); k0 = paso(t, 0, .10)[:, None]; M = M * k0 + np.stack([np.tile(z.get(k, np.zeros(nv)), nu) for k in g], 1) * (1 - k0); m.W = dict(zip(g, M.T)); sal.append(m)
    # la túnica se quita por dentro de las mangas
    q = tu.op["q"]; x, y, pr = np.abs(tu.V[:, 0]) / MM, L.alto(tu.V[:, 2]), L.EJE_P - tu.V[:, 1] / MM; S = catmull(np.array(SISA + SISA[:1], float), 120); ce = np.array([611, 326.0]); an = np.arctan2(S[:, 1] - ce[1], S[:, 0] - ce[0]); r = np.hypot(*(S - ce).T); i = np.argsort(an); de = np.hypot(pr - ce[0], y - ce[1]) / np.interp(np.arctan2(y - ce[1], pr - ce[0]), an[i], r[i], period=2 * np.pi); hueco = (de < .55) & (x > 48); tu.F = [f for f in tu.F if not all(hueco[v] for v in f)]; tu.op["sin_linea"] = paso(-de, -1.02, -.94) * (x > 48)
    sal += cordon(); sal.append(faja()); sal += cabos(); sal.append(nudo())
    for s in (-1, 1): sal.append(orientar(pernera(s)))
    for p in sal:
        if p.W is None and p.mat == "calzon": la = p.nombre[-1]; b = np.array([n.split(".")[0] in ("muslo", "pierna", "pelvis") and (n.endswith(la) or n == "pelvis") for n in nombres]); q = W[:, b].sum(1) > .9; p.W = pesos_cuerpo(p.V, P[q], W[q][:, b], [n for n, k in zip(nombres, b) if k], 12); nu, nv = p.op["nuv"]; g = list(p.W); p.W = dict(zip(g, suave_rejilla(np.stack([p.W[k] for k in g], 1), nu, nv, True, 8).T))
        elif p.W is None: p.W = pesos_cerca(p.V, tu)
        if p.nombre in ("Faja", "Nudo de la faja"): z = np.full(len(p.V), 0.0); p.W = {"pelvis": z + .78, "columna": z + .22}
    f = next(p for p in sal if p.nombre == "Faja")   # donde aprieta la faja, la túnica va con ella
    k = campana(L.alto(tu.V[:, 2]), 426, 12); tu.W = mezclar(tu.W, {"pelvis": 0 * k + .78, "columna": 0 * k + .22}, k)
    n = [p.nombre for p in sal]; assert len(set(n)) == len(n), "nombres repetidos"; return sal
