"""Cabeza de las mujeres, construida desde cero con sus contornos: cada altura es una sección horizontal cerrada cuyo frente, ancho, fondo y redondez salen de tablas
medidas en las cinco vistas de referencia/maria_calva.jpeg. Sustituye a craneo.cabeza y craneo.afinar para las caras que traen la clave «base».

Píxeles de cara (0,6 mm): x desde el eje, y hacia abajo desde el iris, z hacia quien mira. Para otra cara basta con cambiar tablas:
    ancho      medio ancho visto de frente, hasta la barbilla          perfil   contorno de delante, con nariz y labios
    base       el mismo contorno sin nariz ni labios                    alcance  hasta dónde llegan a los lados
    tres       borde lejano en la vista de tres cuartos (TRES grados)   quijada  fondo del canto de la mandíbula
"""
import hojas as H
import numpy as np
import craneo as CR
from craneo import t_
from cabeza import curva, paso

TRES = np.radians(35)
ATRAS = t_((-195, -128), (-189, -172), (-175, -206), (-165, -220), (-155, -231.7), (-144.6, -240.4), (-134, -247.6), (-114, -259), (-94, -265), (-73, -269.4), (-53, -272), (-33, -270.8), (-12, -268), (8, -262), (28, -252), (48, -239), (68, -226), (79, -218.5), (89, -213), (99, -209), (112, -207))
CIMA, FIN = -195.3, 180.0
FILAS = np.r_[CIMA + np.array([.35, 2.4, 6.5, 12, 19, 27.5, 37.5]), np.arange(-146, 36, 9.0), np.arange(40, 100, 3.6), np.arange(102, 150, 5.5), [152.5, 157, 161, 164.6, 168, 171, 173.6, 175.8, 177.6, 178.9, 179.7]]


def superelipse(f, n): return (np.abs(np.sin(f)) ** n + np.abs(np.cos(f)) ** n) ** (-1 / n)


def redondez(c, y, w, zf, zw):
    """Forma de la mitad de delante: la que llega al borde de tres cuartos, sin pasar de lo que admite el perfil."""
    a, b = w * np.cos(TRES), (zf - zw) * np.sin(TRES); L = np.interp(y, *c["tres"]) - zw * np.sin(TRES); q = np.linspace(1.35, 2.4, 80); s = np.array([(a ** k + b ** k) ** (1 / k) for k in q]); i = np.abs(s - L).argmin(0); n = q[i] / (q[i] - 1); n = np.clip(2.0 + (n - 2.0) * c.get("tres_peso", .62), 1.95, 2.9)
    for _ in range(4): n = np.convolve(np.r_[n[0], n, n[-1]], [.25, .5, .25], "valid")
    return n


def cabeza(c):
    """Puntos en píxeles y caras de la cabeza sin orejas. El borde de atrás y la parte de abajo entran en el cuello."""
    y = FILAS; w = np.maximum(curva(c["ancho"], np.clip(y, c["ancho"][0][0], None)), 0); t0, t1 = c["ancho"][0][0], c["ancho"][0][-1]
    w = np.where(y < t0, c["ancho"][1][0] * np.sqrt(np.clip((y - CIMA) / (t0 - CIMA), 0, 1)), w); w = np.where(y > t1, c["ancho"][1][-1] * np.sqrt(np.clip((FIN - y) / (FIN - t1), 0, 1)), w)
    b0 = c["base"][0][0]; zf = np.where(y < b0, -128 + (c["base"][1][0] + 128) * np.sqrt(np.clip((y - CIMA) / (b0 - CIMA), 0, 1)), curva(c["base"], np.maximum(y, b0))); zp = np.where(y < b0, zf, curva(c["perfil"], y)); at = curva(ATRAS, y); at = np.where(y < -189, -128 - 44 * np.sqrt(np.clip((y - CIMA) / (-189 - CIMA), 0, 1)), at)
    qy, qz = c["quijada"]; zw = np.interp(y, np.r_[-195, 0, 48, qy], np.r_[-128, -126, -134, qz]); n = redondez(c, y, w, zf, zw); al = curva(c["alcance"], y)
    fd = np.radians(90) * np.linspace(0, 1, 30) ** 1.35; fa = np.radians(90) * np.linspace(0, 1, 18)[1:]; filas = []
    for i, k in enumerate(y):
        r = superelipse(fd, n[i]); x, z = w[i] * r * np.sin(fd), zw[i] + (zf[i] - zw[i]) * r * np.cos(fd); z = z + (zp[i] - zf[i]) * np.exp(-(x / al[i]) ** 2.3); de = np.stack([x, np.full(len(x), k), z], 1)
        if k < 101:   # cráneo y nuca: por debajo de la oreja la sección se mete hacia el cuello
            m = np.interp(k, [-60, 20, 56, 78, 101], [2.12, 2.1, 1.75, 1.2, .86]); r = superelipse(np.pi / 2 - fa, m); ax, az = w[i] * r * np.cos(fa), zw[i] + (at[i] - zw[i]) * r * np.sin(fa); tr = np.stack([ax, np.full(len(ax), k), az], 1)
        u = np.sin(fa)[:, None]; ba = de[-1] * (1 - u) + np.array([0, k - 3, -92.0]) * u; ba[:, 1] = np.minimum(np.interp(k, [101, 165, 180], [k - 6, 162, 176.4]) if k > 101 else k, k); b = float(paso(k, 86, 101)); tr = ba if k >= 101 else tr * (1 - b) + ba * b
        filas.append(np.concatenate([de, tr]))
    M = np.array(filas); nc = M.shape[1]; E = M[:, 1:-1][:, ::-1] * [-1, 1, 1]; V = np.concatenate([M, E], 1); nt = V.shape[1]; Q = np.concatenate([V.reshape(-1, 3), [[0, CIMA, -128]], [[0, FIN, V[-1, 0, 2] - 9]]]); ix = np.arange(len(y) * nt).reshape(len(y), nt); F = []
    for i in range(len(y) - 1): F += [(ix[i, j], ix[i, (j + 1) % nt], ix[i + 1, (j + 1) % nt], ix[i + 1, j]) for j in range(nt)]
    F += [(ix[0, (j + 1) % nt], ix[0, j], len(Q) - 2) for j in range(nt)] + [(ix[-1, j], ix[-1, (j + 1) % nt], len(Q) - 1) for j in range(nt)]
    return Q, [tuple(int(k) for k in f)[::-1] for f in F]


_cabeza, _afinar = CR.cabeza, CR.afinar
CR.cabeza = lambda c: cabeza(c) if "base" in c else _cabeza(c)
CR.afinar = lambda Q, F, c: Q if "base" in c else _afinar(Q, F, c)


import orejas as OR
class Oreja(OR.Oreja):
    """La de los demás personajes, con el borde de abajo redondo en vez de recto."""
    def __call__(s, u, y, h=0.0):
        u, y = np.asarray(u, float), np.asarray(y, float); Y = 18 + (y - 18) * s.alto + s.baja; x0 = np.interp(Y, s.y, s.x) + 1.4; f = np.clip(u / 51, 0, 1.1) ** np.interp(y, [-30, 10, 34, 60], [.80, .95, 1.04, .98]); x = x0 + (s.sale - x0) * f + np.where(u < 0, u * .75, 0); z = s.nace - s.fondo * u / 51
        n = np.array([s.fondo, s.sale - 112.0]); n /= np.linalg.norm(n); return np.stack([s.lado * (x + n[0] * h), Y, z + n[1] * h], -1)
OR.Oreja = Oreja
