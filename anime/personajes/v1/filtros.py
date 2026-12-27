"""Filtros de imagen con numpy y PIL (en este equipo no hay scipy)."""
import numpy as np


def _conv(a, k, eje):
    r = len(k) // 2; p = [(0, 0)] * a.ndim; p[eje] = (r, r); q = np.pad(a, p, mode="edge"); s = 0
    for i, w in enumerate(k): ix = [slice(None)] * a.ndim; ix[eje] = slice(i, i + a.shape[eje]); s = s + w * q[tuple(ix)]
    return s


def gauss(a, s):
    a = np.asarray(a, float); f = int(s // 3)
    if f >= 2:   # con radios grandes, a menor resolución
        h, w = a.shape; H, W = -(-h // f), -(-w // f); q = np.pad(a, ((0, H * f - h), (0, W * f - w)), mode="edge").reshape(H, f, W, f).mean((1, 3)); q = gauss(q, s / f); y, x = (np.arange(h) + .5) / f - .5, (np.arange(w) + .5) / f - .5; return muestra(q, *np.meshgrid(x, y))
    r = max(1, int(3 * s + .5)); k = np.exp(-(np.arange(-r, r + 1) / s) ** 2 / 2); k /= k.sum(); return _conv(_conv(a, k, 0), k, 1)


def muestra(a, x, y):
    """Valor bilineal de la imagen a en las posiciones x, y (centros de píxel en enteros)."""
    h, w = a.shape[:2]; x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001); i, j = y.astype(int), x.astype(int); f, g = y - i, x - j
    if a.ndim > 2: f, g = f[..., None], g[..., None]
    return (a[i, j] * (1 - f) + a[i + 1, j] * f) * (1 - g) + (a[i, j + 1] * (1 - f) + a[i + 1, j + 1] * f) * g


def dilata(m, n): k = np.ones(2 * n + 1); return _conv(_conv(m.astype(float), k, 0), k, 1) > .5
def erosiona(m, n): return ~dilata(~m, n)


def rellena(t, w, resto=.6, radios=(2, 4, 8, 16, 32, 64)):
    """Lleva los valores fiables (peso w) a los huecos, de cerca a lejos."""
    sal, conf = t * w, w.copy()
    for r in radios: a, b = gauss(t * w, r), gauss(w, r); k = np.clip(b * 6, 0, 1) * (1 - np.clip(conf, 0, 1)); sal = sal + k * a / np.maximum(b, 1e-6); conf = conf + k
    return np.where(conf > .02, sal / np.maximum(conf, 1e-6), resto)
