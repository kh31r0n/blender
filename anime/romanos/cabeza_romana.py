"""Cabezas de los romanos: la cara con sus controles (personajes/rostro.py), el cráneo con los contornos de la hoja y el dibujo de referencia/centurion_cabeza.jpeg pegado a la malla.

Todo va en píxeles de la cara (personajes/craneo.py): x + = izquierda del personaje, y hacia abajo desde el iris, z hacia quien mira. Para otra cara se copia CENTURION con RO.variante y se
cambian los contornos, las cejas, los ojos o la boca (ver LEGIONARIO). El dibujo se guarda por vistas como tono, tinta y barba; los colores los pone la ficha. Los ojos, las cejas, la boca
y el ceño son piezas animadas: lo dibujado debajo se borra.
"""
import papel as L, colores_romanos
import bpy
import numpy as np
from mathutils import Matrix, Vector
import acabado as A, base as B, craneo as CR, rostro as RO, cabeza as K, pintar as P, tema_anime as T
from craneo import t_
from cabeza import curva, paso, campana
from filtros import gauss, muestra, rellena
from tema_anime import G

ATRAS = -20   # esta mandíbula nace más atrás que la de los demás personajes: los límites entre cara y nuca, también
CRANEO = np.array([(-24, -168), (-42, -180), (-64, -189), (-92, -196), (-133, -199), (-170, -195), (-200, -187), (-222, -175), (-246, -156), (-262, -138), (-277, -115), (-287, -89), (-292, -62), (-293, -30), (-291, -10), (-287, 8), (-281, 26), (-275, 40)], float)
NUCA = t_((12, -285), (30, -279), (48, -271), (64, -264), (80, -258.5), (95, -255), (112, -253), (140, -254))


_col0 = CR.columna
def columna(y): return curva(t_((84, -70), (130, -74), (160, -74), (185, -66), (205, -57), (226, -57), (282, -60)), y), curva(t_((62, -255), (84, -254), (105, -252), (130, -253), (160, -257), (200, -270), (282, -300)), y), curva(t_((62, 100), (84, 103), (130, 105), (282, 106)), y), 0 * y + 2.0


# cabeza limpia de la que se parte: proporciones parecidas, sin pliegues (contornos de un hombre de mandíbula ancha)
BASE = dict(alto=t_((-215, -219), (-208, -213), (-118, -112), (-30, -24), (0, 0), (66, 67), (88, 90), (115, 118), (146, 152), (182, 219), (230, 238)), fondo=t_((-300, -302), (-264, -268), (-200, -236), (-140, -190), (-100, -134), (-50, -66), (0, -1), (20, 26), (43, 55), (60, 76)),
    ancho=t_((-170, 95.5), (-155, 107), (-140, 115), (-125, 121), (-110, 124.5), (-80, 127), (-50, 127), (-20, 126), (10, 124.5), (40, 121.5), (67, 118), (90, 117), (105, 116.5), (120, 113), (135, 107), (150, 99), (165, 88), (180, 73), (195, 55), (208, 36), (217, 20)),
    perfil=t_((-150, 4), (-104, 24), (-63, 32), (-23, 39), (-2, 28), (27, 42), (50, 54), (67, 59), (77, 52), (89, 30), (100, 30), (110, 28), (117, 23), (125, 22), (136, 16), (150, 24), (176, 30), (195, 27), (210, 14), (218, 0)),
    alcance=t_((-150, 90), (-60, 80), (-20, 34), (0, 20), (40, 18), (70, 21), (90, 34), (117, 46), (150, 54), (190, 56)), quijada=t_((75, -133), (100, -133), (130, -129), (150, -119), (165, -105), (180, -86), (193, -66), (205, -46), (217, -22)))
ALTURAS = t_((-240, -226), (-211, -199), (-120, -114), (-60, -58), (0, 0), (30, 34), (67, 78), (77, 87), (89, 95), (117, 125.6), (136, 137), (150, 150), (176, 176), (218, 216.5), (240, 238))   # de la cabeza de partida a esta: coronilla, ceja, iris, nariz, boca y barbilla
_cr, _af = CR.cabeza, CR.afinar


