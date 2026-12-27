"""Contornos y rasgos medidos en las láminas nuevas -> medidas.json (todo en los píxeles de cada dibujo).

    python3 -I capas/contornos.py [prueba.png]

F, A y B salen de referencia/capa_calva.jpg, que encaja al píxel con jesus_cara_tres_vistas.jpg y comparte sus cámaras (medidas/cara.json).
P es el perfil de referencia/perfil_y_espalda.jpg: solo vale el tramo de cara que la barba y el pelo dejan ver.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(AQUI, "..", "referencia")
CAJAS = {"F": (3, 0, 536, 603), "A": (543, 0, 1053, 603), "B": (1082, 0, 1613, 603)}


def figura(q): q = q.astype(float); return np.abs(q - np.median(q[6:30, 6:60].reshape(-1, 3), 0)).sum(2) > 62


def borde(m):
    """Puntos (x, y) subpíxel del borde de la máscara, ordenados a lo largo del contorno."""
    m = np.pad(m, 1); ini = tuple(np.argwhere(m)[0]); dirs = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]; p, d, c = ini, 0, []
    for _ in range(40000):   # seguimiento de Moore
        c.append(p)
        for k in range(8):
            e = (d + 6 + k) % 8; q = (p[0] + dirs[e][0], p[1] + dirs[e][1])
            if m[q]: p, d = q, e; break
        if p == ini and len(c) > 20: break
    return np.array([(x - 1, y - 1) for y, x in c], float)


def suaviza(c, k=2):
    w = np.exp(-(np.arange(-3 * k, 3 * k + 1) / k) ** 2 / 2); w /= w.sum(); return np.stack([np.convolve(np.r_[c[-3 * k:, i], c[:, i], c[:3 * k, i]], w, "valid") for i in (0, 1)], 1)


def principal():
    a = np.asarray(Image.open(os.path.join(REF, "capa_calva.jpg")).convert("RGB")); p = np.asarray(Image.open(os.path.join(REF, "perfil_y_espalda.jpg")).convert("RGB")); sal = {}
    f = figura(a)
    for v, (x0, y0, x1, y1) in CAJAS.items():
        m = np.zeros_like(f); m[y0:y1, x0:x1] = f[y0:y1, x0:x1]; c = suaviza(borde(m)); dentro = (c[:, 0] > x0 + 4) & (c[:, 0] < x1 - 4) & (c[:, 1] < y1 - 5); d = np.roll(c, -1, 0) - np.roll(c, 1, 0); n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)   # normal hacia fuera
        sal[v] = np.c_[c, n][dentro][::3].round(2).tolist()
    f = figura(p); m = np.zeros_like(f); m[120:560, 75:345] = f[120:560, 75:345]; c = suaviza(borde(m), 1); d = np.roll(c, -1, 0) - np.roll(c, 1, 0); n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    q = (c[:, 0] > 270) & (c[:, 1] > 200) & (c[:, 1] < 300); sal["P"] = np.c_[c, n][q].round(2).tolist()
    json.dump(sal, open(os.path.join(AQUI, "contornos.json"), "w")); print({k: len(v) for k, v in sal.items()})
    if len(sys.argv) > 1:
        im = Image.fromarray(np.concatenate([a, p])).resize((1617 * 2, 1216 * 2)); dr = ImageDraw.Draw(im)
        for v, col in (("F", "red"), ("A", "red"), ("B", "red"), ("P", "blue")):
            for x, y, nx, ny in sal[v][::3]: y += 608 * (v == "P"); dr.line([(2 * x, 2 * y), (2 * x + 14 * nx, 2 * y + 14 * ny)], fill=col, width=2)
        im.save(sys.argv[1])


if __name__ == "__main__": principal()
