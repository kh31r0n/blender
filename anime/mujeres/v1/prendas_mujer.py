"""Ropa de las mujeres: túnica larga con mangas anchas, faja con nudo y cabos, y manto con capucha. Por secciones, con las medidas de las láminas de María.

Todo se construye en la postura cuerpo_mujer.LAMINA y se guarda en reposo. Cada prenda es una rejilla con su UV (u alrededor, v a lo largo), así que sirve para cualquier color.
En las tablas, «y» es la altura en la hoja con manto; «ancho», píxeles desde el eje en la vista de frente; «p», píxeles del perfil (más pequeño = más adelante).
"""
import math
import hojas as H
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from traje import Pieza, caras, t_
from cabeza import catmull, curva, paso, campana
MM = H.MM

# ---- volumen de la túnica -----------------------------------------------------------------------------------------------
ANCHO = t_((214, 34), (218, 40), (223, 47), (229, 52.5), (236, 55), (246, 55), (258, 53), (270, 50.5), (284, 48.5), (300, 46.4), (314, 45.4), (322, 45.2), (327, 43.4), (331, 41.4), (340, 41.0), (349, 41.4), (354, 44), (364, 49.6), (376, 54), (390, 57.4), (410, 60), (440, 62.4), (470, 64.4), (500, 66.6), (530, 68.6), (560, 70.8), (590, 73.2), (620, 75.4), (656, 77.4))
CENTRO = t_((214, 688), (230, 683), (250, 677), (280, 671), (310, 667), (340, 665), (380, 670), (420, 674), (520, 676), (656, 676))
DELANTE = t_((214, 666), (222, 655), (232, 646), (244, 639.6), (258, 633), (270, 629), (280, 627), (292, 627.6), (304, 629.4), (316, 629.8), (322, 630), (327, 632.4), (331, 634.4), (340, 634.4), (349, 634), (354, 633), (364, 631), (380, 628.6), (400, 626.6), (420, 625), (450, 622.8), (480, 620.8), (510, 619.4), (550, 617.4), (590, 615), (620, 613.4), (656, 612.4))
DETRAS = t_((214, 702), (222, 707), (232, 711), (246, 714), (262, 715), (280, 713), (298, 709.4), (312, 706.4), (322, 705), (327, 702), (331, 699.4), (340, 699), (349, 700), (354, 703), (364, 709), (378, 714.6), (395, 718.6), (415, 721.6), (440, 723.6), (480, 726), (520, 728.4), (560, 731), (600, 733.6), (656, 736))
FORMA = t_((214, 2.0), (250, 2.15), (300, 2.25), (340, 2.25), (380, 2.2), (656, 2.05))
ESCOTE = [(0, 245.6), (1.6, 241.4), (3.4, 236.4), (4.6, 234.0), (9, 233.4), (15, 231.8), (21, 229.0), (26.4, 224.6), (30, 219.6), (32, 215.6)]   # del fondo de la abertura al hombro
ESCOTE_D = [(32, 215.6), (27, 214.6), (18, 214.4), (8, 214.4), (0, 214.4)]
BAJO = t_((0, 652.5), (30, 651), (60, 646.5), (90, 643.5), (120, 646), (150, 649.5), (180, 651))   # orilla, por ángulo desde el frente


def surf_p(x, y, atras=False):
    w, n, c = curva(ANCHO, y), curva(FORMA, y), curva(CENTRO, y); e = np.where(atras, curva(DETRAS, y), curva(DELANTE, y)); return c + (e - c) * np.clip(1 - np.clip(np.abs(x) / w, 0, 1) ** n, 0, 1) ** (1 / n)


def surf_x(p, y):
    w, n, c = curva(ANCHO, y), curva(FORMA, y), curva(CENTRO, y); e = np.where(np.asarray(p) > c, curva(DETRAS, y), curva(DELANTE, y)); return w * np.clip(1 - np.clip(np.abs((p - c) / (e - c)), 0, 1) ** n, 0, 1) ** (1 / n)


def tubo_uv(nu, nv, cierra=True): return np.stack(np.meshgrid(np.arange(nv) / (nv if cierra else nv - 1), np.linspace(0, 1, nu)), -1).reshape(-1, 2)


