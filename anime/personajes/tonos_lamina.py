"""Separa la hoja del traje en tonos: de cada vista, cuánta luz lleva la tela (0 sombra, 1 claro), sin las líneas de tinta y sin el color.

    python3 -I tonos_lamina.py      (escribe construido/tono_{F,P,D}_{pano,blanco,seda}.png)

El canal gris es el tono; el alfa, dónde es fiable. Fuera de la prenda el tono se rellena con el de alrededor. Como no lleva color, las mismas sombras valen para un traje de cualquier color.
"""
import os
import numpy as np
from PIL import Image, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); K = 4
import sys; sys.path.insert(0, AQUI)
from filtros import gauss, dilata, erosiona, muestra, rellena
MUEVE = {"F": (5, -239), "P": (-3, -241), "D": (-4, -239)}   # de los píxeles de la lámina de cuerpo a los de la hoja del traje: mismas vistas y misma escala, sin manos ni cabeza
BAJA = {"F": ((400, 8), (440, 8), (540, 6.5), (650, 6.5), (760, 4), (915, 2.5), (975, -4)), "P": ((400, 8), (480, 8), (560, 7), (650, 7), (780, 5), (915, 5), (975, -2)), "D": ((400, 7), (440, 7), (650, 6.5), (780, 5), (915, 3.5), (975, -4))}   # y cuánto más abajo está allí cada altura
CAJA = {"F": (20, 280, 250, 975), "P": (474, 280, 616, 975), "D": (615, 280, 845, 975)}
lum = lambda a: a @ np.array([.30, .59, .11])
sig = lambda x, c, w: 1 / (1 + np.exp(-(x - c) / w))


# costuras, rayas, pinzas y bolsillos de cada vista: van en la malla como líneas de tinta, así que aquí se borran. Puntos en píxeles de la hoja
_m = lambda q, e: [(2 * e - x, y) for x, y in q]
_f = [[(86.2, 486), (87.6, 510), (88.8, 532), (87.8, 548), (86.4, 562)], [(93.4, 646), (91.6, 680), (90.2, 710), (89, 745), (87.6, 775), (87, 805), (86.2, 830), (84.4, 860), (83.4, 880), (82.6, 895), (80.4, 917)], [(72, 561), (90, 563.5), (88, 579), (71, 574)], [(82.5, 414), (85, 430), (89, 446), (94, 463), (100, 480), (106, 495), (112, 510), (117, 526)], [(82, 413.5), (97, 417.5), (109, 407)],
      [(58, 415), (63, 440), (67, 460), (71, 482), (75, 505)], [(74, 570), (72, 562)]]
LINEAS = {"F": _f + [_m(q, 134.5) for q in _f] + [[(132, 584), (132, 610), (133, 632), (135, 648)], [(141, 584), (141, 612), (138, 625), (133, 632)], [(112, 583.5), (158, 583.5)], [(176, 464.5), (198, 462.5), (198, 455)], [(173, 427.5), (181, 424)], [(111.5, 531), (111.6, 531.5)], [(108, 570), (108.1, 570.5)], [(124, 577), (124.2, 577.2)], [(155, 530), (162, 529.5)], [(158, 569.5), (165, 568.5)], [(120, 572), (119, 577), (121, 583)]],
          "P": [[(565, 492), (566, 520), (566.5, 562)], [(537, 562), (571, 563), (571, 577), (540, 578)], [(587, 565), (587.2, 565.4)], [(532, 690), (531, 720), (526, 750), (523, 775), (518, 805), (515, 840), (515, 870), (516, 895), (518, 922)], [(491, 470), (491, 445), (496, 425), (506, 414), (518, 411), (531, 416), (540, 432), (543, 450), (541, 470)], [(541, 418), (556, 440), (570, 466), (582, 490), (588, 508)], [(510, 389), (530, 402), (541, 413), (549, 417)], [(520, 396), (514, 411)], [(512, 602), (516, 617)], [(500, 580), (497, 605), (495, 632)]],
          "D": [[(728.5, 392), (728.2, 430), (728.6, 480), (728.6, 540), (728.6, 600)], [(697, 395), (728, 392), (763, 396)], [(777, 547), (779, 580), (782, 610), (784, 638)], [(680, 547), (678, 580), (676, 610), (674, 638)], [(805, 417), (800, 440), (794, 470), (788, 505)], [(652, 417), (657, 440), (663, 470), (670, 505)], [(694, 650), (692, 690), (690, 730), (690, 775), (690, 830), (689, 870), (686, 920)], [(763, 650), (765, 690), (767, 730), (768, 775), (768, 830), (770, 870), (774, 920)], [(633, 597), (633, 615)], [(826, 597), (826, 615)], [(649, 487), (641, 530)], [(809, 487), (816, 530)], [(638, 545), (635, 620)], [(819, 540), (822, 620)], [(724, 640), (728.5, 602), (733, 640)]]}