def cerrar(Q, F, agudo=115):
    """Tapa las muescas que deja en la esquina de la mandíbula el corte del cuello."""
    F = list(F)
    for _ in range(3):
        d = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; sig = {a: b for a, b in d if (b, a) not in d}; ant = {b: a for a, b in sig.items()}; hechos = set()
        for b in list(sig):
            if b not in ant or not (108 < Q[b, 1] < 165 and -140 < Q[b, 2] < -80): continue
            a, c_ = ant[b], sig[b]; u, v = Q[a] - Q[b], Q[c_] - Q[b]; g = np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))); n = np.cross(Q[c_] - Q[b], Q[a] - Q[b])
            if g < agudo and n[0] * np.sign(Q[b, 0]) > 0 and not {a, b, c_} & hechos: F.append((c_, b, a)); hechos |= {a, b, c_}
    return F


_liso = lambda v, k=3: np.convolve(np.r_[[v[0]] * k, v, [v[-1]] * k], np.ones(2 * k + 1) / (2 * k + 1), "valid")
_partida = []
def cabeza(c):
    """Malla a los contornos de la cara c, sin pliegues: cada altura se estira en fondo entre el canto de la mandíbula y el perfil, y en ancho, por igual. Devuelve puntos en píxeles y caras."""
    if not _partida:
        k = CR.columna; CR.columna = _col0; Q, F = _cr(BASE); CR.columna = k; y, q = BASE["quijada"]; tope = curva((np.r_[q, 30], np.r_[y, y[-1] + 2]), Q[:, 2]) + 2.5; Q[:, 1] = np.where((Q[:, 2] > q[0]) & (Q[:, 1] > tope), tope, Q[:, 1]); fu = (Q[:, 1] > 92 + 40 * paso(Q[:, 2], -165, -140)) & (Q[:, 2] < -136); F = [f for f in cerrar(Q, F) if not any(fu[i] for i in f)]; us = np.unique(np.concatenate([np.array(f) for f in F])); ix = np.full(len(Q), -1); ix[us] = np.arange(len(us)); _partida.extend((Q[us], [tuple(int(ix[i]) for i in f) for f in F]))
    Q, F = _partida[0].copy(), _partida[1]; b = CR.arbol(Q, F); ys = np.arange(-170, 217, 3.0); y1 = curva(ALTURAS, ys); p0 = _liso(np.array([CR.perfil(b, k) for k in ys]), 1); q0 = np.interp(ys, *BASE["quijada"]); p1, q1 = curva(c["perfil"], y1), curva(c["quijada"], y1); q1 = np.where(y1 < c["quijada"][0][0], c["quijada"][1][0], q1); I = lambda v: np.interp(Q[:, 1], ys, v); zq0, zq1, zp0, zp1 = map(I, (q0, q1, p0, p1)); t = (Q[:, 2] - zq0) / np.maximum(zp0 - zq0, 20)
    lado = np.exp(-(np.abs(Q[:, 0]) / curva(c["alcance"], curva(ALTURAS, Q[:, 1]))) ** 2.4); media = zq0 + t * (zp0 - zq0) + (zq1 - zq0) * (1 - np.clip(t, 0, 1))   # el perfil exacto, solo cerca del eje; a los lados, la forma de partida
    Z = np.where(t > 0, media + lado * (zp1 - zp0) * np.clip(t, 0, 1), Q[:, 2] + zq1 - zq0); w = paso(Q[:, 1], -165, -110); Q[:, 2] = Q[:, 2] * (1 - w) + Z * w; Q[:, 1] = curva(ALTURAS, Q[:, 1])
    C = c.get("craneo", CRANEO); cz, cy = -128.0, -62.0; b = CR.arbol(Q, F); an = lambda z, y: np.degrees(np.arctan2(-(z - cz), -(y - cy))); t = an(C[:, 0], C[:, 1]); R = np.hypot(C[:, 0] - cz, C[:, 1] - cy)
    def llega(g): d = Vector((0, -np.cos(np.radians(g)), -np.sin(np.radians(g)))); h = b.ray_cast(Vector((0, cy, cz)) + d * 400, -d)[0]; return (h - Vector((0, cy, cz))).length
    te = np.arange(t[0], t[-1] + .1, 3.0); k = curva((t, R), te) / np.array([llega(g) for g in te]); a = an(Q[:, 2], Q[:, 1]); k = 1 + (np.interp(a, te, k) - 1) * paso(a, t[0] - 5, t[0] + 20) * paso(-a, -t[-1] - 12, -t[-1] + 8); Q[:, 1:] = [cy, cz] + (Q[:, 1:] - [cy, cz]) * k[:, None]
    for _ in range(3): b = CR.arbol(Q, F); y = c["ancho"][0]; r = np.array([v / CR.ancho(b, k, z0=-230 if k < -40 else -150 + ATRAS) for k, v in zip(*c["ancho"])]); k = curva((np.r_[y[0] - 45, y, y[-1] + 40], np.r_[1, r, r[-1]]), Q[:, 1]); Q[:, 0] *= k
    b = CR.arbol(Q, F); y, z = NUCA; d = np.array([(lambda h: h.z if h else np.nan)(b.ray_cast(Vector((0, k, -600)), Vector((0, 0, 1)))[0]) for k in y]); d[np.isnan(d) | (d > -205)] = np.nan; n = np.flatnonzero(~np.isnan(d))[-1]; y, z, d = y[:n + 1], z[:n + 1], d[:n + 1]; q0 = -150 + ATRAS; k = (np.interp(Q[:, 1], y, z) - q0) / (np.interp(Q[:, 1], y, d) - q0); Q[:, 2] = np.where((Q[:, 2] < q0) & (Q[:, 1] > y[0]), q0 + (Q[:, 2] - q0) * k, Q[:, 2]); return Q, F