def tunica(nv=208, na=40, nb=120):
    """Cuerpo de la túnica, del escote a la orilla, en una sola rejilla cerrada."""
    q = np.linspace(-np.pi, np.pi, nv, endpoint=False); s, c = np.sin(q), np.cos(q); a = np.abs(q); at = a > np.pi / 2
    def aro(xs, ys, yf, yb, k=1.6): return xs * np.abs(s), ys + np.where(at, yb - ys, yf - ys) * np.abs(c) ** k
    e1, e2 = catmull(np.array(ESCOTE, float), 400), catmull(np.array(ESCOTE_D, float), 200); u1 = np.interp(a, [0, .24, np.pi / 2], [0, .34, 1.0]); u2 = np.clip((a - np.pi / 2) / (np.pi / 2), 0, 1); E = np.where(at[:, None], e2[np.round(u2 * 200).astype(int)], e1[np.round(u1 * 400).astype(int)])
    A = np.stack([np.stack(r, -1) for r in (E.T, aro(44, 221, 256, 222, 1.7), aro(54.6, 232, 276, 240), aro(52.4, 262, 292, 268, 1.3), aro(float(curva(ANCHO, 312.0)), 312, 312, 312))]); sup = catmull(A.reshape(5, -1), t=np.linspace(0, 1, na)).reshape(na, nv, 2)
    X, Y = sup[..., 0], sup[..., 1]; X = np.minimum(X, curva(ANCHO, Y)); X[0], Y[0] = E[:, 0], E[:, 1]
    yb = np.interp(np.linspace(0, 1, nb + 1)[1:], [0, .15, .28, .52, 1], [312, 336, 364, 450, 650]); bajo = curva(BAJO, np.degrees(a)); Yb = yb[:, None] + (bajo - 650)[None] * paso(yb, 470, 650)[:, None]; X, Y = np.r_[X, curva(ANCHO, Yb) * np.abs(s)], np.r_[Y, Yb]
    P = np.where(at[None], surf_p(X, Y, True), surf_p(X, Y)); f = paso(Y, 420, 640); on = 1.5 * np.sin(6 * q + .5) + 1.1 * np.sin(10 * q + 1.7); X = X + f * on * np.abs(s) * .7; P = P - f * on * c   # tablas anchas que se abren hacia la orilla
    ab = campana(Y, 318, 8) * (1.1 * np.sin(9 * q + 1) + .8 * np.sin(17 * q)); X = X + ab * np.abs(s) * .6; P = P - ab * c   # la tela que cae sobre la faja
    V = H.mundo(X * np.where(q < 0, -1, 1), Y, P); nu = len(V); p = Pieza("Túnica", V, caras(nu, nv, True), tubo_uv(nu, nv), None, "tunica", grosor=.0020, contorno=.0024, reves=True, nuv=(nu, nv), tubo=True); p.op["q"] = q; return p


# ---- mangas ---------------------------------------------------------------------------------------------------------------
SISA = [(690, 222.4), (680, 224.6), (671.6, 231.6), (667.4, 243), (666.4, 257), (668.4, 271), (675, 282.6), (685.4, 288), (697, 286.6), (706.4, 279), (711.4, 266), (712, 252), (708.6, 238), (701, 227)]   # costura sobre la túnica, de perfil (p, y), desde lo alto hacia delante
AROS = [((62.4, 236), (47.6, 285), 691, 21.0), ((68.2, 258), (48.4, 293), 692, 20.6), ((75.4, 288), (48.8, 312), 692.4, 20.4), ((84.6, 331), (49.4, 342), 692, 20.8), ((92.4, 366), (54.4, 377), 690, 22.4), ((99.0, 394), (60.4, 408.4), 687.6, 24.2)]   # borde de fuera y de dentro (ancho, y), centro y medio fondo


