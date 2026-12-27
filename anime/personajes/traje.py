"""Traje de los personajes: chaqueta, pantalón, camisa, corbata y complementos, por secciones, con las medidas calcadas de la lámina (píxeles).

Todo se construye en la postura base.LAMINA y se guarda en reposo. Cada prenda es una rejilla con su UV (u alrededor, v a lo largo), así que sirve
para cualquier color y para repintarla. En las tablas, «y» es la altura en el papel; «ancho» y «filo», píxeles desde el eje del cuerpo en la vista de
frente; «p», píxeles del perfil (más grande = más adelante).
"""
import math
import numpy as np
import lamina as L
from cabeza import catmull, curva, paso, campana

t_ = lambda *q: (np.array([a for a, _ in q], float), np.array([b for _, b in q], float))
MM = L.MM


# ---- pieza --------------------------------------------------------------------------------------------------------
class Pieza:
    """Malla en la postura de la lámina: puntos, caras, UV por vértice y peso de cada hueso."""
    def __init__(s, nombre, V, F, uv, W, mat, **k): s.nombre, s.V, s.F, s.uv, s.W, s.mat = nombre, np.asarray(V, float).reshape(-1, 3), [tuple(int(i) for i in f) for f in F], np.asarray(uv, float).reshape(-1, 2), W, mat; s.op = k; s.campos = k.pop("campos", {})


def caras(nu, nv, cierra=False, quita=None):
    """Caras de una rejilla nu × nv (índice i·nv + j). cierra: la última columna se une con la primera."""
    m = nv if cierra else nv - 1; return [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu - 1) for j in range(m) if not (quita and quita(i, j))]


def uv_rejilla(nu, nv): return np.stack(np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu)), -1).reshape(-1, 2)
def afuera(V, F):
    """Orienta las caras hacia fuera por el signo del volumen."""
    q = np.array([f[:3] for f in F]); a, b, c = (V[q[:, i]] - V.mean(0) for i in range(3)); return F if (a * np.cross(b, c)).sum() > 0 else [f[::-1] for f in F]


def pesos(n, **q): W = {k: np.broadcast_to(np.asarray(v, float).ravel() if np.ndim(v) else v, n).copy() for k, v in q.items()}; return W
def mundo(x, y, p): """Desde el papel: x con signo (+ = izquierda del personaje), en píxeles desde el eje; y; p."""; x, y, p = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(p, float)); return np.stack([x * MM, L.py_(p), L.z(y)], -1)


# ---- volumen del torso ---------------------------------------------------------------------------------------------
# la mitad del cuerpo vista desde arriba es media superelipse: ancho al costado (con el costado en «centro»), filo de delante y espalda
ANCHO = t_((380, 25), (386, 27.5), (391, 31), (395.5, 35.5), (400, 45), (404, 55), (407.5, 65), (411, 74), (413.5, 78.2), (417, 79), (425, 77.5), (440, 73), (460, 68.5), (480, 64.5), (500, 61), (511, 59), (530, 56.5), (545, 57.8), (560, 61.8), (580, 65), (600, 68), (620, 70.3), (645, 71.5))
CENTRO = t_((380, 517), (420, 517), (470, 518), (530, 526), (580, 531), (645, 536))
ESPALDA = t_((380, 512), (389, 510.0), (396, 506.4), (402, 500.6), (410, 495), (421, 490), (432, 487), (445, 485), (458, 484), (468, 485), (480, 487), (492, 490), (505, 493), (520, 496), (535, 497.5), (550, 497.5), (562, 496), (578, 493), (595, 490), (610, 488), (630, 486), (645, 485.5))
FILO = t_((380, 22), (385, 22.8), (400, 24.8), (420, 25.4), (440, 24.8), (460, 23.6), (480, 21.6), (500, 19.4), (520, 17.6), (530, 17.2), (550, 17.8), (570, 19.6), (590, 23), (605, 26.5), (620, 32), (632, 37.5), (640, 43.5), (643, 51))   # borde de la chaqueta: vuelta de la solapa y delantero
FILO_P = t_((380, 522), (385, 527), (392, 535), (401, 545), (411, 554), (420, 560), (433, 567), (446, 573), (463, 579), (480, 583), (497, 586), (510, 587.5), (530, 588.5), (560, 589.5), (590, 590), (610, 589), (630, 587), (645, 584))
N_DEL = t_((380, 2.0), (398, 1.8), (408, 1.65), (414, 1.7), (425, 1.9), (450, 2.25), (500, 2.5), (560, 2.5), (645, 2.5))
N_TRAS = t_((380, 2.0), (398, 2.0), (408, 1.9), (414, 2.0), (430, 2.4), (470, 2.6), (560, 2.5), (645, 2.6))
CAMISA_P = t_((380, 540), (396, 551), (408, 556.5), (418, 561), (433, 568), (450, 575), (470, 581), (490, 585), (505, 586), (530, 585.5), (556, 584), (570, 580), (580, 576))


def torso_p(x, y, atras=False, dentro=0.0):
    """Perfil (p) de la chaqueta a x píxeles del eje, por delante o por detrás. dentro: píxeles hacia dentro."""
    x = np.abs(np.asarray(x, float)); y = np.asarray(y, float); w, c = curva(ANCHO, y) - dentro, curva(CENTRO, y); q = np.clip(x / w, 0, .9999)
    if atras: n = curva(N_TRAS, y); return c - (c - curva(ESPALDA, y) - dentro) * (1 - q ** n) ** (1 / n)
    n = curva(N_DEL, y); e = np.clip(curva(FILO, y) / curva(ANCHO, y), 0, .95); f = (curva(FILO_P, y) - c) / (1 - e ** n) ** (1 / n); return c + (f - dentro) * (1 - q ** n) ** (1 / n)


def camisa_p(x, y, m=0.0):
    x = np.abs(np.asarray(x, float)); y = np.asarray(y, float); c = curva(CENTRO, y); w = 25 + 21 * paso(y, 398, 440); q = np.clip(x / w, 0, .9999); n = 2.0; return c + (curva(CAMISA_P, y) - c) * (1 - q ** n) ** (1 / n) + m


def normal_torso(x, y, atras=False, f=None):
    """Dirección hacia fuera en (x, y, p), en píxeles."""
    f = f or (lambda a, b: torso_p(a, b, atras)); e = 1.0; x, y = np.asarray(x, float), np.asarray(y, float); dx = (f(x + e, y) - f(x - e, y)) / (2 * e); dy = (f(x, y + e) - f(x, y - e)) / (2 * e); s = -1 if atras else 1; n = np.stack(np.broadcast_arrays(-dx * s, -dy * s, np.full_like(dx, s, float)), -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def sobre(x, y, d=0.0, atras=False, camisa=False):
    """Punto del mundo sobre la chaqueta (o la camisa) a d píxeles por fuera."""
    f = camisa_p if camisa else (lambda a, b: torso_p(a, b, atras)); x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); n = normal_torso(x, y, atras, f); q = np.stack([x, y, f(x, y)], -1) + n * np.asarray(d, float)[..., None] if np.ndim(d) else np.stack([x, y, f(x, y)], -1) + n * d; return mundo(q[..., 0], q[..., 1], q[..., 2])