def afinar(Q, F, c):
    """Mandíbula exacta sobre la malla fina: el ancho pedido a cada altura y, por detrás del punto más ancho, el mismo ancho hasta la profundidad de la quijada. Así queda un canto."""
    a_ = ATRAS; y = np.arange(48, c["quijada"][0][-1], 3.0); Q = Q.copy()
    for _ in range(3): b = CR.arbol(Q, F); r = curva(c["ancho"], y) / np.array([CR.ancho(b, k, z0=-150 + a_) for k in y]); r = np.convolve(np.r_[[r[0]], r, [r[-1]]], [.25, .5, .25], "valid"); Q[:, 0] *= 1 + (np.interp(Q[:, 1], y, r) - 1) * paso(Q[:, 1], 36, 52) * paso(Q[:, 2], -150 + a_, -132 + a_)
    b = CR.arbol(Q, F); w = np.array([CR.ancho(b, k, z0=-150 + a_) for k in y]); zw = np.array([(lambda h: h.z if h else -100.0)(b.ray_cast(Vector((v - 1.2, k, 400)), Vector((0, 0, -1)))[0]) for k, v in zip(y, w)]); W, zw, zq = np.interp(Q[:, 1], y, w) * .985, np.interp(Q[:, 1], y, zw), curva(c["quijada"], Q[:, 1])
    k = paso(Q[:, 1], 84, 100) * paso(-Q[:, 1], -y[-1] - 4, -y[-1] + 6) * paso(Q[:, 2], zq - 6, zq - 1) * paso(-Q[:, 2], -zw - 3, -zw + 5); Q[:, 0] += np.sign(Q[:, 0]) * np.maximum(W - np.abs(Q[:, 0]), 0) * k * (np.abs(Q[:, 0]) > 8); return Q