def manga(s=1, nu=72, nv=80):
    """Manga ancha hasta la muñeca: nace en la costura, sobre la propia túnica, y se abre hacia la boca."""
    b = 2 * np.pi * np.arange(nv) / nv; S = catmull(np.array(SISA + SISA[:3], float), t=(np.arange(nv) / nv * len(SISA)) / (len(SISA) + 2)); x0 = np.maximum(surf_x(S[:, 0], S[:, 1]), 30); R = [np.stack([x0, S[:, 1], S[:, 0]], -1)]; n = 2.15; co, se = np.cos(b), np.sin(b); f = (np.abs(co) ** n + np.abs(se) ** n) ** (-1 / n)
    for (ox, oy), (ix, iy), pc, hw in AROS: R.append(np.stack([(ox + ix) / 2 + (ox - ix) / 2 * co * f, (oy + iy) / 2 + (oy - iy) / 2 * co * f + 1.6 * np.abs(se) * (iy > 400), pc - hw * se * f], -1))
    R = np.stack(R); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R.mean(1), axis=0), axis=1))]; d[1] = max(d[1], 9); d /= d[-1]; t = np.linspace(0, 1, nu); G = catmull(R.reshape(len(R), -1), t=np.interp(t, d, np.linspace(0, 1, len(R)))).reshape(nu, nv, 3); on = paso(t, .25, 1)[:, None] * (.7 * np.sin(4 * b + .6) + .5 * np.sin(7 * b)); G[..., 0] += on * co; G[..., 2] -= on * se
    V = H.mundo(s * G[..., 0], G[..., 1], G[..., 2]); return Pieza(f"Manga.{'R' if s < 0 else 'L'}", V, caras(nu, nv, True), tubo_uv(nu, nv), None, "tunica", grosor=.0020, contorno=.0024, reves=True, nuv=(nu, nv), tubo=True, sin_linea=1 - np.repeat(paso(t, .0, .05), nv))


# ---- faja -----------------------------------------------------------------------------------------------------------------
def faja(nv=168, nu=19):
    """Banda ceñida a la cintura, con sus vueltas."""
    q = 2 * np.pi * np.arange(nv) / nv; s, c = np.sin(q), np.cos(q); at = c < 0; t = np.linspace(0, 1, nu); y0 = 327.4 + 3.2 * (c > 0) * np.abs(c) ** 1.6 + .8 * s * (c > 0) + .4 * np.sin(3 * q); y1 = 349.6 + 2.6 * (c > 0) * np.abs(c) ** 1.6 - .5 * s; Y = y0 + (y1 - y0) * t[:, None]; k = 1.7 + 1.1 * np.sqrt(np.clip(1 - (2 * t - 1) ** 4, 0, 1))[:, None] + .5 * np.cos(2 * np.pi * (t[:, None] * 2.6 + .10 * np.sin(q) + .4))
    y_ = np.clip(Y, 331, 349); X = curva(ANCHO, y_) * np.abs(s); P = np.where(at[None], surf_p(X, y_, True), surf_p(X, y_)); V = H.mundo((X + k * np.abs(s)) * np.sign(s), Y, P - k * c); return Pieza("Faja", V, caras(nu, nv, True), tubo_uv(nu, nv), None, "faja", grosor=.0014, contorno=.0030, nuv=(nu, nv), tubo=True)


CABOS = [([(13.4, 345), (12.4, 358), (10.4, 380), (8.2, 402), (6.4, 424), (5.0, 441)], [(23, 345), (23.2, 362), (24.2, 386), (25.6, 412), (26.8, 438), (26.6, 463)], 3.0, ((0, 0), (.30, 4.5), (.42, 13.5), (.62, 18.5), (1, 22))),
         ([(27.6, 345), (28.4, 366), (29.6, 398), (30.2, 430), (30.2, 464), (30.0, 496)], [(33, 344), (39.4, 358), (44.6, 380), (49, 410), (52.6, 442), (55.6, 471)], 2.2, ((0, 0), (.45, -5), (.70, -12), (.80, -18.5), (1, -25)))]   # borde de la derecha, de la izquierda, separación y corte de la punta