# ---- pesos --------------------------------------------------------------------------------------------------------
def pesos_torso(V):
    """Tronco: pelvis, columna y pecho por altura; clavículas y un poco de brazo en los hombros; muslos en el faldón."""
    x, z = V[:, 0], V[:, 2]; y = L.SUELO - z / MM; pe = 1 - paso(y, 485, 535); pel = paso(y, 535, 585); co = np.clip(1 - pe - pel, 0, 1); W = {"pecho": pe, "columna": co, "pelvis": pel}
    for s, lado in ((1, "L"), (-1, "R")):
        k = np.clip(s * x / MM, 0, None); cl = paso(k, 28, 66) * paso(y, 470, 425) * .75; br = paso(k, 52, 84) * paso(y, 520, 440) * .30; mu = .42 * paso(y, 590, 650) * paso(s * x / MM, -22, 30)
        for n, v, de in ((f"clavicula.{lado}", cl, "pecho"), (f"brazo.{lado}", br, "pecho"), (f"muslo.{lado}", mu, "pelvis")): v = np.minimum(v, W[de]); W[de] = W[de] - v; W[n] = v
    return W


def pesos_cerca(V, pieza):
    """Los de la pieza en el punto más cercano: para lo que va cosido encima."""
    from mathutils.kdtree import KDTree
    k = KDTree(len(pieza.V)); [k.insert(p, i) for i, p in enumerate(pieza.V)]; k.balance(); q = [k.find_n(p, 4) for p in V]; I = np.array([[a[1] for a in f] for f in q]); D = 1 / (np.array([[a[2] for a in f] for f in q]) + 1e-4); D /= D.sum(1, keepdims=True); return {n: (w[I] * D).sum(1) for n, w in pieza.W.items()}


# ---- chaqueta ------------------------------------------------------------------------------------------------------
TOPE, VENT = 388.5, 597


def fila_torso(y, dentro=0.0, m=900):
    """Sección de la chaqueta a la altura y, desde el filo derecho del delantero hasta el izquierdo, por la espalda: puntos (x, p) muy seguidos."""
    w = float(curva(ANCHO, y)); e = min(float(curva(FILO, y)), w * .93); a = np.linspace(math.asin(min(1, (e / w))) if True else 0, math.pi / 2, m); n = float(curva(N_DEL, y)); s = np.sin(a); xf = w * s; pf = torso_p(xf, y); b = np.linspace(math.pi / 2, 0, m); xb = w * np.sin(b); pb = torso_p(xb, y, True); x = np.r_[xf, xb[1:]]; p = np.r_[pf, pb[1:]]; return np.r_[-x, x[::-1][1:]], np.r_[p, p[::-1][1:]]


def chaqueta(nu=150, nv=181):
    c = nv // 2; t = np.linspace(0, 1, nu); ys = np.interp(t, [0, .10, .24, .55, 1], [TOPE, 404, 425, 520, 643]); X, Y, PP = (np.zeros((nu, nv)) for _ in range(3))
    for i, y0 in enumerate(ys):
        x, p = fila_torso(y0); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(p)))]; s /= s[-1]; u = np.linspace(0, 1, nv); X[i], PP[i] = np.interp(u, s, x), np.interp(u, s, p); lat = s[np.argmin(x)]
        g = np.minimum(u, 1 - u); sube = 6.5 * np.exp(-((g - lat) / (.10 + .05 * (g > lat))) ** 2) * paso(y0, 598, 643); Y[i] = y0 - sube
        if y0 > 598:   # con la altura cambiada, la sección se recalcula
            de = g < lat; X[i] = np.where(de, np.sign(X[i]) * np.minimum(np.abs(X[i]), curva(ANCHO, Y[i])), X[i])
    V = mundo(X, Y, PP).reshape(-1, 3); F = caras(nu, nv); uv = uv_rejilla(nu, nv)
    # abertura de la espalda: la columna del centro se parte y se separa
    ab = [i for i in range(nu) if ys[i] > VENT]; dup = {}
    for i in ab[1:]: dup[i * nv + c] = len(V) + len(dup)
    V = np.r_[V, V[list(dup)]]; uv = np.r_[uv, uv[list(dup)]]
    F = [tuple(dup.get(k, k) if (f[0] % nv) >= c else k for k in f) for f in F]; yy = L.SUELO - V[:, 2] / MM; k = np.clip((yy - VENT) / 46, 0, 1); col = np.r_[np.arange(nu * nv) % nv, np.full(len(dup), c)]; lado = np.where(np.arange(len(V)) >= nu * nv, 1, np.where(col > c, 1, -1)); cerca = np.exp(-((col - c) / 6.0) ** 2) * ((np.abs(col - c) < 24)); V[:, 0] += lado * k * 3.6 * MM * cerca * (V[:, 1] > 0); V[:, 1] += cerca * k * .004 * (V[:, 1] > 0)
    # el remate de arriba queda bajo el cuello: sin contorno, que asomaría por él
    return Pieza("Chaqueta", V, F, uv, pesos_torso(V), "traje", grosor=.0026, contorno=.0034, reves=True, nuv=(nu, nv), sin_linea=1 - paso(yy, TOPE + 3, TOPE + 9))


# manga derecha del personaje (izquierda del papel): borde de fuera y de dentro, en pares; perfil por alturas
FUERA = [(56.5, 412.5), (52.8, 416.5), (50.2, 427), (47.8, 441), (45.8, 456), (45.0, 468), (43.5, 482), (41.5, 496), (39.2, 510), (37.0, 524), (35.8, 536), (34.2, 552), (32.8, 570), (31.8, 588), (31.0, 604), (30.5, 620)]
DENTRO = [(80.0, 451), (80.0, 452.5), (79.9, 455), (79.7, 460), (79.3, 467), (78.7, 476), (78.0, 487), (77.2, 499), (76.4, 510.8), (73.4, 519.5), (71.0, 531), (69.2, 551), (67.0, 570), (64.8, 588), (63.2, 604), (62.4, 620)]   # hasta y = 508 va escondida en la chaqueta: la axila de verdad está a 450
MAN_P = t_((413, 517), (440, 517), (470, 516), (500, 514.5), (520, 512.5), (535, 512), (550, 514.5), (570, 519), (590, 524.5), (610, 530), (625, 533))   # centro del perfil
MAN_M = t_((413, 26.0), (445, 26.4), (470, 25.0), (500, 23), (520, 21.4), (535, 20.8), (555, 20.0), (580, 19.4), (600, 18.6), (625, 17.4))    # medio ancho del perfil


