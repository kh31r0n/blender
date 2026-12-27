"""Utilidades de imagen con numpy (no hay scipy): piezas conexas y distancia con signo al borde de una máscara."""
import numpy as np


def piezas(m):
    """Etiquetas de las piezas conexas (vecindad de 4) y su tamaño; la 0 es el fondo."""
    h, w = m.shape; e = np.zeros((h, w), int); padre = [0]
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    ant = []
    for y in range(h):
        f = np.r_[0, m[y].astype(int), 0]; d = np.diff(f); act = []
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            t = [raiz(k) for p, q, k in ant if p < b and q > a]
            if t: k = min(t); [padre.__setitem__(j, k) for j in t]
            else: k = len(padre); padre.append(k)
            e[y, a:b] = k; act.append((a, b, k))
        ant = act
    r = np.array([raiz(i) for i in range(len(padre))]); u, inv = np.unique(r[e], return_inverse=True); e = inv.reshape(h, w); return e, np.bincount(e.ravel())


def _dt(f):
    """Distancia al cuadrado por filas (envolvente de parábolas, por fuerza bruta vectorizada con ventana)."""
    n = f.shape[1]; g = f.copy()
    for k in range(1, n):
        if k * k > g.max(): break
        g[:, k:] = np.minimum(g[:, k:], f[:, :-k] + k * k); g[:, :-k] = np.minimum(g[:, :-k], f[:, k:] + k * k)
    return g


def distancia(m, tope=60):
    """Distancia con signo al borde: positiva dentro de la máscara, en píxeles, limitada a «tope»."""
    f = lambda a: np.sqrt(_dt(_dt(np.where(a, 0.0, float(tope * tope))).T).T); return f(~m) - f(m) + np.where(m, -.5, .5)


def rellena_huecos(m, tam):
    e, t = piezas(~m); return m | (np.isin(e, np.where(t < tam)[0]) & ~m)


def muestrea(a, x, y):
    """Lectura bilineal de a en píxeles (x, y)."""
    h, w = a.shape[:2]; x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001); i, j = x.astype(int), y.astype(int); u, v = x - i, y - j
    if a.ndim == 3: u, v = u[..., None], v[..., None]
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v
