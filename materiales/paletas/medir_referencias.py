"""Mide la paleta de las referencias por zonas (k-medias) y dibuja la lámina. python3 -I medir_referencias.py -> medidas_referencias.json y paleta_referencias.jpg"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(AQUI, "..", "..", "reference")
Z = {
    "Copas de colores": ("f4a098740acb9c4e6cbbd74d2cf4081f.jpg", {
        "Flor rosa": (120, 200, 300, 380), "Flor rosa pálido": (30, 60, 180, 170), "Flor blanca": (380, 240, 560, 560), "Follaje lima": (240, 530, 470, 700), "Hoja verde fresca": (430, 60, 600, 220), "Follaje verde": (0, 780, 110, 920),
        "Arce naranja": (490, 690, 736, 860), "Arce rojizo": (510, 960, 720, 1080), "Follaje amarillo": (320, 1000, 470, 1100), "Corteza cálida": (60, 780, 220, 1000), "Corteza oscura": (600, 395, 736, 460), "Cielo": (230, 400, 330, 480), "Cielo bajo": (430, 900, 500, 980), "Nube": (385, 780, 450, 830)}),
    "Casa y charco": ("ca15869e91a6d39abcce9b3c14ce1a15.jpg", {
        "Muro crema": (240, 215, 350, 400), "Tapia con musgo": (560, 420, 730, 520), "Zócalo rojo": (165, 478, 500, 520), "Teja de barro": (200, 90, 540, 260), "Madera de columna": (198, 200, 232, 460), "Puerta de madera": (228, 250, 266, 455), "Portón": (745, 435, 782, 512),
        "Hibisco rojo": (28, 311, 62, 341), "Flor coral": (575, 360, 710, 420), "Banano": (575, 210, 760, 380), "Cocotero": (470, 10, 690, 190), "Árbol": (820, 290, 940, 370), "Hoja de primer plano": (0, 60, 230, 190), "Musgo": (0, 535, 330, 620), "Hoja seca": (75, 682, 150, 701),
        "Maceta": (15, 455, 95, 520), "Asfalto": (420, 540, 1100, 600), "Charco": (720, 640, 1050, 730), "Cielo intenso": (880, 5, 1000, 50), "Cielo bajo": (900, 330, 1000, 380), "Nube": (700, 40, 930, 250)}),
}


def tonos(p, k=5, n=5000):
    r = np.random.default_rng(0); p = p[r.choice(len(p), min(len(p), n), False)]; c = p[r.choice(len(p), k, False)]
    for _ in range(40): d = ((p[:, None] - c) ** 2).sum(2).argmin(1); c = np.array([p[d == i].mean(0) if (d == i).any() else c[i] for i in range(k)])
    w = np.bincount(d, minlength=k) / len(d); return [("#%02X%02X%02X" % tuple(int(round(v)) for v in c[i]), round(float(w[i]), 2)) for i in np.argsort(c @ [.3, .59, .11])]


def main():
    M = {}; f = lambda t: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", t); im = Image.new("RGB", (1880, 1130), "#F4F6F8"); d = ImageDraw.Draw(im)
    for j, (t, (a, zs)) in enumerate(Z.items()):
        x = 30 + j * 930; q = Image.open(os.path.join(REF, a)).convert("RGB"); v = np.asarray(q).astype(float); M[t] = {}; d.text((x, 16), f"{t}  {q.size[0]}×{q.size[1]}", fill="#22304A", font=f(22))
        for i, (n, (x0, y0, x1, y1)) in enumerate(zs.items()):
            ts = tonos(v[y0:y1, x0:x1].reshape(-1, 3)); M[t][n] = ts; y = 60 + i * 50; c = q.crop((x0, y0, x1, y1)); c.thumbnail((78, 42)); im.paste(c, (x, y)); d.text((x + 88, y + 12), n, fill="#22304A", font=f(15))
            for k, (h, w) in enumerate(ts): X = x + 270 + k * 122; d.rectangle((X, y, X + 116, y + 28), fill=h); d.text((X, y + 29), f"{h} {w * 100:.0f}%", fill="#5A6780", font=f(11))
    json.dump(M, open(os.path.join(AQUI, "medidas_referencias.json"), "w"), ensure_ascii=False, indent=1); im.save(os.path.join(AQUI, "paleta_referencias.jpg"), quality=92)
    for t, zs in M.items(): print(t); [print(f"  {n:22s}", " ".join(h for h, _ in ts)) for n, ts in zs.items()]


main()