def cabos(nu=56, nv=13):
    """Los dos extremos de la faja, que cuelgan del nudo por delante de la falda."""
    sal = []
    for i, (a, b, h, co) in enumerate(CABOS):
        A, B = catmull(np.array(a, float), nu - 1), catmull(np.array(b, float), nu - 1); v = np.linspace(0, 1, nv); t = np.linspace(0, 1, nu); G = A[:, None] * (1 - v)[None, :, None] + B[:, None] * v[None, :, None]; y1 = a[-1][1] + np.interp(v, *zip(*co)); G[..., 1] = 345 + (G[..., 1] - 345) * ((y1 - 345) / (G[-1, :, 1] - 345))[None]; X, Y = G[..., 0], G[..., 1]
        P = surf_p(X, np.maximum(Y, 352)) - h - 3.2 * paso(Y, 350, 440) - 1.5 * np.cos(np.pi * (3.0 * v + .2 + .4 * i))[None] * paso(t, .05, .5)[:, None]; P0 = surf_p(X, np.full_like(X, 340.0)) - 5.5; P = P + (P0 - P) * (1 - paso(t, 0, .14))[:, None]; sal.append(Pieza(f"Cabo de la faja {i + 1}", H.mundo(X, Y, P), caras(nu, nv), tubo_uv(nu, nv, False), None, "faja", grosor=.0014, contorno=.0028, reves=True, nuv=(nu, nv)))
    return sal


def nudo(m=22, n=32):
    """Nudo de la faja: un lazo de tela que abraza la banda, con dos surcos."""
    cx, cy = 25.0, 341.4; pc = float(surf_p(np.array(cx), np.array(340.0))) - 4.6; th, fi = np.linspace(0, np.pi, m), 2 * np.pi * np.arange(n) / n; T_, F_ = np.meshgrid(th, fi, indexing="ij"); r = 1 + .05 * np.sin(5 * F_ + 1.2) * np.sin(T_); ca = np.sign(np.cos(T_)) * np.abs(np.cos(T_)) ** .8; x, y, p = cx + 9.2 * r * np.sin(T_) ** .8 * np.cos(F_), cy - 10.4 * ca + 1.6 * np.sin(T_) * np.cos(F_), pc - 5.2 * r * np.sin(T_) ** .8 * np.sin(F_) - .9 * np.cos(3.2 * np.sin(T_) * np.cos(F_) * 2) * np.clip(np.sin(F_), 0, 1)
    return Pieza("Nudo de la faja", H.mundo(x, y, p), caras(m, n, True), tubo_uv(m, n), None, "faja", contorno=.0030, nuv=(m, n), tubo=True)


# ---- manto ----------------------------------------------------------------------------------------------------------------
# borde de delante: de lo alto de la frente al costado; después cae por detrás de los brazos. (y, ancho, p)
FILO = [(120.6, 0, 633.8), (122.2, 7, 635), (126.5, 13.5, 640.4), (134, 21.4, 647), (148, 27.2, 655), (165, 30.4, 662), (182, 33.0, 667.6), (198, 35.2, 669.6), (212, 34.2, 668), (226, 31.4, 661), (238, 32.2, 655), (250, 35.4, 653), (264, 42.0, 655.4), (282, 53.0, 664), (300, 66.0, 675.6), (317, 81.4, 692), (330, 89.6, 707), (346, 92.4, 716.4), (366, 91.6, 718.4), (400, 91.4, 718), (440, 92.6, 717.4), (480, 94.4, 715), (510, 96.4, 712.6), (534, 98.6, 710)]
M_ANCHO = t_((110.8, 0), (111.2, 5), (112.2, 10.4), (114, 16), (118, 23), (124, 28.8), (130, 32.2), (136, 34.6), (148, 38.2), (160, 40.2), (172, 42.2), (184, 45), (196, 48.2), (208, 51.6), (216, 53), (222, 55), (228, 60.6), (234, 66), (244, 70.4), (256, 74.4), (268, 78), (282, 82), (296, 86), (316, 91), (334, 94), (356, 94.6), (400, 93.6), (440, 94), (480, 96.4), (520, 99), (545, 98), (570, 97), (600, 90), (620, 80))
M_CENTRO = t_((110.8, 676), (114, 673), (124, 672), (148, 676), (172, 681), (196, 684), (220, 684), (234, 685), (256, 686), (290, 690), (320, 696), (345, 710), (380, 716), (440, 717), (520, 717), (620, 722))
M_DETRAS = t_((110.8, 676), (111.2, 681), (112.2, 686.5), (114, 691.5), (118, 698), (124, 702.6), (136, 709), (148, 712.6), (160, 714.8), (172, 716), (184, 717), (196, 719.4), (206, 723.4), (212, 724), (220, 723.4), (232, 725), (256, 727), (280, 730), (316, 732), (352, 735), (400, 738), (448, 742), (496, 746.6), (544, 751), (592, 754), (622, 754))
M_DELANTE = t_((110.8, 676), (111.2, 669.5), (112.2, 662), (114, 653), (116.4, 643.5), (118.4, 638), (120.6, 633.8), (124, 633.6), (136, 638), (148, 641), (172, 646), (200, 650), (232, 652), (250, 650), (280, 654), (300, 660), (330, 676), (350, 690), (400, 700), (620, 700))
M_FORMA = t_((110.8, 2.0), (150, 2.15), (210, 2.1), (240, 2.5), (300, 2.5), (360, 2.2), (620, 2.1))
M_BAJO = t_((0, 534), (4, 541), (10, 549), (16, 548), (22, 556), (30, 577), (40, 588), (52, 596), (66, 607), (80, 615), (90, 617))   # orilla, por posición desde el filo (0) hasta el centro de la espalda (90)


