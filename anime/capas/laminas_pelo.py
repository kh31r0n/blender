"""Separa el pelo y la barba de cada dibujo: máscaras, tono sin líneas, tinta y contorno del volumen.

    python3 capas/laminas_pelo.py [carpeta]

Escribe pelo_{F,A,B,C,N,D}.png a 4 aumentos (rojo = tono, verde = tinta, azul = distancia al borde del pelo, alfa = distancia al borde de la barba o la ceja; 128 = borde, 1 píxel del dibujo = 6) y contornos_pelo.json.
"""
import json, multiprocessing, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import imagen as I
from contornos import borde, suaviza
from laminas import rellena, paso, bor, im8
E, W = 4, 1617
VISTAS = {"F": ("capa_pelo", (3, 0, 533, 604)), "A": ("capa_pelo", (543, 0, 510, 604)), "B": ("capa_pelo", (1082, 0, 531, 604)), "C": ("espalda_tres_cuartos", (36, 0, 500, 604)), "N": ("espalda_tres_cuartos", (540, 0, 536, 604)), "D": ("espalda_tres_cuartos", (1081, 0, 500, 604))}
_f = [(280, 240), (190, 240), (183, 250), (176, 262), (168, 266), (157, 282), (163, 300), (168, 330), (170, 352), (172, 375), (173, 400), (178, 414), (185, 428), (192, 440), (200, 452), (240, 505), (280, 530)]
_c = [(90, 180), (127, 183), (131, 200), (138, 220), (147, 238), (158, 249), (168, 255), (180, 261), (190, 267), (205, 279), (215, 290), (214, 300), (213, 320), (213, 350), (210, 380), (204, 400), (194, 414), (188, 420), (150, 430), (90, 430)]
# zona de la cara (barba, bigote y cejas): lo que queda fuera es melena
CARA = {"F": _f + [(560 - x, y) for x, y in _f[::-1]], "C": _c, "D": [(W - x, y) for x, y in _c], "N": [],
        "A": [(757, 304), (735, 316), (737, 330), (740, 350), (741, 372), (742, 395), (740, 414), (748, 414), (755, 434), (780, 458), (815, 484), (845, 500), (890, 520), (905, 524), (920, 508), (926, 480), (930, 440), (933, 412), (935, 395), (925, 380), (925, 300), (938, 285), (946, 272), (950, 256), (944, 235), (822, 235), (817, 250), (806, 268), (790, 284), (768, 301)],
        "B": [(1432, 306), (1430, 320), (1427, 340), (1426, 360), (1427, 380), (1427, 402), (1421, 404), (1418, 420), (1405, 438), (1370, 468), (1345, 485), (1320, 504), (1275, 524), (1262, 517), (1250, 502), (1243, 487), (1240, 470), (1236, 440), (1233, 420), (1232, 400), (1234, 390), (1238, 380), (1229, 350), (1222, 330), (1223, 300), (1218, 283), (1212, 268), (1211, 255), (1216, 240), (1370, 240), (1378, 258), (1388, 277), (1400, 291), (1411, 300)]}

HOMBRO = {"C": (169, 428, 440, 425), "D": (169, 428, 440, 425), "N": (681, 935, 398, 398)}

def mascaras(v):
    n, (x, y, w, h) = VISTAS[v]; im = Image.open(os.path.join(AQUI, "../referencia", n + ".jpg")).convert("RGB").crop((x, y, x + w, y + h)); a = np.asarray(im).astype(float); L = a @ [.3, .59, .11]; fondo = (a[..., 2] > a[..., 0] + 2) & (L > 150); piel = ~fondo & (L > 136); e, t = I.piezas(piel); piel &= np.isin(e, np.where(t > 400)[0]); todo = ~fondo & ~piel
    z = Image.new("L", im.size, 0)
    if CARA[v]: ImageDraw.Draw(z).polygon([(p - x, q - y) for p, q in CARA[v]], fill=1)
    z = np.asarray(z).astype(bool); X, Y = np.meshgrid(np.arange(w) + x, np.arange(h) + y)
    if v in HOMBRO: q = X if v != "D" else W - X; z0, z1, y0, y1 = HOMBRO[v]; todo &= ~(((q < z0) & (Y > y0)) | ((q > z1) & (Y > y1)))   # la línea de los hombros no es pelo
    pelo = todo & ~z; e, t = I.piezas(pelo); t[0] = 0; pelo = I.rellena_huecos(np.isin(e, np.where(t > 900)[0]), 60); barba = todo & z if v in "FAB" else np.zeros_like(todo); return im, a, pelo, barba, fondo