def manga(s=-1, nu=120, nv=56, fuera=None, dentro=None, nombre="Manga", mat="traje", t0=0.0, holgura=0.0, inclina=.29, **k):
    """Tubo de la manga. s = -1: derecha del personaje."""
    A, B = catmull(fuera or FUERA, nu - 1, None), catmull(dentro or DENTRO, nu - 1, None); a = 2 * math.pi * np.arange(nv) / nv; V = np.zeros((nu, nv, 3)); ce = (A + B) / 2; r = (A - B) / 2; ym = ce[:, 1]; t = np.linspace(0, 1, nu)
    pc, pm = curva(MAN_P, ym), curva(MAN_M, ym) + holgura; n = 2.15
    if nombre == "Manga": pm = pm * np.maximum(np.sqrt(np.clip(1 - (1 - t / .17) ** 2, 0, 1)) * (t < .17) + (t >= .17), .16)   # la copa se cierra hacia el hombro y su boca queda dentro de la chaqueta
    co, se = np.cos(a), np.sin(a); f = (np.abs(co) ** n + np.abs(se) ** n) ** (-1 / n); co, se = co * f, se * f
    for i in range(nu): q = ce[i] + r[i] * (1 + holgura / max(np.hypot(*r[i]), 1)) * co[:, None]; p = pc[i] + pm[i] * se; y = q[:, 1] - inclina * (p - pc[i]) * paso(ym[i], 560, 622); V[i] = mundo(s * (L.EJE_F - q[:, 0]) * 1.0, y, p)
    la = "R" if s < 0 else "L"; tt = np.repeat(t, nv); y = L.SUELO - V.reshape(-1, 3)[:, 2] / MM; an = paso(y, 505, 556); al = paso(tt, .17, .02) * paso(y, 512, 490); cl = .50 * al; pe = .50 * al;   # la boca de la manga se queda con la chaqueta: si no, al levantar el brazo asoma el hueco
    br = np.clip(1 - an - cl - pe, 0, 1); F = afuera(V.reshape(-1, 3), caras(nu, nv, True)); uv = np.stack(np.meshgrid(np.arange(nv) / nv, t), -1).reshape(-1, 2)
    return Pieza(f"{nombre}.{la}", V.reshape(-1, 3), F, uv, {f"brazo.{la}": br, f"antebrazo.{la}": an, f"clavicula.{la}": cl, "pecho": pe}, mat, **{**dict(grosor=.0024, contorno=.0034, reves=True, nuv=(nu, nv), tubo=True, sin_linea=paso(tt, .32, .18) * paso(np.abs(V.reshape(-1, 3)[:, 0]) / MM - curva(ANCHO, y), 1.2, -5) if nombre == "Manga" else None), **k})


def dentro_del_torso(P):
    """Negativo si el punto está dentro de la chaqueta (en píxeles aproximados)."""
    x = np.abs(P[:, 0]) / MM; y = L.SUELO - P[:, 2] / MM; p = L.EJE_P - P[:, 1] / MM; w = curva(ANCHO, y); d, a = torso_p(x, y), torso_p(x, y, True); return np.where(y < 389, 5.0, np.where(x >= w, x - w + .01, np.maximum(p - d, a - p)))


