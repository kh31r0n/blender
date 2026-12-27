"""Separa la hoja del pescador en tono y tinta, por vistas, para pintar con ella la ropa y la piel. Se ejecuta con el Python del sistema (PIL y numpy):

    python3 -I calcado.py [F] [P] [D]

Escribe construido/hoja_{F,P,D}.npz a K puntos por píxel: «tono», luminosidad de 0 a 1 sin las líneas, y «tinta», de 0 a 1; «material», de qué es cada punto. Cada pieza lleva después su luminosidad a su propia escala (pintura.py).
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "personajes")]
import numpy as np
from PIL import Image
from filtros import gauss, rellena
import papel as L
K, M, NEGRO = 5, 2, .13   # luminosidad del trazo más oscuro: la tinta guarda cuánto se acerca cada punto a ella


def maximo(a, r):
    """Máximo en un disco de radio r (aproximado con dos cuadrados girados)."""
    def lin(a, n, eje):
        s = a.copy()
        for i in range(1, n + 1): s = np.maximum(s, np.maximum(np.roll(a, i, eje), np.roll(a, -i, eje)))
        return s
    q = lin(lin(a, int(r * .72), 0), int(r * .72), 1); d = a.copy()
    for i in range(1, int(r * .72) + 1):
        for e in (1, -1): d = np.maximum(d, np.maximum(np.roll(a, (i * e, i * e), (0, 1)), np.roll(a, (i * e, -i * e), (0, 1))))
    return np.maximum(q, d)


def vista(v):
    x0, y0, x1, y1 = L.CAJA[v]; im = Image.open(L.HOJA).convert("RGB").crop((x0 - 4, y0 - 4, x1 + 4, y1 + 4)); g = np.asarray(im.resize((im.width * K, im.height * K), Image.BICUBIC), float) / 255; g = g[4 * K:-4 * K, 4 * K:-4 * K]
    l = g @ [.30, .59, .11]; l = gauss(l, .35 * K); r = 2.8 * K; cierre = -maximo(-maximo(l, r), r); cierre = gauss(cierre, .35 * K)   # lo más estrecho que un trazo y más oscuro que su entorno
    ti = np.clip(1.3 * (cierre - l - .012) / np.maximum(cierre - NEGRO, .06), 0, 1); ti = np.maximum(ti, np.clip((.27 - l) / .08, 0, 1)); w = 1 - np.clip(gauss(ti, .5 * K) * 4 - .15, 0, 1); to = rellena(l, w, .5, (3, 6, 12, 24)); ti = np.clip(ti + 1.5 * (ti - gauss(ti, .8 * K)), 0, 1)   # el trazo, más afilado que en la foto de la hoja
    return to, ti


def materiales(v, ti):
    """De qué es cada punto, a M puntos por píxel: 0 fondo, 1 túnica, 2 piel, 3 telas pardas (faja, calzón, vendas), 4 pelo. Las líneas toman lo que tienen al lado."""
    x0, y0, x1, y1 = L.CAJA[v]; g = np.asarray(Image.open(L.HOJA).convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * M, (y1 - y0) * M), Image.BICUBIC), float) / 255; t = np.asarray(Image.fromarray((ti * 255).astype(np.uint8)).resize(((x1 - x0) * M, (y1 - y0) * M), Image.BOX), float) / 255; w = 1 - np.clip(t * 3, 0, 1); g = np.dstack([rellena(g[..., c], w, .5, (2, 4, 8, 16)) for c in range(3)])
    r, gg, b = np.moveaxis(g, -1, 0); mx, mn = g.max(-1), g.min(-1); sat = (mx - mn) / np.maximum(mx, .01); tono = 60 * (gg - b) / np.maximum(r - b, .01); q = np.select([(sat < .13) & (mx > .72), mx < .30, mx < .54, (tono < 28.5) & (sat > .28)], [0, 4, 3, 2], 1); return np.argmax([gauss((q == i).astype(float), 1.6 * M) for i in range(5)], 0).astype(np.uint8)   # sin motas


def main():
    sal = os.path.join(AQUI, "construido"); os.makedirs(sal, exist_ok=True)
    for v in ([q for q in sys.argv[1:] if q in ("F", "P", "D")] or "FPD"):
        to, ti = vista(v); np.savez_compressed(os.path.join(sal, f"hoja_{v}.npz"), tono=(to * 255).astype(np.uint8), tinta=(ti * 255).astype(np.uint8), material=materiales(v, ti)); print("CALCADO", v, to.shape)


if __name__ == "__main__": main()
