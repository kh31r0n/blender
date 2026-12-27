"""Lee la referencia de las copas y anota dónde hay hojas de cada árbol, de qué tamaño y en qué tono.

    python3 -I copas_medir.py  ->  copas_muestras.json (posiciones en px, nivel de tono y color medido de cada nivel)
"""
import json, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(AQUI, "../../reference/f4a098740acb9c4e6cbbd74d2cf4081f.jpg")
im = Image.open(REF).convert("RGB"); W, H = im.size; A = np.asarray(im).astype(float) / 255; B = np.asarray(im.filter(ImageFilter.GaussianBlur(2.2))).astype(float) / 255; rng = np.random.default_rng(4)


def hsv(a):
    v = a.max(-1); d = v - a.min(-1); s = d / np.maximum(v, 1e-6); r, g, b = a[..., 0], a[..., 1], a[..., 2]; d = np.maximum(d, 1e-6); h = np.where(v == r, (g - b) / d % 6, np.where(v == g, (b - r) / d + 2, (r - g) / d + 4)) * 60; return h, s, v


def poli(*p): m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(p, fill=1); return np.asarray(m) > 0


h, s, v = hsv(np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype(float) / 255); cielo = (h > 188) & (h < 245) & (s > .16); verde = (h > 48) & (h < 165) & (s > .28); madera = (v < .50) & ~verde
blanco = (poli((300, 470), (330, 250), (318, 180), (270, 60), (262, -1), (736, -1), (736, 55), (668, 62), (655, 150), (705, 160), (736, 250), (736, 610), (640, 648), (500, 645), (370, 520)) | poli((380, 860), (448, 860), (448, 920), (380, 920))) & ~poli((655, 62), (736, 62), (736, 150), (655, 150))
rosa = poli((-1, -1), (330, -1), (330, 430), (-1, 430)) | poli((55, 735), (195, 735), (195, 800), (55, 800)); naranja = poli((455, 615), (736, 615), (736, 1104), (455, 1104)); amarillo = poli((296, 978), (496, 978), (496, 1104), (296, 1104)); cerca = poli((385, -1), (668, -1), (668, 100), (560, 180), (500, 245), (410, 235), (400, 150), (440, 70), (385, 40))
F = {"cerca": cerca & verde & (s > .52), "naranja": naranja & ((h < 48) | (h > 350)) & (((s > .45) & (v > .56)) | ((s > .72) & (v > .44))), "amarillo": amarillo & (h > 12) & (h < 60) & (s > .25) & (v > .6), "blanco": blanco & ~cielo & ~verde & ~madera & (v > .62), "rosa": rosa & ((h > 325) | (h < 32)) & (s > .06) & (v > .78)}
F["verde"] = verde & (v > .27) & ~F["cerca"] & ~F["amarillo"] & ~(naranja & (h < 50)); K = {"verde": 7, "naranja": 5, "blanco": 5, "rosa": 5, "amarillo": 4, "cerca": 5}
# capas: (separación, tamaño, fracción mínima de su clase alrededor)
CAPAS = {"verde": ((8, 19, .62), (6, 12, .5)), "naranja": ((9, 22, .62), (7, 14, .5)), "blanco": ((8, 18, .62), (6, 12, .48)), "rosa": ((8, 17, .62), (6, 11, .48)), "amarillo": ((8, 18, .6), (6, 12, .5)), "cerca": ((15, 32, .50),)}


def caja(m, r): c = np.pad(m.astype(float), ((r + 1, r), (r + 1, r)), mode="edge").cumsum(0).cumsum(1); k = 2 * r + 1; return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / k ** 2


def niveles(px, k):
    """Colores medios de k grupos, de oscuro a claro (k-medias)."""
    q = px[rng.choice(len(px), min(9000, len(px)), False)]; l = q @ (.3, .59, .11); c = np.array([q[(l >= a) & (l <= b)].mean(0) for a, b in zip(np.quantile(l, np.linspace(0, 1, k + 1)[:-1]), np.quantile(l, np.linspace(0, 1, k + 1)[1:]))])
    for _ in range(25): n = ((q[:, None] - c[None]) ** 2).sum(-1).argmin(1); c = np.array([q[n == i].mean(0) if (n == i).any() else c[i] for i in range(k)])
    return c[np.argsort(c @ (.3, .59, .11))]


out = {"ancho": W, "alto": H, "familias": {}, "cielo": []}
for y in range(0, H, 92): f = A[y:y + 92][(cielo & (s > .45))[y:y + 92]]; out["cielo"].append([y + 46, "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in np.median(f, 0))])
for n, m in F.items():
    c = niveles(A[m], K[n]); L = []
    for j, (d, t, mi) in enumerate(CAPAS[n]):
        r = max(2, int(t * .36)); fr = caja(m, r); gx, gy = np.meshgrid(np.arange(-d / 2, W + d, d), np.arange(-d / 2, H + d, d * .87)); gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * d / 2; x = (gx + rng.uniform(-.38, .38, gx.shape) * d).ravel(); y = (gy + rng.uniform(-.38, .38, gy.shape) * d).ravel(); xi, yi = np.clip(x, 0, W - 1).astype(int), np.clip(y, 0, H - 1).astype(int); ok = m[yi, xi] & (fr[yi, xi] > mi); q = (B if j == 0 else A)[yi, xi]; lv = ((q[:, None] - c[None]) ** 2).sum(-1).argmin(1); L += [[round(float(a), 1), round(float(b), 1), t, int(e), j] for a, b, e, o in zip(x, y, lv, ok) if o]
    out["familias"][n] = {"colores": ["#%02X%02X%02X" % tuple(int(round(x * 255)) for x in q) for q in c], "hojas": L}; print(n, f"{m.mean() * 100:.1f} %", len(L), out["familias"][n]["colores"])
json.dump(out, open(os.path.join(AQUI, "copas_muestras.json"), "w"), separators=(",", ":")); print(out["cielo"])
