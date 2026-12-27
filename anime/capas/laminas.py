"""Separa cada vista del dibujo calvo en dos capas para proyectarlas sobre la malla: el tono de la piel, sin líneas, y la tinta.

    python3 -I capas/laminas.py [carpeta]

Escribe calva_F.png, calva_A.png y calva_B.png: rojo = luminosidad de la piel (0-255), verde = fuerza de la tinta, azul = zona válida, alfa = tinta de los contornos interiores.
"""
import json, multiprocessing, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); VISTAS = {"F": (3, 0, 533, 604), "A": (543, 0, 510, 604), "B": (1082, 0, 531, 604)}; E = 4   # E: ampliación
TINTA = 26.0   # luminosidad de la tinta sepia
# zonas que dibujan las tiras (ojos y boca) y no la lámina
OJOS = {"F": [(217, 299, 33, 15), (341, 299, 33, 15)], "A": [(837, 321, 35, 17), (925, 304, 19, 15)], "B": [(1340, 304, 33, 16), (1241, 298, 23, 15)]}
BOCA = {"F": [(233, 412.5), (281, 413.5), (327, 411.5)], "A": [(851, 427), (880, 422), (903, 419), (921, 411)], "B": [(1249, 407), (1274, 412.5), (1300, 414.5), (1328, 415.5)]}
# líneas que son contorno de una forma sobre otra (mentón, nariz, oreja y cuello): van en el canal alfa y solo se ven desde la cámara de su dibujo; desde otra las pone la malla
OCULTA = {"F": [[(345, 440), (320, 470), (310, 478), (300, 482), (280, 484), (260, 482), (250, 478), (240, 470), (215, 442)], [(159, 262), (161, 280), (166, 310), (174, 360)], [(397, 262), (395, 280), (391, 310), (381, 360)]],
          "A": [[(921, 436), (919, 455), (915, 470), (905, 480), (890, 485), (876, 488), (862, 485), (850, 477)], [(905, 296), (909, 312), (913, 325), (917, 345), (923, 365), (927, 378), (922, 389)], [(713, 372), (709, 400), (703, 430)], [(706, 346), (717, 362), (728, 370), (735, 370), (742, 365)], [(884, 486), (880, 515), (874, 548)]],
          "B": [[(1325, 471), (1320, 475), (1305, 482), (1295, 483.5), (1280, 482), (1262, 477), (1254, 468), (1250, 458)], [(1264, 381), (1254, 375), (1249, 366), (1253, 355), (1258, 338), (1262, 315), (1267, 292)], [(1442, 366), (1446, 400), (1450, 430)], [(1447, 347), (1438, 358.5), (1430, 361), (1424, 358)], [(1266, 480), (1268.6, 510)]]}
OREJA = {"F": [], "A": [[(694, 296), (703, 281), (714, 278), (724, 284), (735, 298)]], "B": [[(1433, 288), (1444, 272), (1454, 267), (1464, 266), (1475, 282)]]}   # hélix sobre el cráneo: banda más ancha
NADA = {"F": [[(181, 416), (181, 450)], [(370.5, 416), (370.5, 455)]], "A": [], "B": []}   # silueta de fuera, que siempre dibuja la malla
paso = lambda x, a, b: (lambda s: s * s * (3 - 2 * s))(np.clip((x - a) / (b - a), 0, 1))
im8 = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
bor = lambda a, r: np.asarray(im8(a).filter(ImageFilter.GaussianBlur(r))).astype(float)


def rellena(a, m):
    """Completa donde m = 0 con lo que hay alrededor (pirámide de medias)."""
    if min(a.shape) < 3: return np.full_like(a, (a * m).sum() / max(m.sum(), 1e-6))
    h, w = a.shape; H, W = (h + 1) // 2, (w + 1) // 2; p = np.zeros((H * 2, W * 2)); q = p.copy(); p[:h, :w] = a * m; q[:h, :w] = m; s = lambda x: x.reshape(H, 2, W, 2).sum((1, 3)); n = s(q); b = rellena(s(p) / np.maximum(n, 1e-6), np.minimum(n, 1.0)); g = np.asarray(Image.fromarray(b.astype(np.float32)).resize((W * 2, H * 2), Image.BILINEAR))[:h, :w]
    return a * m + g * (1 - m)