# ---- tiras de tinta ------------------------------------------------------------------------------------------------
def tira(nombre, C, N, g, W=None, forma="fino", sal=.0009, mat="tinta"):
    """Línea de tinta de g metros de ancho sobre la curva C (puntos del mundo) con normales N."""
    C, N = np.asarray(C, float), np.asarray(N, float); n = len(C); t = np.linspace(0, 1, n); d = np.gradient(C, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); la = np.cross(d, N); la /= np.maximum(np.linalg.norm(la, axis=1, keepdims=True), 1e-9)
    w = {"fino": np.sin(math.pi * np.clip(t, .03, .97)) ** .6, "igual": np.ones(n), "cae": np.clip(1 - t, .04, 1) ** .7, "llega": np.clip(t, .04, 1) ** .7}[forma] * g / 2; V = np.stack([C + la * w[:, None] + N * sal, C - la * w[:, None] + N * sal], 1).reshape(-1, 3); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
    q = np.cross(V[1] - V[0], V[2] - V[0]) if n > 1 else N[0]
    if (np.cross(V[2 * (n // 2) + 1] - V[2 * (n // 2)], (C[min(n // 2 + 1, n - 1)] - C[n // 2])) @ N[n // 2]) < 0: F = [f[::-1] for f in F]
    return Pieza(nombre, V, F, np.zeros((len(V), 2)), W, mat, sombra=False, normal=np.repeat(N, 2, 0))


def costura(nombre, pts, g, base, atras=False, forma="fino", n=60, camisa=False, sal=.35):
    """Línea sobre la chaqueta por puntos (x con signo, y) del papel."""
    q = catmull(pts, n); C = sobre(q[:, 0], q[:, 1], sal, atras, camisa); f = camisa_p if camisa else None; N = normal_torso(q[:, 0], q[:, 1], atras, f); N = np.stack([N[:, 0], -N[:, 2], -N[:, 1]], 1); p = tira(nombre, C, N, g, None, forma, .0002); p.W = pesos_cerca(p.V, base); return p


def sisa(m, s):
    """Costura del hombro: donde la manga sale de la chaqueta."""
    nu, nv = m.op["nuv"]; V = m.V.reshape(nu, nv, 3); C, N = [], []; G = np.gradient(V, axis=0); H = np.roll(V, -1, 1) - np.roll(V, 1, 1); NN = np.cross(H, G); NN /= np.maximum(np.linalg.norm(NN, axis=-1, keepdims=True), 1e-9); cen = V.mean(1, keepdims=True); NN *= np.sign(((V - cen) * NN).sum(-1).mean())
    V = V + NN * .0024   # por encima del grosor de la manga y de la chaqueta
    for j in range(nv):
        d = dentro_del_torso(V[:, j]) - 1.0; i = np.nonzero(d < 0)[0]; i = i[i < nu * .55]
        if not len(i): k = 0.0
        else: k0 = i[-1]; k = k0 + d[k0] / (d[k0] - d[k0 + 1])
        a = int(k); f = k - a; C.append(V[a, j] * (1 - f) + V[a + 1, j] * f); N.append(NN[a, j])
    C, N = np.array(C), np.array(N)
    for _ in range(3): C = .5 * C + .25 * (np.roll(C, 1, 0) + np.roll(C, -1, 0))
    C, N = np.r_[C, C[:1]], np.r_[N, N[:1]]; p = tira(f"Costura de la sisa.{'R' if s < 0 else 'L'}", C, N, .0018, None, "igual", .0002); p.W = pesos_cerca(p.V, m); return p


def filo(p, bordes, g=.0024, sal=.0003, base=None):
    """Línea de tinta en los bordes de una pieza en rejilla: «0u», «1u» (primera y última fila), «0v», «1v» (primera y última columna)."""
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); N = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); f = p.F[len(p.F) // 2]; n = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[1]]); N *= np.sign(n @ N.reshape(-1, 3)[f[0]]); gr = p.op.get("grosor", 0); S = []
    for b in bordes:
        C, M = {"0u": (V[0], N[0]), "1u": (V[-1], N[-1]), "0v": (V[:, 0], N[:, 0]), "1v": (V[:, -1], N[:, -1])}[b]; q = tira(f"Filo {b} {p.nombre}", C + M * gr, M, g, None, "igual", sal); q.W = pesos_cerca(q.V, p) if p.W else None; S.append(q)
    return S


# ---- solapas y cuello ------------------------------------------------------------------------------------------------
SOLAPA = [(17.8, 525), (22.5, 510), (28.5, 495), (34.5, 480), (40.5, 463), (45.5, 446), (49.5, 430), (52.2, 414)]   # borde de fuera, de abajo arriba
CORTE = [(52.2, 414), (46.6, 413.2), (38.2, 417.6), (31.5, 412.4), (25.2, 407.2)]   # borde de arriba: pico, muesca y costura con el cuello


def abanico(A, B, m): t = np.linspace(0, 1, m)[None, :, None]; return A[:, None] * (1 - t) + B[:, None] * t


def solapa(s, base, nu=70, nv=16):
    """Solapa de pico: del quiebro (borde del delantero) al borde de fuera, apoyada en la chaqueta."""
    fue = catmull(SOLAPA, nu - 1); cor = np.array(CORTE, float)
    # columnas: del quiebro al borde; filas: de abajo arriba. La última fila es el corte de arriba
    yq = np.linspace(526, 407.2, nu); qui = np.stack([curva(FILO, yq) + .2, yq], 1); G = abanico(qui, fue, nv); la = np.r_[0, np.cumsum(np.hypot(*np.diff(cor[::-1], axis=0).T))]; la /= la[-1]; u = np.linspace(0, 1, nv); arriba = np.stack([np.interp(u, la, cor[::-1][:, k]) for k in (0, 1)], 1)
    k = paso(np.linspace(0, 1, nu), .72, 1.0)[:, None, None]; G = G + k * (arriba[None] - G[-1:]) ; uu = np.broadcast_to(u, (nu, nv)); alto = 1.5 + 1.6 * np.sin(math.pi * np.clip(uu * .9 + .1, 0, 1)) - 1.0 * uu; alto = np.where(uu < .02, .2, alto); V = sobre(s * G[..., 0], G[..., 1], alto).reshape(-1, 3); F = caras(nu, nv); F = F if s > 0 else [f[::-1] for f in F]; p = Pieza(f"Solapa.{'L' if s > 0 else 'R'}", V, F, uv_rejilla(nu, nv), None, "traje", grosor=.0016, contorno=.0034, nuv=(nu, nv), sin_linea=np.tile(paso(u, .4, .7), nu)); p.W = pesos_cerca(V, base); return p


CUELLO_ALTO = [(0, 515.5, 378.3), (9, 516.2, 378.8), (17, 519.5, 380.8), (22, 526.5, 385.2), (24.4, 536, 393), (25.0, 545.5, 401.5), (25.3, 551.5, 407.8)]   # (x, p, y): borde de arriba y quiebro
CUELLO_BAJO = [(0, 507.6, 391.8), (15, 507.2, 392.6), (29, 510.8, 395.0), (36.8, 520, 397.6), (42, 531, 404.0), (46.8, 540.5, 413.2)]


def cuello(base, nu=81, nv=12):
    """Cuello de la chaqueta: banda doblada que rodea la nuca y baja hasta la muesca de cada solapa."""
    m = nu // 2 + 1; A, B = catmull(CUELLO_ALTO, m - 1), catmull(CUELLO_BAJO, m - 1); u = np.linspace(0, 1, nv); G = abanico(A, B, nv); H = np.zeros_like(G); G[..., 1] -= 0
    fin = np.array([(25.3, 551.5, 407.8), (31.5, 546.5, 412.6), (38.2, 548.0, 417.8), (46.8, 540.5, 413.2)]); la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fin, axis=0), axis=1))]; la /= la[-1]; ult = np.stack([np.interp(u, la, fin[:, k]) for k in range(3)], 1); k = paso(np.linspace(0, 1, m), .78, 1)[:, None, None]; G = G + k * (ult[None] - G[-1:])
    # se apoya por fuera de la chaqueta y se abomba en el doblez
    y = G[..., 2]; x = G[..., 0]; tp = np.where(G[..., 1] > curva(CENTRO, y), torso_p(x, y), torso_p(x, y, True)); T = np.concatenate([G[::-1] * [-1, 1, 1], G[1:]]); V = mundo(T[..., 0], T[..., 2], T[..., 1]).reshape(nu, nv, 3); N = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True); ce = np.array([0, .02, L.z(385)]); N *= np.sign(((V - ce) * N).sum(-1).mean()); V = V + N * ((.6 + 1.7 * np.sin(math.pi * u) ** .8 + 1.2 * u) * MM)[None, :, None]
    F = caras(nu, nv); q = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0]); F = [f[::-1] for f in F] if np.sum(q * N[0, 0]) > 0 else F; V = V.reshape(-1, 3); p = Pieza("Cuello de la chaqueta", V, F, uv_rejilla(nu, nv), None, "traje", grosor=.0018, contorno=.0034, nuv=(nu, nv), liso=True, tono=.58, sin_linea=np.tile(paso(u, .92, 1.0), nu)); p.W = pesos_cerca(V, base); return p