CENTURION = dict(
    alto=t_((-215, -203), (-208, -197), (-118, -112), (-30, -26), (0, 0), (66, 76), (88, 93), (115, 125), (146, 161), (182, 211), (230, 252)),
    fondo=t_((-300, -312), (-264, -279), (-200, -244), (-140, -194), (-100, -138), (-50, -68), (0, -1), (20, 28), (43, 56), (60, 76)),
    oreja=dict(ancho=152, fondo=62, nace=-147, baja=11.5, alto=1.087),
    ancho=t_((-170, 89), (-163, 99), (-153, 108), (-142, 115.5), (-126, 123.5), (-110, 129), (-94, 132.5), (-78, 134), (-62, 135), (-46, 134), (-22, 131), (10, 124.5), (40, 120), (70, 117), (98, 115), (114, 113.5), (130, 111.5), (140, 108), (152, 100.5), (164, 91), (176, 80), (191, 63), (204, 44), (213, 25), (217, 14)),
    perfil=t_((-150, 3), (-134, 15.5), (-118, 24), (-102, 29.7), (-86, 32.8), (-70, 36), (-54, 38.3), (-38, 42), (-24, 46.5), (-14, 45.5), (-6, 40), (3, 36), (14, 41.5), (26, 47.7), (42, 52.4), (58, 56.4), (70, 60.6), (79, 62), (88, 54), (95, 36), (106, 32), (114, 33.6), (122, 31), (130, 25.7), (138, 28), (146, 25), (154, 21), (164, 20.2), (178, 24.2), (190, 25), (202, 21), (210, 13), (216, 0)),
    alcance=t_((-150, 90), (-60, 80), (-20, 34), (0, 20), (40, 18), (70, 22), (90, 30), (117, 46), (150, 54), (190, 56), (212, 48)),
    quijada=t_((75, -150), (100, -149), (120, -146), (144, -139), (164, -123), (180, -96), (193, -65), (205, -38), (214, -12)),
    ojo=dict(sup=t_((29.5, 3.4), (34, -1.6), (42, -5.6), (54, -7.9), (66, -7.8), (75, -4.6), (85, 1.6), (88, 3.2)), inf=t_((29.5, 4.0), (36, 7.6), (46, 10.7), (58, 11.4), (69, 9.8), (78, 6.4), (85, 3.4), (88, 3.4)), pestana=t_((29.5, 1.8), (37, 3.0), (48, 4.0), (62, 4.4), (76, 4.4), (88, 2.8)),
             cierre=t_((29.5, 3.8), (43, 9.4), (57, 10.6), (74, 7.6), (88, 3.4)), arco=t_((29.5, 3.8), (43, -2.6), (57, -5.6), (74, -3.0), (88, 2.6)), iris=(56.4, 0.4, 9.6, 9.9), pliegue=[(38, -11), (54, -13.6), (73, -11.4), (92, -3.4)]),
    ceja=(t_((14, -16.5), (17, -19.5), (30, -22.6), (44, -26.6), (60, -32.5), (72, -37), (80, -39), (88, -35), (98, -27), (108, -18.5)), t_((14, -14), (17, -11), (30, -11.4), (44, -13.4), (60, -19.6), (72, -24.6), (80, -26.8), (88, -25), (98, -21.4), (108, -18))),
    boca=dict(y=125.4, medio=49, cae=-4.6), quijada_y=(131, 145),
    trazos=(("Entrecejo", "medio", [(12, -10), (7.2, -18), (6.8, -27), (10, -37), (15.4, -46)], 1.8, "fino", 2, "ceño"), ("Frente", "suave", [(-76, -64), (-44, -62.4), (0, -59.6), (44, -62.4), (76, -64)], 1.5, "fino", 0)),
    sombras=(), claros=(), barba=None,
    pelo=[(0, -88), (25, -88), (50, -88), (76, -90), (None, -92, -88), (None, -60, -97), (None, -24, -117), (None, 36, -124), (None, 36, -141), (None, 5, -150), (None, -15, -157), (None, -27, -185), (None, -12, -208), (None, 8, -216), (None, 46, -213), (None, 66, -203), (None, 99, -205), (90, 112, -222), (66, 126, -245), (40, 132, -252), (20, 134, -254), (0, 135, -255), (0, 135, -255.1), "fondo"])