def lamina(v, ref, cont):
    x0, y0, w, h = VISTAS[v]; im = ref.crop((x0, y0, x0 + w, y0 + h)).resize((w * E, h * E), Image.LANCZOS); a = np.asarray(im).astype(float); L = a @ np.array([.3, .59, .11]); T = lambda q: [((x - x0) * E, (y - y0) * E) for x, y in q]
    q = np.array([p[:2] for p in cont]); i = int(np.hypot(*(np.roll(q, -1, 0) - q).T).argmax()) + 1; cont = np.roll(q, -i, 0).tolist()   # empieza y acaba en el corte del pecho
    dib = Image.new("L", im.size, 0); ImageDraw.Draw(dib).polygon(T([p[:2] for p in cont] + [(cont[-1][0], 700), (cont[0][0], 700)]), fill=255); k = lambda i, px: i.filter(ImageFilter.MinFilter(2 * int(px * E / 2) + 1))
    den = np.asarray(k(dib, 6)).astype(float) / 255; nt = np.asarray(k(dib, 6.5)).astype(float) / 255; oc = Image.new("L", im.size, 0); d = ImageDraw.Draw(oc)
    for l in OCULTA[v]: d.line(T(l), fill=255, width=int(9 * E), joint="curve")
    for l in OREJA[v]: d.line(T(l), fill=255, width=int(15 * E), joint="curve")
    oc = np.asarray(oc).astype(float) / 255; no = Image.new("L", im.size, 0); d = ImageDraw.Draw(no)
    for l in NADA[v]: d.line(T(l), fill=255, width=int(9 * E))
    nt = nt * (1 - np.asarray(no).astype(float) / 255)
    ojo = Image.new("L", im.size, 0); d = ImageDraw.Draw(ojo)
    for cx, cy, rx, ry in OJOS[v]: d.ellipse([(cx - rx - x0) * E, (cy - ry - y0) * E, (cx + rx - x0) * E, (cy + ry - y0) * E], fill=255)
    pli = ojo.copy(); d = ImageDraw.Draw(pli)
    for cx, cy, rx, ry in OJOS[v]: d.ellipse([(cx - rx - 9 - x0) * E, (cy - ry - 10 - y0) * E, (cx + rx + 9 - x0) * E, (cy + ry - 2 - y0) * E], fill=255)   # el pliegue del párpado también lo dibuja una tira
    ojo = np.asarray(ojo).astype(float) / 255; pli = np.asarray(pli).astype(float) / 255; bo = Image.new("L", im.size, 0); ImageDraw.Draw(bo).line(T(BOCA[v]), fill=255, width=int(6.5 * E), joint="curve"); bo = np.asarray(bo).astype(float) / 255
    negro = np.asarray(im8((L < 92) * 255).filter(ImageFilter.MaxFilter(2 * int(1.6 * E) + 1))).astype(float) / 255 * pli   # restos de pestaña junto al ojo: no son tono de piel
    piel = rellena(L, den * (1 - ojo) * (1 - negro)); n = 2 * int(3.6 * E / 2) + 1; cierre = np.asarray(im8(piel).filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.MinFilter(n))).astype(float); cierre = bor(cierre, .6 * E)   # tapa las líneas finas
    s = np.clip((cierre - L - 7) / np.maximum(cierre - TINTA, 40), 0, 1); s = bor(s * 255, .35 * E) / 255; pico = np.asarray(im8(s * 255).filter(ImageFilter.MaxFilter(2 * int(2.2 * E) + 1)).filter(ImageFilter.GaussianBlur(1.6 * E))).astype(float) / 255
    tinta = np.clip(1.25 * pico, 0, 1) * paso(s / np.maximum(pico, .02), .28, .66) * paso(pico, .04, .10) * nt * (1 - pli) * (1 - bo)
    zona = np.asarray(im8(den * 255).filter(ImageFilter.GaussianBlur(2.5 * E))).astype(float) / 255; zona = paso(zona, .55, 1.0); yy = np.arange(h * E)[:, None] / E; zona = zona * paso(yy, h - 2, h - 26)
    tono = cierre; return Image.merge("RGBA", [im8(tono), im8(tinta * (1 - oc) * 255), im8(zona * 255), im8(tinta * oc * 255)])


def _una(v):
    ref = Image.open(os.path.join(AQUI, "../referencia/capa_calva.jpg")).convert("RGB"); lamina(v, ref, json.load(open(os.path.join(AQUI, "contornos.json")))[v]).save(os.path.join(SAL, f"calva_{v}.png")); return v


SAL = sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else os.path.join(AQUI, "laminas")
if __name__ == "__main__":
    os.makedirs(SAL, exist_ok=True)
    with multiprocessing.Pool(3) as p: print("LAMINAS", p.map(_una, "FAB"))