def parche(nombre, con, base, d=1.4, mat="traje", atras=False, n=9, contorno=.0022, camisa=False, grosor=.0014, **k):
    """Pieza plana cosida encima: contorno de cuatro lados (esquinas en orden: arriba izq., arriba der., abajo der., abajo izq.), en (x con signo, y)."""
    a, b, c, e = (np.array(q, float) for q in con); s = np.linspace(0, 1, n)[:, None]; G = np.stack([(a * (1 - v) + e * v) * (1 - s) + (b * (1 - v) + c * v) * s for v in np.linspace(0, 1, n)]); red = k.pop("redondo", 0)
    if red: u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n)); G[..., 1] -= red * np.abs(u) ** 6 * v ** 3
    V = sobre(G[..., 0], G[..., 1], d, atras, camisa).reshape(-1, 3); p = Pieza(nombre, V, caras(n, n) if not atras else [f[::-1] for f in caras(n, n)], uv_rejilla(n, n), None, mat, grosor=grosor, contorno=contorno, nuv=(n, n), **k); p.F = orienta(p.V, p.F, (0, 1 if atras else -1, 0)); p.W = pesos_cerca(V, base); return p


def orienta(V, F, d): f = F[len(F) // 2]; n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]); return F if n @ np.array(d) > 0 else [q[::-1] for q in F]


def boton(nombre, x, y, base, r=2.0, d=2.0, atras=False, centro=None, normal=None, W=None):
    """Botón: disco abombado con cuatro agujeros (los dibuja el material con la UV)."""
    if centro is None: centro = sobre(x, y, d, atras); q = normal_torso(x, y, atras); normal = np.array([q[0], -q[2], -q[1]])
    n = np.asarray(normal, float); n = n / np.linalg.norm(n); a = np.cross(n, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(n, a); V, uv, F, m = [centro + n * .0008], [(.5, .5)], [], 20
    for h, k in ((.0010, .45), (.0014, .78), (.0004, 1.0), (-.0014, 1.0)):
        for i in range(m): t = 2 * math.pi * i / m; V.append(centro + (a * math.cos(t) + b * math.sin(t)) * r * MM * k + n * h); uv.append((.5 + .5 * k * math.cos(t), .5 + .5 * k * math.sin(t)))
    F += [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)]
    for c in range(3): F += [(1 + c * m + i, 1 + (c + 1) * m + i, 1 + (c + 1) * m + (i + 1) % m, 1 + c * m + (i + 1) % m) for i in range(m)]
    p = Pieza(nombre, V, orienta(np.array(V), F, n), uv, W, "boton", contorno=.0015, normal=np.tile(n, (len(V), 1))); p.W = W or pesos_cerca(p.V, base); return p


# ---- pantalón --------------------------------------------------------------------------------------------------------
P_FUERA = t_((568, 47), (585, 51), (600, 56), (620, 60.6), (640, 62.8), (660, 63.2), (680, 63.2), (700, 62.6), (720, 61.6), (740, 60.4), (755, 60.1), (770, 60.4), (780, 61), (795, 62), (810, 63), (830, 63), (850, 62.6), (865, 62.4), (878, 63.2), (884, 63.4), (890, 62.6), (900, 63.4), (916, 64), (930, 64.2))
P_DENTRO = t_((640, 0), (650, .3), (656, 1.6), (670, 3.4), (690, 5.6), (705, 7.6), (725, 10.4), (745, 12.8), (760, 14.2), (772, 15.6), (779, 16.4), (790, 17.4), (805, 18.2), (815, 18.4), (830, 20), (845, 22), (860, 24), (875, 25.2), (885, 24.8), (895, 25.4), (908, 27.4), (918, 28.6), (930, 29))
P_DEL = t_((568, 583), (585, 583), (600, 583), (620, 582), (640, 579), (655, 575.5), (665, 573.5), (680, 571), (700, 567), (730, 562), (755, 557), (770, 553), (785, 549.5), (805, 546), (830, 543), (850, 541.4), (870, 540.6), (884, 541.6), (890, 541), (900, 541), (912, 543), (930, 545))
P_TRAS = t_((568, 500), (585, 497), (600, 495), (620, 494.5), (640, 498), (655, 501.5), (665, 503), (680, 504), (700, 505), (730, 506), (755, 505.5), (770, 503.7), (785, 502), (805, 498.5), (830, 496.6), (850, 497.8), (870, 499), (890, 499), (900, 498.6), (930, 499))
TIRO = 652   # altura de la entrepierna


def pantalon(nu=190, nm=40):
    """Dos perneras unidas por la costura del centro."""
    t = np.linspace(0, 1, nu); ys = np.interp(t, [0, .22, .34, 1], [568, 632, 672, 918.5]); nv = 2 * nm; piezas = []
    for s in (-1, 1):
        V = np.zeros((nu, nv, 3))
        for i, y in enumerate(ys):
            o, d, f, b = (float(curva(q, y)) for q in (P_FUERA, P_DENTRO, P_DEL, P_TRAS)); med = float(paso(y, 612, 668)) * (o + d) / 2; c = (f + b) / 2 - 2; n = 2.0 + .35 * float(paso(y, 660, 600)); a = np.linspace(0, math.pi, nm + 1)
            se, co = np.sin(a) ** (2 / n), np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / n); xo = med + (o - med) * se; po = np.where(co > 0, c + (f - c) * co, c + (c - b) * co); xi = med + (d - med) * se; pi = po[::-1]; xi = xi[::-1]
            x = np.r_[xo, xi[1:-1]]; p = np.r_[po, pi[1:-1]]; dy = 5.0 * paso(y, 860, 921) * (c - p) / (f - b) * 1.1; V[i] = mundo(s * x, y + dy, p)
        F = afuera(V.reshape(-1, 3), caras(nu, nv, True)); piezas.append((V.reshape(-1, 3), F, s))
    # fuera la pared interior por encima del tiro y se cosen los dos lados
    V = np.r_[piezas[0][0], piezas[1][0]]; n0 = len(piezas[0][0]); F = piezas[0][1] + [tuple(k + n0 for k in f) for f in piezas[1][1]]; cen = np.abs(V[:, 0]) < 2e-4; F = [f for f in F if not all(cen[k] for k in f)]; une = np.arange(len(V)); une[n0:][cen[n0:]] = np.arange(n0)[cen[n0:]]; F = [tuple(int(une[k]) for k in f) for f in F]; F = [f for f in F if len(set(f)) == 4]
    a = np.arange(nv) / nv; uv = np.stack(np.meshgrid(a, t), -1).reshape(-1, 2); uv = np.r_[uv * [.5, 1], uv * [.5, 1] + [.5, 0]]; us = np.unique(np.array(F)); mapa = np.full(len(V), -1); mapa[us] = np.arange(len(us)); F = [tuple(int(mapa[k]) for k in f) for f in F]; V, uv = V[us], uv[us]
    reji = [(q[0].reshape(nu, nv, 3), None, True) for q in piezas]; y = L.SUELO - V[:, 2] / MM; x = V[:, 0] / MM; mu = paso(y, 592, 668); W = {"pelvis": 1 - mu}
    lado = np.where(np.abs(x) < .1, 0.0, np.where(us < n0, -1.0, 1.0)); E = np.unique(np.sort(np.array([(p, q) for f in F for p, q in zip(f, f[1:] + f[:1])]), 1), axis=0); gr = np.bincount(E.ravel(), minlength=len(V))[:, None]
    def alisa(c, n):   # media con los vecinos, sobre la malla
        c = c[:, None]
        for _ in range(n): h = np.zeros_like(c); np.add.at(h, E[:, 0], c[E[:, 1]]); np.add.at(h, E[:, 1], c[E[:, 0]]); c = .5 * c + .5 * h / gr
        return c[:, 0]
    k = alisa(lado, 40); roce = alisa(((np.abs(x) < 4) & (y > 600) & (y < 664)).astype(float), 3)   # paredes de las perneras que se tocan
    for s, la in ((1, "L"), (-1, "R")): q = mu * np.clip(.5 + .5 * s * k, 0, 1); W[f"muslo.{la}"] = q * (1 - paso(y, 748, 812)); W[f"pierna.{la}"] = q * paso(y, 748, 812)
    return Pieza("Pantalón", V, F, uv, W, "traje", grosor=.0022, contorno=.0034, reves=True, nuv=(nu, nv), perneras=reji, salto=.5, sin_linea=np.clip(roce * 1.6, 0, 1))