# otros soldados con el mismo cráneo
LEGIONARIO = RO.variante(CENTURION,
    ancho=t_((-170, 89), (-163, 99), (-153, 108), (-142, 115.5), (-126, 123.5), (-110, 129), (-94, 132), (-78, 133), (-62, 133), (-46, 132), (-22, 129), (10, 123), (40, 118), (70, 113.5), (98, 109), (114, 105.5), (130, 101), (140, 97), (152, 88), (164, 77), (176, 65), (191, 48), (204, 33), (213, 20), (217, 12)),
    ceja=(t_((13, -22), (16, -25.4), (24, -27.4), (38, -30), (54, -33), (68, -35), (80, -35.6), (90, -33), (100, -27), (107, -21)), t_((13, -21), (16, -17.6), (24, -17.4), (38, -19.4), (54, -22), (68, -24.6), (80, -26), (90, -25.8), (100, -23.6), (107, -20.4))),
    ojo=dict(CENTURION["ojo"], sup=t_((29.5, 3.4), (34, -2.8), (42, -7.6), (54, -10.4), (66, -10.0), (75, -6.6), (85, 0), (88, 2.2)), pliegue=[(38, -14), (54, -18), (73, -15.6), (92, -6)]), boca=dict(y=126, medio=46, cae=-1.0), trazos=(), liso=True)
CARAS = {"centurion": CENTURION, "legionario": LEGIONARIO}


# ---- dibujo -----------------------------------------------------------------------------------------------------------------
DIR = {"F": (0, -1, 0), "P": (-1, 0, 0), "D": (0, 1, 0)}


def pixel(Q, v, H=L.CABEZA):
    """Píxeles de la cara -> columna y fila de la hoja (sin recortar)."""
    k = L.CARA_PX / L.K_; mm = H.mm; x0 = {"F": H.eje["F"], "P": H.eje["P"] - L.CARA_Y / mm, "D": H.eje["D"]}[v]; y0 = H.suelo - L.CARA_Z / mm; u = {"F": Q[..., 0], "P": Q[..., 2], "D": -Q[..., 0]}[v]; return x0 + u / k, y0 + Q[..., 1] / k


def _cara_de(v, h, w, H=L.CABEZA):
    """Al revés: píxeles de la cara (horizontal y vertical) de cada punto del recorte de la vista."""
    k = L.CARA_PX / L.K_; o = pixel(np.zeros(3), v, H); X, Y = np.meshgrid(np.arange(w) + H.caja[v][0] + .5, np.arange(h) + H.caja[v][1] + .5); return (X - o[0]) * k * (-1 if v == "D" else 1), (Y - o[1]) * k


def zonas_animadas(c, x, y, v):
    """Lo que tapan los ojos y las cejas, la boca y el ceño (1 = borrar). De perfil, x es la profundidad."""
    by = c["boca"]["y"]
    if v == "P": return paso(x, -52, -47) * paso(y, -18, -14) * paso(-x, -14, -8) * paso(-y, -15, -12), paso(x, -26, -20) * paso(y, by - 9, by - 6) * paso(-y, -by - 9, -by - 6), 0 * x
    a = np.abs(x); o = c["ojo"]; s, i = curva(o["sup"], a), curva(o["inf"], a); oj = paso(a, 25, 28) * paso(-a, -108, -100) * paso(y, s - 9, s - 7) * paso(-y, -i - 4.5, -i - 3); bo = paso(-a, -57, -53) * paso(y, by - 9, by - 7) * paso(-y, -by - 9, -by - 7); return oj, bo, paso(a, 3, 5) * paso(-a, -25, -22) * paso(y, -54, -50) * paso(-y, 4, 7)


GUIAS = ((704, 707), (757, 759), (778, 781), (903, 906), (947, 950), (1057, 1060))   # filas de la hoja con una raya que cruza el dibujo (calcar.sin_guias)


def sin_restos(ti, v, x):
    """Quita la tinta que queda de las rayas: la que no sigue ni por encima ni por debajo."""
    ti = ti.copy(); y0 = L.CABEZA.caja[v][1]
    for a, b in GUIAS:
        a, b = a - y0 - 5, b - y0 + 6; m = np.maximum(ti[a - 3:a].max(0), ti[b:b + 3].max(0)); m = np.max([np.roll(m, k) for k in range(-4, 5)], 0); k = paso(m, .15, .45)
        ti[a:b] *= k
    return ti


