#!/usr/bin/env python3
"""Mapas de altura propios para teja, adoquín, corteza y roca con musgo: python3 -I alturas.py

La forma sale de la estructura (juntas, contornos) y no de lo claro u oscuro que esté pintado, así que una mancha no se hunde.
Salida: texturas/<nombre>_altura.png, 1024², 16 bits, repetible. 0 = fondo de la junta, 1 = punto más alto.
"""
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturas"); N = 1024; LUM = np.array([.2126, .7152, .0722], np.float32)
def leer(n): return np.asarray(Image.open(os.path.join(T, n + ".jpg")).resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
def suave(v, a, b): t = ((v - a) / (b - a)).clip(0, 1); return t * t * (3 - 2 * t)
def domo(d, r): t = 1 - (d / r).clip(0, 1); return np.sqrt(1 - t * t)


def gauss(v, s):
    """Desenfoque que da la vuelta por los bordes."""
    f = np.fft.fftfreq(v.shape[0])[:, None] ** 2 + np.fft.rfftfreq(v.shape[1])[None] ** 2
    return np.fft.irfft2(np.fft.rfft2(v) * np.exp(-2 * np.pi ** 2 * s * s * f), v.shape).astype(np.float32)


def distancia(m):
    """Distancia en píxeles al punto más cercano de la máscara, repetible (jump flooding)."""
    n = m.shape[0]; y, x = np.mgrid[:n, :n].astype(np.int32); sy, sx = np.where(m, y, -9999), np.where(m, x, -9999); d = np.where(m, 0, 1 << 30).astype(np.int64); k = n // 2
    while k:
        for i, j in ((-k, -k), (-k, 0), (-k, k), (0, -k), (0, k), (k, -k), (k, 0), (k, k)):
            cy, cx = np.roll(sy, (i, j), (0, 1)), np.roll(sx, (i, j), (0, 1)); a, b = np.abs(y - cy), np.abs(x - cx); a, b = np.minimum(a, n - a), np.minimum(b, n - b)
            e = np.where(cy < 0, 1 << 30, a.astype(np.int64) ** 2 + b.astype(np.int64) ** 2); q = e < d; d = np.where(q, e, d); sy = np.where(q, cy, sy); sx = np.where(q, cx, sx)
        k //= 2
    return np.sqrt(d).astype(np.float32)


def teja(a):
    """8 x 6 tejas iguales. El contorno del modelo se ajusta a la teja promedio y se levanta un semicilindro por teja."""
    W, H = 128, N / 6
    def modelo(x, y, cx, y0, w0, w1, arco):
        u = (x - cx + 64) % W - 64                                     # distancia al eje de la cobija
        t = ((y - y0 - arco * (u / (w1 / 2)).clip(-1, 1) ** 2) % H) / H  # 0 arriba, 1 en el borde de abajo (en arco)
        return u / ((w0 + (w1 - w0) * t) / 2), t
    # promedio de las 48 tejas: el ajuste se hace en una sola celda de 128 x 171 y no en toda la imagen
    osc = gauss(suave(.34 - a @ LUM, 0, .14), 1.2); fy = np.arange(171) / 171 * H
    celda = np.mean([osc[(np.round(fy + k * H).astype(int)) % N].reshape(171, 8, W).mean(1) for k in range(6)], 0); cy, cx_ = np.meshgrid(fy, np.arange(W), indexing="ij")
    def nota(p):
        u, t = modelo(cx_, cy, *p); q = np.abs(u); lado = np.abs(q - 1) < .04; base = (q < .9) & ((t < .02) | (t > .98))
        return float(celda[lado].mean() + .7 * celda[base].mean()) if lado.any() and base.any() else -1
    p = max(((cx, y0, w0, w0 + 16, 14) for w0 in (80, 86) for cx in range(0, W, 3) for y0 in range(0, 171, 5)), key=nota)
    p = max(((p[0] + i, p[1] + j, w0, w1, ar) for i in range(-3, 4) for j in range(-5, 6) for w0 in (78, 82, 86, 90) for w1 in (94, 98, 102) for ar in (10, 13, 16)), key=nota)
    print("teja: ajuste", round(nota(p), 3), p, flush=True); y, x = np.mgrid[:N, :N].astype(np.float32); u, t = modelo(x, y, *p)
    alto = .34 + .54 * np.sqrt((1 - u * u).clip(0, 1)) + .12 * t        # cada teja monta sobre la de abajo
    can = (((x - p[0]) % W) - 64) / 24; canal = .04 + .14 * can.clip(-1, 1) ** 2 + .08 * (((y - p[1] - 22) % H) / H)
    return np.where(np.abs(u) < 1, alto, canal), 1.2


def adoquin(a):
    l = a @ LUM; junta = gauss((gauss(l, 1.6) < .42).astype(np.float32), 2.6) > .5; d = distancia(junta)
    return .74 * domo(d, 17) + .16 * domo(d, 48) + .035 * gauss(l - gauss(l, 14), 1.8) / .12, 1.0


def corteza(a):
    l = a @ LUM; grieta = gauss((gauss(l, 1) < .2).astype(np.float32), 1.6) > .5; d = distancia(grieta)
    return .72 * domo(d, 20) + .14 * domo(d, 55) + .085 * gauss(l - gauss(l, 12), 1.4) / .12, .8


def roca_musgo(a):
    l = a @ LUM; r, g, b = (gauss(a[..., i], 2.2) for i in range(3)); musgo = suave(np.minimum(g - r + .015, (g - b) * .45 - .03), .0, .04); musgo = gauss(musgo, 2)
    fuera = (musgo > .5) | (gauss((gauss(l, 1.2) < .25).astype(np.float32), 2) > .5); d = distancia(fuera); dm = distancia(musgo < .5); det = gauss(l - gauss(l, 7), .8) / .12
    piedra = .12 + .62 * domo(d, 24) + .22 * domo(d, 75) + .025 * det
    return piedra * (1 - musgo) + musgo * (.36 + .22 * domo(dm, 22) + .12 * det), .9


def uno(n):
    h, s = globals()[n](leer(n)); h = gauss(h.astype(np.float32), s); lo, hi = np.percentile(h, [.2, 99.8]); h = ((h - lo) / (hi - lo)).clip(0, 1)
    Image.fromarray((h * 65535 + .5).astype(np.uint16)).save(os.path.join(T, n + "_altura.png")); return n


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: print("alturas:", *ex.map(uno, ("teja", "adoquin", "corteza", "roca_musgo")))