def filo_hoja(cu, base, g=.0085):
    """Borde de abajo del cuello de la chaqueta, de muesca a muesca. Por delante la hoja se hunde un poco en la chaqueta: la línea va siempre por encima."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; b = BVHTree.FromPolygons([Vector(v) for v in base.V], base.F); nu, nv = cu.op["nuv"]; E = cu.V.reshape(nu, nv, 3)[:, -1]; C, M = [], []
    for p in E:
        h, n, _, _ = b.find_nearest(Vector(p)); h, n = np.array(h), np.array(n); n = n * (1 if n @ (h - [0, .01, h[2] - .05]) > 0 else -1); C.append(p + n * max(.0044 - (p - h) @ n, 0)); M.append(n)
    f = lambda A: np.stack([np.convolve(np.pad(A[:, k], 2, "edge"), [.1, .2, .4, .2, .1], "valid") for k in range(3)], 1); M = f(np.array(M)); M /= np.linalg.norm(M, axis=1, keepdims=True); q = tira("Filo 1v Cuello de la chaqueta", f(np.array(C)), M, g, None, "fino", .0006); q.W = pesos_cerca(q.V, base); return q


# ---- camisa y corbata --------------------------------------------------------------------------------------------------
def camisa(nu=90, nv=41):
    y = np.linspace(396, 576, nu); u = np.linspace(-1, 1, nv); X, Y = np.meshgrid(u, y); X = X * (23.5 + 10 * paso(Y, 400, 455)); V = mundo(X, Y, camisa_p(X, Y)).reshape(-1, 3); return Pieza("Camisa", V, orienta(V, caras(nu, nv), (0, -1, 0)), uv_rejilla(nu, nv), pesos_torso(V), "camisa", grosor=.0012, nuv=(nu, nv))


# cuello de la camisa: borde de arriba del pie, y hoja que cae hasta la punta. (x, p, y)
CC_ALTO = [(0, 517.0, 374.5), (9, 518.0, 374.8), (17.5, 524, 377.2), (20.8, 532, 381.5), (19.0, 542, 387.5), (12.0, 552, 394.5), (1.2, 558.5, 400.2)]
CC_BAJO = [(0, 512.5, 384.5), (12, 512.5, 385), (22, 520, 388.0), (25.5, 533, 394.5), (24.8, 546.5, 403), (21.5, 556.5, 412), (16.6, 563.6, 418.8)]


def cuello_camisa(base, nu=101, nv=14):
    m = nu // 2 + 1; A, B = catmull(CC_ALTO, m - 1), catmull(CC_BAJO, m - 1); G = abanico(A, B, nv); u = np.linspace(0, 1, nv); G[..., 1] += (1.5 * np.sin(math.pi * u) + 1.0 * u)[None] * np.linspace(-1, 1, m)[:, None]; G[..., 0] += (1.2 * np.sin(math.pi * u))[None] * np.sin(np.linspace(0, math.pi, m))[:, None]; sal = []
    for s in (-1, 1): V = mundo(s * G[..., 0], G[..., 2], G[..., 1]).reshape(-1, 3); F = caras(m, nv); f = F[len(F) // 2]; n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]); F = F if n[0] * s > 0 else [q[::-1] for q in F]; sal.append((V, F))
    V = np.r_[sal[0][0], sal[1][0]]; n0 = len(sal[0][0]); F = sal[0][1] + [tuple(k + n0 for k in f) for f in sal[1][1]]; une = np.arange(len(V)); une[n0:n0 + nv] = np.arange(nv); X, Y = np.meshgrid(np.linspace(0, 1, 120), np.linspace(0, 1, 500)); borde = np.interp(Y, [0, .1, .3, .5, .65, .8, .92], [1.02, .92, .62, .58, .70, .88, 1.02]); tono = .95 - .58 * paso(X - borde, -.012, .012) - .10 * paso(X - borde, -.10, .0); tono = np.concatenate([tono, tono]); F = [tuple(int(une[k]) for k in f) for f in F]; W = {"pecho": np.full(len(V), .55), "cuello": np.full(len(V), .45)}; return Pieza("Cuello de la camisa", V, F, np.r_[uv_rejilla(m, nv) * [1, .5], uv_rejilla(m, nv) * [1, .5] + [0, .5]], W, "camisa", grosor=.0016, contorno=.0022, nuv=(m, nv), liso=True, tono=.95, pintado=tono, mitades=[V[:n0].reshape(m, nv, 3), V[n0:].reshape(m, nv, 3)])


def filo_cuello(p):
    """Línea del borde de arriba del cuello de la camisa, sobre la piel."""
    S = []
    for h, la in zip(p.op["mitades"], "RL"): N = h[:, 0] - [0, h[:, 0, 1].mean(), 0]; N[:, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); q = tira(f"Filo del cuello de la camisa.{la}", h[:, 0] + N * .0006, N, .0024, None, "igual", .0002); q.W = {k: np.full(len(q.V), v[0]) for k, v in p.W.items()}; S.append(q)
    return S


def puno(s):
    """Puño de la camisa, que asoma bajo la manga."""
    fu = [(34.6, 600), (34.4, 606), (34.2, 612), (34.0, 618), (34.0, 624.5)]; de = [(60.2, 600), (60.0, 606), (59.8, 612), (59.6, 618), (59.5, 624.5)]; p = manga(s, 24, 40, fu, de, "Puño", "camisa", holgura=0.0, contorno=.0022, grosor=.0014); la = "R" if s < 0 else "L"; V = p.V.reshape(24, 40, 3); ce = V.mean(1, keepdims=True); V[..., 1] = ce[..., 1] + (V[..., 1] - ce[..., 1]) * (.80 + .06 * paso(np.linspace(0, 1, 24), .45, .8))[:, None]; p.V = V.reshape(-1, 3); gira = .22 * paso(L.SUELO - p.V[:, 2] / MM, 614, 624); p.W = {f"antebrazo.{la}": 1 - gira, f"mano.{la}": gira}; p.op["reves"] = False; return p


def cinta(nombre, izq, der, d, mat, base, nu=60, nv=11, abomba=.6, cae=0.0, **k):
    """Banda entre dos bordes (x, y) sobre la camisa, con lomo."""
    A, B = catmull(izq, nu - 1), catmull(der, nu - 1); u = np.linspace(0, 1, nv); G = abanico(A, B, nv); D = d + abomba * np.sin(math.pi * u)[None] * np.ones((nu, 1)); f = camisa_p; V = mundo(G[..., 0], G[..., 1], f(G[..., 0] * .25, G[..., 1]) + D + cae * paso(G[..., 1], 548, 572)).reshape(-1, 3); p = Pieza(nombre, V, orienta(V, caras(nu, nv), (0, -1, 0)), uv_rejilla(nu, nv), None, mat, nuv=(nu, nv), **k); p.W = pesos_torso(V); return p


def corbata(base):
    e = L.EJE_F + .5; r = lambda *q: [(x - e, y) for x, y in q]; k = dict(grosor=.0016, contorno=.0024)
    pala = cinta("Corbata", r((131.2, 414.5), (128.5, 424), (126.4, 436), (125.2, 450), (124.4, 470), (123.8, 495), (123.2, 525), (122.6, 548), (122.6, 560), (128.2, 567.6), (134.4, 574.6)), r((139.2, 414.5), (142.2, 424), (144.2, 436), (145.4, 450), (146.4, 470), (147.0, 495), (147.4, 525), (147.8, 548), (147.8, 560), (141.8, 567.6), (135.6, 574.6)), 2.6, "corbata", base, 90, 13, .9, cae=5.5, **k)
    nudo = cinta("Nudo de la corbata", r((131.8, 400.4), (129.6, 403.4), (127.0, 407.2), (128.9, 411.6), (131.0, 416.0)), r((138.6, 400.4), (140.8, 403.4), (143.4, 407.2), (141.5, 411.6), (139.4, 416.0)), 4.2, "corbata", base, 26, 13, 4.2, **k); return [pala, nudo]


def pisacorbatas(base):
    e = L.EJE_F + .5; p = cinta("Pisacorbatas", [(122.2 - e, 475.2), (122.2 - e, 478.4)], [(140.0 - e, 475.2), (140.0 - e, 478.4)], 4.4, "metal", base, 4, 12, .5, grosor=.0014, contorno=.0018); return p


# ---- todo junto --------------------------------------------------------------------------------------------------------
def complementos(ch, pa):
    """Bolsillos, botones, pañuelo, pretina y costuras."""
    P = []; e = L.EJE_F
    for s in (-1, 1): la = "R" if s < 0 else "L"; x = lambda v: s * (e - v); P.append(parche(f"Solapa de bolsillo.{la}", [(x(89.6), 564.2), (x(72.2), 561.2), (x(70.2), 574.2), (x(87.2), 579.6)], ch, 1.6, redondo=1.6)); P.append(costura(f"Vivo del bolsillo.{la}", [(x(90.2), 562.6), (x(81), 561.0), (x(72.6), 559.4)], .0016, ch, sal=.5)); P.append(costura(f"Pinza.{la}", [(x(86.2), 489), (x(87.6), 510), (x(88.8), 532), (x(87.8), 548), (x(86.6), 560)], .0013, ch, forma="cae", sal=.4))
    P.append(parche("Bolsillo del pecho", [(43.4, 457.2), (63.4, 455.0), (62.8, 462.4), (41.6, 464.6)], ch, 1.4, contorno=.0018))
    pa_ = [("Pañuelo 1", [(43.6, 457.6), (46.0, 453.0), (52.6, 446.8), (55.6, 449.8), (56.0, 456.6)], 1.0), ("Pañuelo 2", [(50.0, 457.0), (54.4, 451.0), (59.0, 448.2), (61.4, 454.6), (61.6, 455.6)], 1.3)]
    for n, q, d in pa_: P.append(poligono(n, q, ch, d, "panuelo"))
    for y in (531, 570): P.append(boton(f"Botón {y}", -(e - {531: 111.0, 570: 107.8}[y]), y, ch, 2.6, 1.7))
    for y, a, b in ((530, 21.0, 26.5), (569, 24.0, 30)): P.append(costura(f"Ojal {y}", [(a, y + .5), ((a + b) / 2, y), (b, y - .4)], .0016, ch, forma="igual", sal=.4, n=8))
    P.append(costura("Ojal de la solapa", [(39.2, 427.4), (42.6, 425.6), (46.0, 424.4)], .0018, ch, sal=3.4, n=10)); return P


def poligono(nombre, q, base, d, mat):
    q = np.array(q, float); c = q.mean(0); n = len(q); V = sobre(np.r_[q[:, 0], c[0]], np.r_[q[:, 1], c[1]], d); V[-1] += [0, -.001, 0]; F = [(i, (i + 1) % n, n) for i in range(n)]; p = Pieza(nombre, V, orienta(V, F, (0, -1, 0)), np.zeros((n + 1, 2)), None, mat, grosor=.001, contorno=.0016); p.W = pesos_cerca(V, base); return p


def pretina(pa):
    """Cinturilla con su trabilla, la bragueta y las rayas."""
    n = 41; x = np.linspace(-42, 42, n); f = lambda x, y, d=0: mundo(x, y, _pant_p(x, y) + d); V = np.stack([f(x, y, 1.2) for y in np.linspace(569.5, 583.4, 6)]).reshape(-1, 3); a = Pieza("Pretina", V, orienta(V, caras(6, n), (0, -1, 0)), uv_rejilla(6, n), {"pelvis": np.ones(len(V))}, "traje", tono=.46, grosor=.0014, contorno=.0022); q = [(-14.6, 571.8), (-7.5, 571.6), (-7.5, 582.4), (-14.6, 582.2), (-16.4, 577)]; q = np.array(q[:4] + q[4:]); S = [a]
    c = f(-10.8, 577.0, 2.0); S.append(boton("Botón de la pretina", 0, 0, pa, 2.0, centro=c, normal=(0, -1, .1), W={"pelvis": np.ones(81)}))
    for nom, pts, g in (("Trabilla", [(9.8, 570.4), (-14.0, 571.4), (-15.8, 577), (-13.6, 582.6), (-7, 583)], .0014), ("Bragueta", [(6.4, 584), (6.6, 598), (6.5, 609), (5.6, 616), (3.6, 621.5)], .0015), ("Costura del centro", [(-2.6, 584), (-2.5, 595), (-2.4, 606), (-2.2, 616)], .0017)):
        r = catmull(pts, 40); C = f(r[:, 0], r[:, 1], 1.7 if nom == "Trabilla" else .5); N = np.tile([0, -1., .05], (len(C), 1)); p = tira(nom, C, N, g, None, "igual" if nom == "Trabilla" else "fino", .0003); p.W = {"pelvis": np.ones(len(p.V))} if nom == "Trabilla" else pesos_cerca(p.V, pa); S.append(p)
    return S


def _pant_p(x, y):
    """Perfil del pantalón por delante."""
    x, y = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(y, float)); o, d, f, b = (curva(q, y) for q in (P_FUERA, P_DENTRO, P_DEL, P_TRAS)); m = paso(y, 612, 668) * (o + d) / 2; c = (f + b) / 2 - 2; n = 2.0 + .35 * paso(y, 660, 600); q = np.where(x > m, (x - m) / np.maximum(o - m, 1e-3), (m - x) / np.maximum(m - d, 1e-3)); return c + (f - c) * (1 - np.clip(q, 0, .999) ** n) ** (1 / n)


def rayas(pa):
    """Raya planchada de cada pernera, por delante y por detrás, y las costuras de la espalda."""
    S = []; de = [(93.4, 648), (91.6, 680), (90.2, 710), (89, 745), (87.6, 775), (87, 805), (86.2, 830), (84.4, 860), (83.4, 880), (82.6, 895), (80.6, 914)]
    for s in (-1, 1): r = catmull([(L.EJE_F - a, b) for a, b in de], 90); C = mundo(s * r[:, 0], r[:, 1], _pant_p(r[:, 0], r[:, 1]) + .4); p = tira(f"Raya.{'R' if s < 0 else 'L'}", C, np.tile([0, -1., 0], (len(C), 1)), .0013, None, "fino", .0002); p.W = pesos_cerca(p.V, pa); S.append(p)
    return S


def lineas_pantalon(pa):
    """Costura del lado y raya de detrás de cada pernera, dibujadas sobre la tela desde su vista: puntos de perfil y de espalda."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; b = BVHTree.FromPolygons([Vector(v) for v in pa.V], pa.F); S = []
    lado = [(534, 636), (532, 690), (530.5, 720), (526, 750), (523, 775), (518, 805), (515, 840), (515, 870), (516, 895), (518, 918)]; detras = [(693.5, 652), (692, 690), (690, 730), (689.5, 775), (689, 830), (688, 870), (686, 912)]
    for s in (-1, 1):
        for n, q, g in (("Costura del pantalón", [((s, float(L.py_(x)), float(L.z(y))), (-s, 0, 0)) for x, y in catmull(lado, 90)], .0013), ("Raya de detrás", [((s * (L.EJE_D - x) * MM, 1, float(L.z(y))), (0, -1, 0)) for x, y in catmull(detras, 90)], .0012)):
            h = [b.ray_cast(Vector(o), Vector(d))[:2] + (d,) for o, d in q]; h = [(np.array(p), np.array(n_) * (-1 if np.dot(n_, d) > 0 else 1)) for p, n_, d in h if p]; p = tira(f"{n}.{'R' if s < 0 else 'L'}", np.array([a for a, _ in h]), np.array([c for _, c in h]), g, None, "fino", .0004); p.W = pesos_cerca(p.V, pa); S.append(p)
    return S


