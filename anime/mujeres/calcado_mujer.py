"""Separa las láminas de María en tono, tinta y material, vista por vista, para pintar con ellas la ropa. Con el Python del sistema (PIL y numpy):

    python3 calcado_mujer.py [F P D NF NQ ND]

Escribe construido/hoja_{vista}.npz: «tono», luminosidad sin las líneas; «tinta», 0 a 1; «material» (0 fondo, 1 manto, 2 faja, 3 túnica, 4 piel y cuero, 5 pelo). K puntos por píxel de cada papel.
Sigue el método de pueblo/calcado.py.
"""
import os, sys
from collections import deque
import hojas as H
import numpy as np
from PIL import Image
from filtros import gauss, rellena
from cabeza_np import paso
from hojas import CONS, K
M, NEGRO = 2, .13


def maximo(a, r):
    """Máximo en un disco de radio r (aproximado con dos cuadrados girados)."""
    def lin(a, n, eje):
        s = a.copy()
        for i in range(1, n + 1): s = np.maximum(s, np.maximum(np.roll(a, i, eje), np.roll(a, -i, eje)))
        return s
    n = max(1, int(r * .72)); q = lin(lin(a, n, 0), n, 1); d = a.copy()
    for i in range(1, n + 1):
        for e in (1, -1): d = np.maximum(d, np.maximum(np.roll(a, (i * e, i * e), (0, 1)), np.roll(a, (i * e, -i * e), (0, 1))))
    return np.maximum(q, d)


def papel(v, k, borde=4):
    f, (x0, y0, x1, y1), _ = H.VISTAS[v]; an, al = round(x1 - x0), round(y1 - y0); im = Image.open(os.path.join(H.REF, f + ".jpeg")).convert("RGB"); a = np.asarray(im.resize(((an + 2 * borde) * k, (al + 2 * borde) * k), Image.BICUBIC, box=(x0 - borde, y0 - borde, x0 + an + borde, y0 + al + borde)), float) / 255; return a[borde * k:a.shape[0] - borde * k, borde * k:a.shape[1] - borde * k]


def vista(v):
    k = K[v]; g = papel(v, k); fino = 1.0 if v[0] != "N" else .55; l = gauss(g @ [.30, .59, .11], .45 * k * fino); r = 2.8 * k * fino; cierre = gauss(-maximo(-maximo(l, r), r), .35 * k * fino)   # lo más estrecho que un trazo y más oscuro que su entorno
    ti = np.clip(1.3 * (cierre - l - .014) / np.maximum(cierre - NEGRO, .06), 0, 1); w = 1 - np.clip(gauss(ti, .5 * k * fino) * 4 - .15, 0, 1); return rellena(l, w, .5, tuple(q * k / 5 for q in (3, 6, 12, 24))), ti


def fondo(v):
    """El papel que rodea a la figura: se llena desde el borde hasta la línea del contorno. La túnica es casi del color del papel."""
    a = papel(v, 3); ok = (a @ [.30, .59, .11]) > .62; ok &= (a.max(-1) - a.min(-1) < .075) & (a.min(-1) > .82) if v in H.FOTOS else True   # el papel de la hoja repintada es más claro y neutro que el lino
    h, w = ok.shape; m = np.zeros((h, w), bool); q = deque([(y, x) for y in range(h) for x in (0, w - 1) if ok[y, x]] + [(y, x) for x in range(w) for y in (0, h - 1) if ok[y, x]])
    for y, x in q: m[y, x] = True
    while q:
        y, x = q.popleft()
        for i, j in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= i < h and 0 <= j < w and ok[i, j] and not m[i, j]: m[i, j] = True; q.append((i, j))
    H_, W_ = (np.array(papel(v, 1).shape[:2]) * M); return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W_, H_), Image.BOX), float) / 255 > .5


def materiales(v, ti):
    g = papel(v, M); h, w = g.shape[:2]; t = np.asarray(Image.fromarray((ti * 255).astype(np.uint8)).resize((w, h), Image.BOX), float) / 255; p = 1 - np.clip(t * 3, 0, 1); g = np.dstack([rellena(g[..., c], p, .5, (2, 4, 8, 16)) for c in range(3)]) * 255; r, gg, b = np.moveaxis(g, -1, 0); mx, mn = g.max(-1), g.min(-1); s = (mx - mn) / np.maximum(mx, 1); l = g @ [.30, .59, .11]
    q = np.select([fondo(v), (b > r + 4) & (b > gg + 8), (r >= b - 4) & (b > gg + 6) & (l < 135), (l < 78) & (s < .30), (s >= .27) & (r > gg + 12) & (gg > b)], [0, 1, 2, 5, 4], 3); return np.argmax([gauss((q == i).astype(float), 1.0 * M) for i in range(6)], 0).astype(np.uint8)


def main():
    os.makedirs(CONS, exist_ok=True)
    for v in ([q for q in sys.argv[1:] if q in H.VISTAS] or list(H.VISTAS)):
        to, ti = vista(v); ma = materiales(v, ti); np.savez_compressed(os.path.join(CONS, f"hoja_{v}.npz"), tono=(to * 255).astype(np.uint8), tinta=(ti * 255).astype(np.uint8), material=ma); print("CALCADO", v, to.shape, [int((ma == i).sum()) for i in range(6)])
        if "--ver" in sys.argv: C = np.array([(255, 255, 255), (90, 90, 170), (130, 70, 130), (235, 220, 190), (210, 150, 110), (50, 40, 40)], np.uint8); a = Image.fromarray(C[ma]).resize((ti.shape[1] // 2, ti.shape[0] // 2), 0); b = Image.fromarray((255 - ti * 255).astype(np.uint8)).convert("RGB").resize(a.size); c = Image.fromarray((to * 255).astype(np.uint8)).convert("RGB").resize(a.size); o = Image.new("RGB", (a.width * 3, a.height)); [o.paste(i, (n * a.width, 0)) for n, i in enumerate((a, b, c))]; o.save(os.path.join(CONS, f"ver_{v}.png"))


if __name__ == "__main__": main()