def volumen(v, pelo, fondo, r=11):
    """Contorno de la masa del pelo, sin puntas ni hebras (apertura de radio r), solo donde da al fondo."""
    x, y = VISTAS[v][1][:2]; d = I.distancia(pelo, 40); m = I.distancia(d > r, 40) > -r + .5; e, t = I.piezas(m); t[0] = 0; m = e == t.argmax(); c = suaviza(borde(m), 3); d = np.roll(c, -1, 0) - np.roll(c, 1, 0); n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    q = c + n * 5; ok = I.muestrea(fondo.astype(float), q[:, 0], q[:, 1]) > .9; ok &= np.abs(I.muestrea(I.distancia(pelo, 40), c[:, 0], c[:, 1])) < 2.2; return np.c_[c + [x, y], n][ok][::3]


def lamina(v):
    im, a, pelo, barba, fondo = mascaras(v); w, h = im.size; g = im.resize((w * E, h * E), 1); b = np.asarray(g).astype(float); L = b @ [.3, .59, .11]; cerca = lambda m: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).resize((w * E, h * E), 0)) > 0
    def amp(m):
        """Distancia al borde: fina (a 4 aumentos, sin escalera) junto al borde y gruesa lejos."""
        if not m.any(): return np.zeros((h * E, w * E))
        lej = np.asarray(Image.fromarray(I.distancia(m, 24).astype(np.float32)).resize((w * E, h * E), 2)); f = I.distancia(((L < 130) & cerca(m)) | (lej > 1.6), 26) / E; d = np.where(np.abs(f) < 5, f, np.where(np.abs(lej) < 5, np.sign(lej) * 5, lej)); return np.clip(d / 21 * 127 + 128, 0, 255)
    dp, db = amp(pelo), amp(barba); den = (np.maximum(dp, db) > 128 + 6 * 2.6) & (np.asarray(im8(255 * ((b[..., 2] > b[..., 0] - 4) & (L > 110))).filter(ImageFilter.MaxFilter(9))) < 128);   # sin los huecos claros entre mechones
    piel = rellena(L, den.astype(float)); n = 2 * int(2.6 * E / 2) + 1; cie = bor(np.asarray(im8(piel).filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.MinFilter(n))).astype(float), .5 * E)
    if barba.any(): k = 2 * int(1.1 * E / 2) + 1; cb = bor(np.asarray(im8(piel).filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))).astype(float), .4 * E); cie = np.where(db > dp, cb, cie)   # en la barba el pelo corto se queda en el tono
    s = np.clip((cie - L - 6) / np.maximum(cie - 20, 30), 0, 1) * (np.maximum(dp, db) > 128); s = bor(s * 255, .3 * E) / 255
    Image.merge("RGBA", [im8(cie), im8(255 * paso(s, .10, .62)), im8(dp), im8(db)]).save(os.path.join(SAL, f"pelo_{v}.png")); return v, volumen(v, pelo, fondo).round(2).tolist()


SAL = sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else os.path.join(AQUI, "laminas")
if __name__ == "__main__":
    with multiprocessing.Pool(6) as p: r = dict(p.map(lamina, "FABCND"))
    json.dump(r, open(os.path.join(AQUI, "contornos_pelo.json"), "w")); print("PELO", {k: len(c) for k, c in r.items()})
