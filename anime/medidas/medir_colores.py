"""Colores de las referencias: cada tono es la mediana de una o varias zonas marcadas a mano. Orden: sombra, medio, sol, claro.

    python3 -I medir_colores.py      (escribe colores.json y colores.png)
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); C, K = [np.asarray(Image.open(os.path.join(AQUI, "../referencia", f)).convert("RGB")).astype(int) for f in ("jesus_cara_tres_vistas.jpg", "jesus_cuerpo.jpg")]
# (imagen, x, y, radio)
Z = {
 "Piel trigueña": ([(C, 285, 532, 4), (C, 300, 520, 3), (C, 815, 495, 4)], [(C, 298, 335, 3), (C, 372, 300, 3), (C, 1390, 320, 5), (C, 1405, 480, 5)], [(C, 235, 340, 4), (C, 280, 200, 8), (C, 840, 355, 4), (C, 1300, 200, 8)], [(C, 198, 325, 4), (C, 262, 335, 3), (C, 215, 232, 4), (C, 805, 355, 4)]),
 "Castaño": ([(C, 165, 400, 3), (C, 390, 380, 4), (C, 1455, 420, 5), (C, 735, 400, 3)], [(C, 400, 200, 4), (C, 1420, 200, 6), (C, 1440, 240, 5)], [(C, 200, 110, 4), (C, 760, 110, 6), (C, 700, 230, 4), (C, 240, 95, 3)], [(C, 176, 175, 3), (C, 710, 155, 2), (C, 1316, 128, 1), (C, 317, 108, 2)]),
 "Castaño barba": ([(C, 280, 388, 3), (C, 280, 434, 2), (C, 338, 470, 3)], [(C, 350, 420, 3), (C, 1370, 440, 5)], [(C, 200, 410, 3), (C, 280, 455, 3), (C, 790, 420, 5)], [(C, 278, 470, 1), (C, 776, 412, 1)]),
}
# telas, cuerda y cuero: zonas rectangulares de la imagen de cuerpo entero; los tonos son grupos por color (k-medias), del más oscuro al más claro
T = {
 "Lino crudo": ([(305, 300, 425, 465), (330, 860, 560, 985), (455, 560, 545, 700)], (195, 160), 4),
 "Manto teja": ([(470, 270, 600, 420), (440, 560, 540, 800), (320, 580, 420, 720), (565, 560, 625, 780)], (95, 0), 4),
 "Cuerda de yute": ([(338, 478, 425, 497), (338, 500, 350, 650), (358, 500, 374, 660)], (70, 0), 4),
 "Cuero curtido": ([(300, 1040, 398, 1085), (494, 1066, 556, 1112)], (40, 0), 4),
}
S = {"tinta": [(C, 125, 178, 1), (C, 222, 290, 1), (C, 148, 135, 1)], "iris": [(C, 226, 306, 1), (C, 335, 306, 1)], "iris sombra": [(C, 215, 297, 1), (C, 341, 292, 1)], "blanco ojo": [(C, 206, 304, 1), (C, 352, 303, 1)], "sombra ojo": [(C, 207, 296, 1), (C, 350, 295, 1)], "labio": [(C, 280, 411, 1), (C, 255, 410, 1)], "ceja": [(C, 230, 268, 1), (C, 330, 268, 1)], "trazo suave": [(C, 288, 221, 0), (C, 240, 231, 0), (C, 203, 372, 0)], "rebote pelo": [(C, 1432, 150, 2), (C, 1490, 250, 2)], "bajo el pelo": [(C, 240, 152, 1), (C, 322, 152, 1)]}
med = lambda zs: "#%02X%02X%02X" % tuple(int(round(v)) for v in np.median(np.concatenate([im[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3) for im, x, y, r in zs]), 0))


def grupos(n):
    """Cuatro tonos de una tela, sin la línea de tinta ni lo que no sea del material."""
    zs, _, k = T[n]; q = np.concatenate([K[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in zs]).astype(float); r, g, b = q.T; L = q @ (.3, .59, .11)
    es = {"Lino crudo": (r - b < 75) & (L > 120), "Manto teja": (r - b > 45) & (r - g > 32) & (L > 45) & (L < 150), "Cuerda de yute": (r - g < 48) & (g - b > 18) & (L > 60), "Cuero curtido": (L > 42) & (L < 118) & (r - g < 48)}[n]; q, L = q[es], L[es]
    c = np.array([q[np.abs(L - np.percentile(L, p)) < 6].mean(0) for p in (6, 30, 65, 95)])
    for _ in range(40): d = ((q[:, None] - c) ** 2).sum(-1).argmin(1); c = np.array([q[d == i].mean(0) if (d == i).any() else c[i] for i in range(4)])
    c = c[np.argsort(c @ (.3, .59, .11))]; print(n, "reparto", np.round(np.bincount(((q[:, None] - c) ** 2).sum(-1).argmin(1), minlength=4) / len(q), 2)); return ["#%02X%02X%02X" % tuple(int(round(v)) for v in x) for x in c]


out = {n: [med(z) for z in t] for n, t in Z.items()}; out.update({n: grupos(n) for n in T}); su = {n: med(z) for n, z in S.items()}
json.dump({"gama": out, "sueltos": su}, open(os.path.join(AQUI, "colores.json"), "w"), ensure_ascii=False, indent=1)
im = Image.new("RGB", (900, 40 * (len(out) + len(su))), "white"); d = ImageDraw.Draw(im)
for i, (n, t) in enumerate([*out.items(), *((n, [c]) for n, c in su.items())]):
    print(f"{n:16s}", *t); d.text((5, 40 * i + 12), n, fill="black")
    for j, c in enumerate(t): d.rectangle((150 + 180 * j, 40 * i, 325 + 180 * j, 40 * i + 37), fill=c)
im.save(os.path.join(AQUI, "colores.png"))