def manto(nv=181, nu=170):
    """Una sola tela: capucha, hombros y capa. Cada columna sale del filo (o de lo alto de la capucha), pasa por el hombro y llega a la orilla."""
    # por alturas: sección abierta por delante, del filo derecho al izquierdo pasando por la espalda
    F_ = catmull(np.array(FILO, float), 600); fy, fx, fp = F_.T; o = np.argsort(fy); fy, fx, fp = fy[o], fx[o], fp[o]; t = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); av = np.abs(v); bajo = curva(M_BAJO, 90 * (1 - av)); 
    y0 = 110.8; ys = np.interp(t, [0, .012, .03, .055, .10, .20, .40, .62, 1], [0, .0008, .0032, .0085, .026, .09, .23, .47, 1]); Y = y0 + (bajo - y0)[None] * ys[:, None]
    w, c, de, at, n = (curva(q, Y) for q in (M_ANCHO, M_CENTRO, M_DELANTE, M_DETRAS, M_FORMA)); xe, pe = np.interp(Y, fy, fx), np.interp(Y, fy, fp); xe = np.where(Y < FILO[0][0], 0, xe)
    # ángulo de la sección: 0 delante, pi/2 costado, pi espalda; empieza donde está el filo
    ini = np.where(Y < FILO[0][0], 0.0, np.clip(np.arctan2(xe / np.maximum(w, 1), (c - pe) / np.maximum(c - de, 1)), 0, 1.75)); an = ini + (np.pi - ini) * (1 - av)[None] ** .92; si, co = np.sin(an), np.cos(an); f = (np.abs(si) ** n + np.abs(co) ** n) ** (-1 / n); X = w * f * si; P = c + np.where(co > 0, de - c, c - at) * f * co
    # el filo cae exactamente en su sitio y la sección se acomoda a él
    X0, P0 = X[:, :1], P[:, :1]; k = np.exp(-((1 - av) / .13) ** 1.5)[None] * (Y >= FILO[0][0]); X = X + (xe - X0) * k; P = P + (pe - P0) * k
    # pliegues: rizo en la caída y tela recogida en la nuca
    q = v * np.pi; fo = paso(Y, 330, 560); on = 2.0 * np.sin(5 * q + .8) + 1.4 * np.sin(9 * q + 2.2) + .8 * np.sin(14 * q); P = P + fo * on * np.abs(co); X = X + fo * on * .5 * si
    ri = np.exp(-((1 - av) / .10) ** 2)[None] * paso(Y, 470, 545); P = P + 7 * ri * np.sin((Y - 470) / 14 + 1); X = X - 3.0 * ri * np.sin((Y - 470) / 11)
    V = H.mundo(X * np.where(v < 0, -1, 1), Y, P); uv = tubo_uv(nu, nv, False); p = Pieza("Manto", V, caras(nu, nv), uv, None, "manto", grosor=.0024, contorno=.0032, reves=True, nuv=(nu, nv)); p.op["v"] = v; return p


