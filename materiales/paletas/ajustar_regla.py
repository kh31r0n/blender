"""Mide cada color aislado por tono y ajusta la regla «color al sol -> sombra, medio, claro, trasluz». python3 -I ajustar_regla.py -> regla.json

Regla por canal, en lineal: tono = k_c · sol_c ^ p. Se ajusta por familias (obra, hoja, flor) con lo medido en las tres referencias.
"""
import ast, colorsys, json, os
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(AQUI, "..", "..", "reference"); A, B = "f4a098740acb9c4e6cbbd74d2cf4081f.jpg", "ca15869e91a6d39abcce9b3c14ce1a15.jpg"
# nombre: imagen, familia, zona, tono mín-máx (grados), saturación mín-máx
Z = {"Rosa cerezo": (A, "flor", (100, 190, 310, 390), 335, 32, .06, 1), "Rosa pálido": (A, "flor", (20, 20, 260, 180), 300, 25, .04, 1), "Blanco flor": (A, "flor", (330, 200, 730, 620), 35, 100, 0, .30), "Lima": (A, "hoja", (180, 520, 480, 780), 55, 85, .35, 1), "Verde fresco": (A, "hoja", (430, 0, 620, 230), 62, 105, .45, 1),
     "Verde bosque": (A, "hoja", (0, 600, 120, 960), 65, 130, .3, 1), "Naranja arce": (A, "hoja", (480, 640, 736, 880), 8, 40, .5, 1), "Rojo arce": (A, "hoja", (500, 940, 736, 1090), 5, 32, .45, 1), "Amarillo otoño": (A, "hoja", (315, 1000, 480, 1100), 30, 56, .4, 1), "Corteza cálida": (A, "obra", (20, 760, 230, 1090), 18, 50, .15, 1), "Corteza gris": (A, "obra", (600, 395, 736, 465), 20, 60, .1, 1),
     "Crema": (B, "obra", (270, 210, 350, 390), 20, 50, .08, .55), "Tapia": (B, "obra", (575, 420, 725, 490), 25, 55, .05, .5), "Rojo zócalo": (B, "obra", (165, 478, 510, 522), 5, 28, .3, 1), "Teja vieja": (B, "obra", (220, 100, 520, 260), 5, 32, .25, 1), "Caoba": (B, "obra", (185, 235, 270, 460), 8, 35, .3, 1), "Portón": (B, "obra", (745, 435, 782, 512), 5, 30, .15, 1),
     "Hibisco": (B, "flor", (26, 309, 114, 396), 350, 18, .5, 1), "Coral": (B, "flor", (550, 350, 715, 430), 355, 28, .5, 1), "Banano": (B, "hoja", (570, 205, 780, 390), 60, 105, .35, 1), "Cocotero": (B, "hoja", (460, 0, 700, 195), 55, 170, .2, 1), "Copa lejana": (B, "hoja", (820, 285, 945, 385), 60, 175, .2, 1), "Hoja de sombra": (B, "hoja", (0, 40, 240, 195), 60, 110, .4, 1),
     "Musgo": (B, "hoja", (0, 530, 340, 620), 42, 80, .35, 1), "Barro viejo": (B, "obra", (14, 455, 96, 522), 10, 36, .35, 1), "Hoja seca": (B, "hoja", (75, 681, 152, 701), 25, 45, .5, 1)}
hx = lambda c: "#%02X%02X%02X" % tuple(int(round(v)) for v in np.clip(c, 0, 255)); rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
lin = lambda c: np.where(c / 255 <= .04045, c / 255 / 12.92, ((c / 255 + .055) / 1.055) ** 2.4); srgb = lambda l: 255 * np.where(l <= .0031308, l * 12.92, 1.055 * np.clip(l, 1e-9, None) ** (1 / 2.4) - .055)


def medir():
    M = {}; im = {f: np.asarray(Image.open(os.path.join(REF, f)).convert("RGB")).astype(float) for f in (A, B)}
    for n, (f, fam, (x0, y0, x1, y1), h0, h1, s0, s1) in Z.items():
        p = im[f][y0:y1, x0:x1].reshape(-1, 3); mx, mn = p.max(1), p.min(1); d = mx - mn + 1e-6; h = np.select([mx == p[:, 0], mx == p[:, 1]], [((p[:, 1] - p[:, 2]) / d) % 6, (p[:, 2] - p[:, 0]) / d + 2], (p[:, 0] - p[:, 1]) / d + 4) * 60; s = d / (mx + 1e-6)
        q = p[((h >= h0) & (h <= h1) if h0 < h1 else (h >= h0) | (h <= h1)) & (s >= s0) & (s <= s1) & (mx > 30)]; l = q @ [.3, .59, .11]; M[n] = (fam, *[hx(q[np.abs(l - np.percentile(l, k)) < 4].mean(0)) for k in (12, 40, 74, 95)], round(len(q) / len(p), 2))
    return M


def main():
    M = medir(); [print(f"{n:16s}", *v) for n, v in M.items()]; src = open(os.path.join(AQUI, "..", "calle", "comun.py")).read(); T = {"obra": [], "hoja": [], "flor": []}
    def dic(n): i = src.index(n + " = {") + len(n) + 3; return ast.literal_eval(src[i:src.index("\n}", i) + 2])
    for n, v in dic("PALETA").items():
        if n.startswith(("Muro", "Cal", "Puerta", "Terracota", "Madera", "Losa de", "Bordillo", "Piedra")) and "sombra" not in n: T["obra"].append(v[:4])
    for v in dic("HOJAS").values(): T["hoja"].append(v[:4])
    for n, (f, *v, _) in M.items(): T[f].append(v)
    T["flor"] += [T["obra"][0], T["obra"][1]]; R = {}   # dos muros vivos sujetan la familia corta
    for f, L in T.items():
        R[f] = {}; X = np.array([lin(rgb(v[2])) for v in L]).clip(2e-3)
        for t, i in (("sombra", 0), ("medio", 1), ("claro", 3)):
            Y = np.array([lin(rgb(v[i])) for v in L]).clip(2e-3); a = np.zeros((X.size, 4)); a[np.arange(X.size), np.tile(range(3), len(L))] = 1; a[:, 3] = np.log(X).ravel(); w = np.sqrt(Y.ravel() + .02); c = np.linalg.lstsq(a * w[:, None], np.log(Y).ravel() * w, rcond=None)[0]
            if t == "claro": c[3] = min(c[3], 1)
            k = np.exp(c[:3]); e = np.linalg.norm(srgb((k * X ** c[3]).clip(0, 1)) - srgb(Y), axis=1); R[f][t] = {"k": [round(float(v), 4) for v in k], "p": round(float(c[3]), 4)}; print(f"{f:5s} {t:7s} k={np.round(k, 3)} p={c[3]:.2f}  error medio {e.mean():.0f} máx {e.max():.0f} de 441")
    json.dump({"regla": R, "medidas": {n: v[1:5] for n, v in M.items()}, "familia": {n: v[0] for n, v in M.items()}}, open(os.path.join(AQUI, "regla.json"), "w"), ensure_ascii=False, indent=1)


main()