_hecho = {}
def laminas(c, barba=True):
    """Imágenes de la hoja por vista: «piel» (tono, tinta y barba o pelo rapado) y «oreja»."""
    q = (barba, bool(c.get("liso")), c["boca"]["y"])
    if q in _hecho: return _hecho[q]
    D = P.Dibujo("cabeza", L.CABEZA, "FPD"); eP, eB, eR = P.lum("piel cabeza"), P.lum("barba"), P.lum("rapado"); sal = {"dibujo": D}
    for v, d in D.v.items():
        co, to, ti, de = d["color"], d["tono"], d["tinta"], d["dentro"]; h, w = to.shape; x, y = _cara_de(v, h, w); ti = sin_restos(ti, v, x); sat = (co.max(-1) - co.min(-1)) / np.maximum(co.max(-1), .01); ga = paso(-gauss(sat, 1.6), -.315, -.265) * (np.load(L.os.path.join(L.CONS, f"hoja_cabeza_{v}.npz"))["dentro"]); ga = ga * np.where(y > 226, 0, 1)
        if v == "D": ga = np.where((np.hypot(x / 116, (y + 118) / 88) < 1.02) & (y < 0), 1.0, ga)   # la coronilla, rapada como en las otras vistas
        gr = np.maximum(paso(gauss(ga, 1.2), .3, .7), 0); oj, bo, ce = zonas_animadas(c, x, y, v) if v != "D" else (0 * x,) * 3; ore = paso(-np.hypot((x + 180) / 40, (y - 33) / 63), -1.07, -.98) if v == "P" else 0 * x; pre = paso(gauss(ga, 1.5), .1, .9)
        wp = paso(gauss(1 - ga, 1.5), .80, .97) * de; wg = paso(gauss(ga, 1.5), .80, .97) * de; quita = np.maximum(np.maximum(oj, bo), ore); tp = rellena(np.interp(to, eP, P.RAMPA), wp * (1 - quita), .68); tg = rellena(np.where((y > 0) & (v != "D"), np.interp(to, eB, P.RAMPA), np.interp(to, eR, P.RAMPA)), wg * (1 - ore), .66)
        if v == "D": tg = np.where(np.hypot(x / 116, (y + 118) / 88) < 1.05, .66, tg)
        tin = ti * paso(gauss(de, 1.0), .5, .9) * (1 - np.maximum(quita, ce))
        if v == "P": tin = tin * (1 - paso(-x, 215, 235) * paso(y, 60, 80))
        if not barba: k = gr * (y > 0); tin = tin * (1 - paso(gauss(k, 1.5), .1, .6)); gr = gr * (y <= 0)
        if c.get("liso"): tin = tin * np.where(np.abs(y + 60) < 48, .0, .55); tp = .5 * tp + .5 * np.maximum(tp, .62)
        im = lambda k, *a: P.imagen(f"Cabeza {k} {v}{'' if barba else ' afeitada'}{' lisa' if c.get('liso') else ''}", np.dstack(a)[::-1]); sal[v] = dict(tam=(w, h), piel=im("piel", tp * (1 - gr) + tg * gr, tin, gr))
        sal[v]["oreja"] = im("oreja", rellena(np.interp(to, eP, P.RAMPA), wp, .55), ti * paso(gauss(de, 1.0), .5, .9) * (1 - pre), 0 * tp) if v != "D" else sal[v]["piel"]
    _hecho[q] = sal; return sal