def espalda(ch):
    e = L.EJE_D; S = [costura("Costura de la espalda", [(0, 393.5), (0, 420), (-.3, 460), (0, 500), (0, 540), (0, 575), (0, 597)], .0016, ch, True, "igual", 90, sal=.4)]
    for s in (-1, 1): S.append(costura(f"Costadillo.{'R' if s < 0 else 'L'}", [(s * 47.5, 545), (s * 47.8, 570), (s * 50, 595), (s * 52, 618), (s * 53.4, 638)], .0022, ch, True, "llega", 50, sal=.4))
    return S


def botones_manga(m, s):
    """Cuatro botones en el puño, por detrás y por fuera."""
    nu, nv = m.op["nuv"]; V = m.V.reshape(nu, nv, 3); S = []; j = int(nv * .86) % nv
    for k in range(4): i = int(nu * (.884 + .027 * k)); c = V[i, j]; n = c - V[i].mean(0); n[2] = 0; S.append(boton(f"Botón de manga {k + 1}.{'R' if s < 0 else 'L'}", 0, 0, m, 2.2, centro=c + n / np.linalg.norm(n) * .0024, normal=n)); S[-1].W = pesos_cerca(S[-1].V, m)
    return S


def construir():
    ch = chaqueta(); pa = pantalon(); P = [ch, pa]
    for s in (-1, 1): m = manga(s); so = solapa(s, ch); P += [m, sisa(m, s), puno(s), so, *filo(so, ("1v", "1u"), .0034), *botones_manga(m, s)]
    cu = cuello(ch); ca = camisa(); cc = cuello_camisa(ca); P += [cu, *filo(cu, ("0v",), .0032), filo_hoja(cu, ch), ca, cc, *filo_cuello(cc), *corbata(ca), pisacorbatas(ca), *complementos(ch, pa), *pretina(pa), *rayas(pa), *lineas_pantalon(pa), *espalda(ch), *[costura(f"Pañuelo, pliegue {i + 1}", q, .0011, ch, forma="cae", n=14, sal=2.9) for i, q in enumerate(([(52.4, 447.6), (51.2, 451.4), (51.4, 456.6)], [(58.8, 449.0), (57.8, 452.0), (58.2, 455.6)], [(48.2, 451.6), (48.0, 454.0), (48.6, 457.0)]))]]
    for p in [p for p in P if p.nombre.startswith(("Solapa de bolsillo", "Bolsillo"))]: P += filo(p, ("0u", "1u", "0v", "1v"), .0018)
    n = [p.nombre for p in P]; assert len(set(n)) == len(n), f"piezas con el mismo nombre: {sorted({q for q in n if n.count(q) > 1})}"
    for p in P:   # las costuras y los botones van sobre la tela, que tiene grosor
        if p.nombre.startswith(("Raya", "Bragueta", "Costura", "Costadillo", "Pinza", "Vivo", "Ojal", "Trabilla")): p.V = p.V + p.op["normal"] * .0024
        if p.nombre.startswith("Botón"): p.V = p.V + p.op["normal"] * .0020
    return P