def borra(v, h, w):
    from PIL import ImageDraw
    c = CAJA[v]; m = Image.new("L", (w, h)); d = ImageDraw.Draw(m)
    for q in LINEAS[v]:
        p = [((x - c[0]) * K, (y - c[1]) * K) for x, y in q]; d.line(p, fill=255, width=22 if v == "D" and q[0][1] >= 640 else 13, joint="curve"); [d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=255) for x, y in p]
        if len(q) == 2 and abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1]) < 1.2: x, y = p[0]; d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=255)
    return np.asarray(m) > 0


def finas(L, cerca):
    """Restos de contorno: rayas oscuras de menos de 3 píxeles de la hoja pegadas a una línea de tinta."""
    i = Image.fromarray(np.clip(L, 0, 255).astype(np.uint8)); c = np.asarray(i.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(13))).astype(float); return dilata((c - L > 8) & cerca, 3)


def pano(a, quita, seda=False):
    """Tela roja: el tono sale de la luminosidad, por escalones suaves (sombra honda, sombra, sol, claro)."""
    L = lum(a); rojo = (a[..., 0] - a[..., 1] > 22) & (a[..., 0] - a[..., 2] > 18) & (a[..., 1] < 100) & (a[..., 0] < 205); tinta = (L < 33) & (a[..., 0] < 58); w = (rojo & ~dilata(tinta, 5) & ~quita & ~(np.zeros(L.shape, bool) if seda else finas(L, dilata(tinta, 12) | dilata(quita, 14)))).astype(float); w *= erosiona(rojo | tinta, 7); w = gauss(w, .8) * (w > 0); t = gauss(rellena(L, w), 1.8)
    if seda: return np.clip(.55 * (.06 + .24 * sig(t, 37.6, .6) + .22 * sig(t, 46, 1.2) + .26 * sig(t, 60, 2)) + .45 * np.interp(t, [33, 37, 41, 46, 60, 80], [.03, .10, .28, .40, .66, .95]), 0, 1), w
    corte = .10 + .26 * sig(t, 46.5, 1.1) + .30 * sig(t, 60.5, 1.1) + .17 * sig(t, 76, 1.8); liso = np.interp(t, [34, 39, 55, 71, 86, 101], [0, .06, .36, .68, .84, .97]); return np.clip(.68 * corte + .32 * liso, 0, 1), w


def blanco(a, quita):
    L = lum(a); s = a.max(-1) - a.min(-1); b = (L > 168) & (s < 26); w = (b & ~dilata(L < 110, 4)).astype(float); w = gauss(w, .8) * (w > 0); t = gauss(rellena(L, w), 1.6); corte = .32 * sig(t, 190, 3) + .38 * sig(t, 214, 3) + .30 * sig(t, 238, 3); return np.clip(.55 * corte + .45 * np.interp(t, [165, 195, 215, 238, 246], [0, .28, .5, .8, 1]), 0, 1), w


if __name__ == "__main__":
    im = Image.open(os.path.join(AQUI, "referencia", "antagonista_traje.png")).convert("RGB"); os.makedirs(os.path.join(AQUI, "construido"), exist_ok=True)
    for v, c in CAJA.items():
        h, w = (c[3] - c[1]) * K, (c[2] - c[0]) * K; y, x = np.mgrid[:h, :w]; y, x = (y + .5) / K - .5 + c[1], (x + .5) / K - .5 + c[0]; e = np.asarray(im.filter(ImageFilter.MedianFilter(3)).resize((im.width * K, im.height * K), Image.LANCZOS)).astype(float); a = muestra(e, (x + MUEVE[v][0] + .5) * K - .5, (y + MUEVE[v][1] + np.interp(y, *zip(*BAJA[v])) + .5) * K - .5)
        for n, f in (("pano", pano), ("blanco", blanco), ("seda", lambda a, q: pano(a, q, True))): t, w = f(a, borra(v, *a.shape[:2])); Image.fromarray(np.dstack([(t * 255).round(), (np.clip(w, 0, 1) * 255).round()]).astype(np.uint8), "LA").save(os.path.join(AQUI, "construido", f"tono_{v}_{n}.png"))
        print("TONOS", v)