def pegar(o, Lm, modo="piel", H=L.CABEZA):
    """Atributos del dibujo: sitio en cada vista (hF, hP, hD), reparto (hW), cuánta tinta (hT), lo que mira al suelo (hB) y la nariz (hN). El objeto está en el espacio de la cara."""
    n = len(o.data.vertices); V, N = np.empty(n * 3), np.empty(n * 3); (o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices).foreach_get("co", V); o.data.vertices.foreach_get("normal", N); Q, N = CR.a_q(V.reshape(-1, 3)), N.reshape(-1, 3); f = {v: np.abs(N[:, 0]) if v == "P" else np.maximum(N @ np.array(DIR[v], float), 0) for v in DIR}
    w = np.stack([np.maximum(f[v] * (1.25 if v == "F" else 1), .02) ** 12 for v in DIR], 1); w /= w.sum(1, keepdims=True); ti, bajo, na = np.ones(n), np.zeros(n), np.zeros(n)
    if modo == "piel": ti = paso(np.maximum.reduce([f[v] for v in DIR]), .22, .45); bajo = paso(Q[:, 1], 110, 140) * paso(-N[:, 2], .70, .92); ti *= 1 - bajo; k = (paso(-np.abs(Q[:, 0]), -46, -37) * paso(Q[:, 1], 42, 56) * paso(-Q[:, 1], -112, -102) * paso(Q[:, 2], -60, -30))[:, None]; w = w * (1 - k) + k * np.array([1.0, 0, 0]); na = k[:, 0]
    if modo == "oreja": w = np.stack([paso(f["F"], .45, .8), 1 - paso(f["F"], .45, .8), 0 * f["F"]], 1)
    at = lambda k, tipo, c, a: o.data.attributes.new(k, tipo, "POINT").data.foreach_set(c, np.asarray(a, np.float32).ravel())
    for v in DIR: x, y = pixel(Q, v, H); W, h = Lm[v]["tam"]; at("h" + v, "FLOAT_VECTOR", "vector", np.stack([(x - H.caja[v][0]) / W, 1 - (y - H.caja[v][1]) / h, 0 * x], 1))
    at("hW", "FLOAT_VECTOR", "vector", w); [at(k, "FLOAT", "value", a) for k, a in (("hT", ti), ("hB", bajo), ("hN", na), ("hC", paso(Q[:, 1], -20, 30) * paso(Q[:, 2], -186, -166)))]


def mezcla_vistas(g, Lm, cual):
    """Tono, tinta y tercera capa ya repartidos entre las vistas."""
    at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n); W = at("hW").outputs["Vector"]; s = None
    if cual == "piel": vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); lado = g.m("ABSOLUTE", g.xyz(g.vm("NORMALIZE", vt.outputs[0]))[0]); W = g.mezcla(g.por(at("hN").outputs["Fac"], g.rampa(lado, .80, .90)), W, (0, 1, 0), "VECTOR")   # la nariz: de lado, con el dibujo de perfil
    W = g.xyz(W)
    for v, w in zip(DIR, W): t = g.n("ShaderNodeTexImage", image=Lm[v][cual], extension="EXTEND", interpolation="Cubic"); g.con(at("h" + v).outputs["Vector"], t.inputs[0]); q = g.vm("SCALE", t.outputs[0], esc=w); s = q if s is None else g.vm("ADD", s, q)
    r, v, a = g.xyz(s); return r, g.por(v, at("hT").outputs["Fac"]), a, at


def material_piel(Lm, piel, barba, pelo):
    """Piel con el dibujo de la hoja; donde hay barba corta o pelo rapado, su color (barba) o una mezcla de piel y pelo."""
    m = bpy.data.materials.new("Piel de la cara"); g = G(arbol=m.node_tree); to, ti, pe, at = mezcla_vistas(g, Lm, "piel"); vi = A.luz_viva(g, .26); ba = at("hB").outputs["Fac"]; tp = g.suma(g.suma(g.por(to, g.resta(1, ba)), g.por(ba, .28)), vi); tb = g.suma(g.por(to, g.resta(1, g.por(ba, .55))), g.por(vi, .8)); c0 = A.rampa(g, tp, piel, P.RAMPA); ra = g.mezcla(.45, c0, A.rampa(g, tb, pelo, P.RAMPA))
    c = g.mezcla(at("hC").outputs["Fac"], ra, A.rampa(g, tb, barba, P.RAMPA)); c = g.mezcla(g.rampa(pe, .30, .70), c0, c); T._sale(g, g.mezcla(g.por(ti, .94), c, T.tono(P.TINTA, "Sombra"))); m["gama"] = f"{piel}, {barba}, {pelo}"; m.diffuse_color = T.lin_de(piel); return m


