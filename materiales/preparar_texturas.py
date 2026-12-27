#!/usr/bin/env python3
"""Prepara las texturas crudas para Blender: las hace repetibles sin costura y reúne los trazos en un atlas.

    python3 -I preparar_texturas.py

Salida en texturas/: <nombre>.jpg (2048², repetible), atlas_trazos.png (8x4) y medidas.json (percentiles de luz).
ruido.png: ruido fractal repetible (tres canales) que sustituye al nodo Noise y ahorra mucha compilación.
Atlas: fila 0 pinceladas, fila 1 espátula, fila 2 hojas, fila 3 flores. R = relieve, G = máscara, B = centro amarillo.
"""
import glob, json, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(AQUI, "texturas"); N = 2048
LUM = np.array([.2126, .7152, .0722], np.float32)
SUELTAS = ("trazos", "hojas", "flores"); COL, FIL, C = 8, 4, 384


def ultima(n): return sorted(glob.glob(os.path.join(T, "crudas", n + ".v*.png")), key=lambda f: int(f.rsplit(".v", 1)[1][:-4]))[-1]
def leer(n): return np.asarray(Image.open(ultima(n)).convert("RGB")).astype(np.float32) / 255
def salto(a): return float(np.abs(a[0] - a[-1]).mean() / np.abs(a[1:] - a[:-1]).mean())


def cerrar(a, franja=40):
    """Las texturas ya encajan enteras; solo queda un escalón de tono en la unión. Se reparte entre los dos lados, sin recortar."""
    d = (a[0] - a[-1]) / 2; w = np.linspace(1, 0, franja, dtype=np.float32)[:, None, None]; w = w * w * (3 - 2 * w)
    s = a.copy(); s[:franja] -= d * w; s[-franja:] += d * w[::-1]
    return s


def tesela(n):
    a = leer(n); antes = salto(a), salto(a.transpose(1, 0, 2))
    if n != "cielo":
        a = cerrar(a); a = cerrar(a.transpose(1, 0, 2)).transpose(1, 0, 2)
        im = Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8))
    else: im = Image.fromarray((a * 255 + .5).astype(np.uint8))
    im.save(os.path.join(T, n + ".jpg"), quality=92, subsampling=0)
    b = np.asarray(im).astype(np.float32) / 255
    p = np.percentile(b @ LUM, [3, 50, 97])
    return n, {"p3": round(float(p[0]), 4), "p50": round(float(p[1]), 4), "p97": round(float(p[2]), 4),
               "costura_antes": [round(v, 2) for v in antes], "costura": [round(salto(b), 2), round(salto(b.transpose(1, 0, 2)), 2)]}


def sprites(n):
    a = leer(n); h = a.shape[0] // 4; out = []
    for i in range(16):
        c = a[i // 4 * h:(i // 4 + 1) * h, i % 4 * h:(i % 4 + 1) * h]; l = c @ LUM
        ys, xs = np.where(l > .10); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out.append(c[y0:y1, x0:x1])
    return out


def casilla(s, estirar):
    """Sprite centrado en una casilla con margen. Las pinceladas se estiran: el shader les devuelve la proporción."""
    m = int(C * .05); lado = C - 2 * m; h, w = s.shape[:2]
    f = (lado, lado) if estirar else (round(w * lado / max(h, w)), round(h * lado / max(h, w)))
    im = np.asarray(Image.fromarray((s * 255).astype(np.uint8)).resize(f, Image.LANCZOS)).astype(np.float32) / 255
    l = im @ LUM; q = np.zeros((C, C, 3), np.float32); y, x = (C - f[1]) // 2, (C - f[0]) // 2
    g = ((l - .06) / .16).clip(0, 1); lo, hi = np.percentile(l[g > .9], [2, 98])
    r = ((l - lo) / (hi - lo)).clip(0, 1); b = ((im[..., 0] - im[..., 2] - .12) / .25).clip(0, 1)
    q[y:y + f[1], x:x + f[0]] = np.stack([r * g, g, b * g], -1)
    return q


def atlas():
    tr, ho, fl = (sprites(n) for n in SUELTAS)
    # las de espátula son las más anchas para su largo; las demás son de pincel
    tr.sort(key=lambda s: s.shape[1] / s.shape[0], reverse=True)
    filas = [tr[:8], tr[8:16], ho[::2], [fl[i] for i in (0, 1, 2, 4, 6, 7, 11, 15)]]
    q = np.concatenate([np.concatenate([casilla(s, k < 2) for s in f], 1) for k, f in enumerate(filas)], 0)
    Image.fromarray((q * 255 + .5).astype(np.uint8)).save(os.path.join(T, "atlas_trazos.png"))
    return [round(s.shape[1] / s.shape[0], 2) for s in tr]


def ruido(n=1024, rasgos=16):
    """Ruido de gradiente repetible con `rasgos` manchas por lado, media 0,5 y desviación 0,115 (como el nodo Noise)."""
    rng = np.random.default_rng(7); q = np.zeros((n, n, 3), np.float32); y, x = np.mgrid[:n, :n] / n
    for c in range(3):
        for o in range(6):
            k = rasgos * 2 ** o; a = rng.random((k, k)) * 2 * np.pi; gx, gy = np.cos(a), np.sin(a); X, Y = x * k, y * k; i, j = X.astype(int), Y.astype(int); u, v = X - i, Y - j
            f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
            e = lambda di, dj: gx[(j + dj) % k, (i + di) % k] * (u - di) + gy[(j + dj) % k, (i + di) % k] * (v - dj)
            q[..., c] += ((e(0, 0) * (1 - f(u)) + e(1, 0) * f(u)) * (1 - f(v)) + (e(0, 1) * (1 - f(u)) + e(1, 1) * f(u)) * f(v)) * .5 ** o
        q[..., c] = .5 + (q[..., c] - q[..., c].mean()) / q[..., c].std() * .115
    Image.fromarray((q.clip(0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(T, "ruido.png"))


if __name__ == "__main__":
    nombres = sorted({os.path.basename(f).split(".v")[0] for f in glob.glob(os.path.join(T, "crudas", "*.png"))} - set(SUELTAS))
    with ProcessPoolExecutor(8) as ex:
        at = ex.submit(atlas); ru = ex.submit(ruido); med = dict(ex.map(tesela, nombres))
    json.dump(med, open(os.path.join(T, "medidas.json"), "w"), indent=1)
    for n, m in med.items(): print(f"{n:11s} costura {m['costura_antes']} -> {m['costura']}")
    ru.result(); print("proporción de los trazos:", at.result())