# ---- pesos ----------------------------------------------------------------------------------------------------------------
def orientar(p, ce=None):
    """Caras hacia fuera: se decide con el centro de cada sección."""
    if "nuv" not in p.op: return p
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); ce = np.repeat(V.mean(1), nv, 0) if ce is None else ce(p.V); f = np.array([g for g in p.F if max(g) < nu * nv]); n = np.cross(p.V[f[:, 1]] - p.V[f[:, 0]], p.V[f[:, 2]] - p.V[f[:, 1]]); m = p.V[f].mean(1) - ce[f[:, 0]]
    if (n * m).sum() < 0: p.F = [g[::-1] for g in p.F]
    return p


def suave_rejilla(W, nu, nv, cierra, n):
    A = W[:nu * nv].reshape(nu, nv, -1)
    for _ in range(n):
        B = np.concatenate([A[:1], A, A[-1:]], 0); A = (B[:-2] + 2 * B[1:-1] + B[2:]) / 4; B = np.concatenate([A[:, -1:], A, A[:, :1]], 1) if cierra else np.concatenate([A[:, :1], A, A[:, -1:]], 1); A = (B[:, :-2] + 2 * B[:, 1:-1] + B[:, 2:]) / 4
    return A.reshape(nu * nv, -1)


def reparte(W, de, **q):
    """Pasa peso del hueso «de» a otros, sin pasarse."""
    for n, v in q.items(): n = n.replace("_L", ".L").replace("_R", ".R"); v = np.clip(np.minimum(v, W[de]), 0, 1); W[de] = W[de] - v; W[n] = W.get(n, 0) + v
    return W


def tronco(V):
    """Pesos del tronco por alturas; la falda va con los muslos y las piernas, cada vez más hacia la orilla."""
    x, y = V[:, 0] / MM, H.alto(V[:, 2]); pe = 1 - paso(y, 285, 330); pel = paso(y, 312, 348); W = {"pecho": pe, "columna": np.clip(1 - pe - pel, 0, 1), "pelvis": pel}
    for s, la in ((1, "L"), (-1, "R")):
        k = s * x; W = reparte(W, "pecho", **{f"clavicula_{la}": .75 * paso(k, 20, 50) * paso(-y, -285, -240), f"brazo_{la}": .30 * paso(k, 42, 56) * paso(-y, -290, -250)})
    falda = W["pelvis"].copy()
    for s, la in ((1, "L"), (-1, "R")):
        lado = falda * paso(s * x, -34, 34); mu = .92 * paso(y, 372, 470) * lado; pi = .62 * paso(y, 505, 640) * lado; W = reparte(W, "pelvis", **{f"muslo_{la}": mu}); W = reparte(W, f"muslo.{la}", **{f"pierna_{la}": pi})
    return {k: np.clip(v, 0, 1) for k, v in W.items()}


def pesos_cerca(V, p, n=4):
    k = KDTree(len(p.V)); [k.insert(q, i) for i, q in enumerate(p.V)]; k.balance(); q = [k.find_n(v, n) for v in V]; I = np.array([[a[1] for a in f] for f in q]); D = 1 / (np.array([[a[2] for a in f] for f in q]) + 1e-5); D /= D.sum(1, keepdims=True); return {g: (w[I] * D).sum(1) for g, w in p.W.items()}


def mezclar(A, B, k): n = set(A) | set(B); return {g: A.get(g, 0) * (1 - k) + B.get(g, 0) * k for g in n}


def pesos_cuerpo(V, P, W, nombres, n=6):
    k = KDTree(len(P)); [k.insert(q, i) for i, q in enumerate(P)]; k.balance(); q = [k.find_n(v, n) for v in V]; I = np.array([[a[1] for a in f] for f in q]); D = 1 / (np.array([[a[2] for a in f] for f in q]) + .004); D /= D.sum(1, keepdims=True); M = (W[I] * D[..., None]).sum(1); M[M < .01] = 0; M /= np.maximum(M.sum(1, keepdims=True), 1e-9); return {g: M[:, i] for i, g in enumerate(nombres) if M[:, i].max() > 0}