def material_oreja(Lm, piel):
    m = bpy.data.materials.new("Oreja dibujada"); g = G(arbol=m.node_tree); to, ti, _, _ = mezcla_vistas(g, Lm, "oreja"); T._sale(g, g.mezcla(g.por(ti, .94), A.rampa(g, g.suma(to, A.luz_viva(g, .26)), piel, P.RAMPA), T.tono(P.TINTA, "Sombra"))); m["gama"] = piel; m.diffuse_color = T.lin_de(piel); return m


def en_el_cuerpo(c):
    """Puntos y caras de la cabeza en su sitio del cuerpo (lo que tapa el cuello)."""
    Q, F = cabeza(c); V = CR.mundo(Q); return (V - [0, CR.CARA_Y, CR.CARA_Z]) * L.CARA_ESC + [0, L.CARA_Y, L.CARA_Z], F


def solo_cuello(c):
    """Qué puntos de la hoja de la cabeza son cuello: piel, y fuera del contorno de la cara."""
    q = c["quijada"]
    def f(v, Q, p, X):
        k = L.CARA_PX / L.K_; o = pixel(np.zeros(3), v); x, y = (Q[..., 0] - o[0]) * k, (Q[..., 1] - o[1]) * k; s = np.ones(x.shape)
        if v == "F": s = paso(np.abs(x) - np.interp(y, *c["ancho"], right=0), 5, 11) + paso(y, 219, 226); s = s * paso(-np.abs(x), -300, -255) 
        if v == "P": s = paso(np.interp(y, *q) - x, 5, 12) * paso(y, 88, 96) + paso(y, 219, 226)
        if v == "D": s = paso(y, 128, 140)
        return np.clip(s, 0, 1)
    return f


FUERA = ("Borde de la cara", "Pliegue de oreja", "Músculo del cuello", "Cuello")   # ya vienen en el dibujo
LINEA = 1.75   # contorno de la cabeza respecto al de personajes/, para el trazo de la hoja


def al_cuerpo(o, r):
    """Cuelga la pieza del hueso de la cabeza, a la escala y en el sitio de la hoja del cuerpo."""
    b = r.data.bones["cabeza"]; o.parent, o.parent_type, o.parent_bone = r, "BONE", "cabeza"; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); o.matrix_basis = Matrix.Translation((0, L.CARA_Y, L.CARA_Z)) @ Matrix.Scale(L.CARA_ESC, 4) @ Matrix.Translation((0, -CR.CARA_Y, -CR.CARA_Z))


def construir(c, r, col, barba=True):
    """Cabeza completa sin pelo, colgada del esqueleto r. col: colores de la ficha. Devuelve {"cabeza": objeto, "rasgos": [objetos], "laminas": imágenes}."""
    CR.cabeza, CR.afinar, CR.columna = cabeza, afinar, columna; D = RO.construir(c, col["piel"], col["iris"], col.get("ceja", col["pelo"]), col.get("barba", col["pelo"]), P.TINTA); cu = D["cuello"]; bpy.data.objects.remove(cu); ra = []
    for o in D["rasgos"]:
        if o.name.startswith(FUERA): bpy.data.objects.remove(o)
        else: ra.append(o)
    ca = D["cabeza"]; Lm = laminas(c, barba); pegar(ca, Lm); ca.data.materials[0] = material_piel(Lm, col["piel"], col.get("barba", col["pelo"]), col["pelo"]); mo = material_oreja(Lm, col["piel"])
    for o in [ca, *ra]:
        q = o.modifiers.get("Línea")
        if q: q.thickness *= LINEA
        if o.name.startswith("Oreja"): pegar(o, Lm, "oreja"); o.data.materials[0] = mo
        al_cuerpo(o, r)
    bpy.context.view_layer.update(); return dict(cabeza=ca, rasgos=ra, laminas=Lm)