def pesos_manto(p, P, W, nombres):
    """La capucha con la cabeza, los hombros con clavículas y brazos, y la capa con el tronco y, algo, con las piernas."""
    V = p.V; x, y = V[:, 0] / MM, H.alto(V[:, 2]); pr = H.perfil(V[:, 1]); nu, nv = p.op["nuv"]; T = tronco(np.stack([V[:, 0] * .8, V[:, 1], V[:, 2]], 1))
    for g in [g for g in T if g[:5] in ("muslo", "piern")]: b = .45 * T[g]; T["pelvis"] = T["pelvis"] + T[g] - b; T[g] = b
    ca = 1 - paso(y, 186, 226); cu = (1 - ca) * (1 - paso(y, 214, 246)); A = {g: v * (1 - ca - cu) for g, v in T.items()}; A["cabeza"] = ca; A["cuello"] = cu
    for s, la in ((1, "L"), (-1, "R")):   # sobre el brazo, la tela lo acompaña hasta el codo; detrás, queda en la espalda
        k = s * x; br = .78 * paso(k, 44, 66) * paso(y, 224, 262) * (1 - paso(y, 318, 372)) * (1 - paso(pr, 706, 722)); cl = .7 * paso(k, 22, 46) * paso(y, 216, 236) * (1 - paso(y, 250, 300)) * (1 - br); to = 1 - br - cl
        for g in list(A): A[g] = A[g] * np.clip(to, 0, 1)
        A[f"brazo.{la}"] = A.get(f"brazo.{la}", 0) + br; A[f"clavicula.{la}"] = A.get(f"clavicula.{la}", 0) + cl
    g = list(A); return dict(zip(g, suave_rejilla(np.stack([np.broadcast_to(A[k], len(V)) for k in g], 1), nu, nv, False, 14).T))


# ---- montaje ----------------------------------------------------------------------------------------------------------------
def rodear(p, bv, m, y0, y1, atras=702):
    """Que la prenda pase por fuera de lo que cubre: en cada altura, desde el eje hacia fuera, al menos m metros más allá de la última tela. Con el empujón alisado no hay desgarros."""
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv]; y = H.alto(V[:, 2]); c = np.array([0, float(H.fondo(684))]); D = np.zeros(len(V)); d = V[:, :2] - c; r = np.linalg.norm(d, axis=1); d = d / np.maximum(r, 1e-6)[:, None]; k = paso(y, y0 - 6, y0 + 4) * paso(-y, -y1 - 14, -y1) * paso(-H.perfil(V[:, 1]), -atras - 10, -atras)
    for i in np.nonzero(k > 0)[0]:
        h = bv.ray_cast(Vector((*(c + d[i] * .45), V[i, 2])), Vector((*-d[i], 0)), .45)[0]
        if h is not None: D[i] = max(0, np.linalg.norm(np.array(h[:2]) - c) + m - r[i]) * k[i]
    G = D.reshape(nu, nv); S = G.copy()
    for _ in range(10):
        A = np.pad(S, 1, mode="edge"); S = np.maximum((A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 4, G)
    for _ in range(3): A = np.pad(S, 1, mode="edge"); S = (A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 4
    p.V[:nu * nv, :2] += d * S.reshape(-1, 1); return p


def planchar(p, donde, n):
    """Quita arrugas de la malla: media de vecinos, n veces, donde el campo donde(x, y) vale 1."""
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); k = donde(V[..., 0] / MM, H.alto(V[..., 2]))[..., None]
    for _ in range(n): A = np.concatenate([V[:, -1:], V, V[:, :1]], 1); A = np.concatenate([A[:1], A, A[-1:]], 0); V = V + k * ((A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 4 - V)
    p.V[:nu * nv] = V.reshape(-1, 3); return p


def construir(P, F, W, nombres, manto_=True):
    """Todas las prendas. P, F: malla del cuerpo en la postura de la lámina; W y nombres: sus pesos."""
    br = W[:, [i for i, n in enumerate(nombres) if n.split(".")[0].rstrip("123") in ("brazo", "antebrazo", "mano", "pulgar", "indice", "corazon", "anular", "menique")]].sum(1) > .45; bv = BVHTree.FromPolygons([Vector(q) for q in P], [f for f in F if not any(br[i] for i in f)]); tu = orientar(tunica()); rodear(tu, bv, .0045, 206, 306, 900); planchar(tu, lambda x, y: paso(np.abs(x), 26, 36) * paso(y, 262, 276) * paso(-y, -326, -316), 26); tu.W = tronco(tu.V); sal = [tu]
    for s, la in ((-1, "R"), (1, "L")):
        m = orientar(manga(s)); nu, nv = m.op["nuv"]; b = np.array([n.endswith("." + la) and n.split(".")[0] in ("brazo", "antebrazo", "mano") for n in nombres]); q = (np.sign(P[:, 0]) == s) & (W[:, b].sum(1) > .8); B = pesos_cuerpo(m.V, P[q], W[q], nombres, 14); t = np.repeat(np.linspace(0, 1, nu), nv); an, ma = f"antebrazo.{la}", f"mano.{la}"; B[an] = B.get(an, 0) + B.pop(ma, 0); y = H.alto(m.V[:, 2]); k = .92 * paso(y, 296, 352); su = B[an] + B[f"brazo.{la}"]; B[an], B[f"brazo.{la}"] = su * k, su * (1 - k); B = {g: v for g, v in B.items() if g in (an, f"brazo.{la}", f"clavicula.{la}")}
        m.W = mezclar(pesos_cerca(m.V, tu), B, paso(t, 0, .34)); g = list(m.W); M = suave_rejilla(np.stack([np.broadcast_to(m.W[k], len(t)) for k in g], 1), nu, nv, True, 8); z = pesos_cerca(m.V[:nv], tu); k0 = paso(t, 0, .07)[:, None]; M = M * k0 + np.stack([np.tile(z.get(k, np.zeros(nv)), nu) for k in g], 1) * (1 - k0); m.W = dict(zip(g, M.T)); sal.append(m)
    x, y, pr = np.abs(tu.V[:, 0]) / MM, H.alto(tu.V[:, 2]), H.perfil(tu.V[:, 1]); S = catmull(np.array(SISA + SISA[:1], float), 120); ce = np.array([690, 256.0]); an = np.arctan2(S[:, 1] - ce[1], S[:, 0] - ce[0]); r = np.hypot(*(S - ce).T); i = np.argsort(an); de = np.hypot(pr - ce[0], y - ce[1]) / np.interp(np.arctan2(y - ce[1], pr - ce[0]), an[i], r[i], period=2 * np.pi); hueco = (de < .82) & (x > 28); tu.F = [f for f in tu.F if not all(hueco[v] for v in f)]; tu.op["sin_linea"] = paso(-de, -1.02, -.94) * (x > 28)   # la túnica se quita por dentro de las mangas
    fa = orientar(faja()); sal += [fa, *cabos(), orientar(nudo())]
    for p in sal:
        if p.W is None: p.W = pesos_cerca(p.V, tu)
        if p.nombre in ("Faja", "Nudo de la faja"): z = np.zeros(len(p.V)); p.W = {"pelvis": z + .55, "columna": z + .45}
        if p.nombre.startswith("Cabo"): orientar(p, lambda V: np.stack([V[:, 0], V[:, 1] + 1, V[:, 2]], 1)); k = 1 - paso(H.alto(p.V[:, 2]), 346, 366); p.W = mezclar(p.W, {"pelvis": .55 + 0 * k, "columna": .45 + 0 * k}, k)
    k = campana(H.alto(tu.V[:, 2]), 340, 13); tu.W = mezclar(tu.W, {"pelvis": 0 * k + .55, "columna": 0 * k + .45}, k)   # donde aprieta la faja, la túnica va con ella
    if manto_:
        ma = manto(); nu, nv = ma.op["nuv"]; orientar(ma); V, F_, n = [], [], 0
        for p in sal: V.append(p.V); F_ += [tuple(i + n for i in f) for f in p.F]; n += len(p.V)
        ropa = BVHTree.FromPolygons([Vector(v) for v in np.concatenate(V)], F_); rodear(ma, ropa, .0065, 214, 322); ma.W = pesos_manto(ma, P, W, nombres); sal.append(ma)
    return sal
