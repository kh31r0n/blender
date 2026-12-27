"""Separa una hoja de cabeza (frente, tres cuartos, perfil y espalda en fila) en tono, tinta y material, y la registra sobre las mismas vistas del modelo. Con el Python del sistema:

    python3 -I calco_cabeza.py pastor T      (T: carpeta con las vistas r_pastor_{0..3}.png de cabeza_vistas.py)

Escribe construido/cabeza_<nombre>.npz. Cada vista lleva su transformación: píxel de la hoja = s · píxel del modelo + (tx, ty). «material»: 0 fondo, 1 tela, 2 piel, 3 pelo o barba.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "personajes")]
import numpy as np
from PIL import Image, ImageDraw
from filtros import gauss, rellena, muestra
from calcado import maximo
LADO, METROS = 640, .44   # vistas del modelo: píxeles y metros de lado
TOPE = 78   # de ahí para arriba, en la hoja, están los rótulos (en píxeles de 640)


def registrar(ho, mo):
    """Escala y desplazamiento que mejor llevan el modelo a la hoja: mínima diferencia de luminosidad, de grueso a fino."""
    k = ho.shape[0] and ho.shape[1] / LADO; mejor = (k, 0.0, 0.0); L_ = lambda a: a @ [.30, .59, .11]
    for paso_, ds, dt, n in ((8, .03, 24, 7), (4, .012, 8, 7), (2, .005, 3, 7), (1, .002, 1.2, 7)):
        H, M = gauss(L_(ho), paso_ * k * .8), gauss(L_(mo[..., :3]), paso_ * .8); y, x = np.mgrid[TOPE + 12:600:paso_, 8:LADO - 8:paso_].astype(float); mm = muestra(M, x, y); s0, x0, y0 = mejor; best = (1e9, mejor)
        for s in np.linspace(s0 - ds * k, s0 + ds * k, n):
            cx = (s0 - s) * LADO / 2; cy = (s0 - s) * 330
            for tx in np.linspace(x0 + cx - dt * k, x0 + cx + dt * k, n):
                for ty in np.linspace(y0 + cy - dt * k, y0 + cy + dt * k, n): d = np.abs(muestra(H, s * x + tx, s * y + ty) - mm); e = np.minimum(d, .25).mean(); best = min(best, (e, (s, tx, ty)))
        mejor = best[1]
    return mejor, best[0]


def separar(g, pelo_gris):
    l = gauss(g @ [.30, .59, .11], .6); r = 5.0; cierre = gauss(-maximo(-maximo(l, r), r), 1.0); ti = np.clip(1.15 * (cierre - l - .02) / np.maximum(cierre - .10, .06), 0, 1); ti = np.maximum(ti, np.clip((.16 - l) / .06, 0, 1) * (cierre > .22)); w = 1 - np.clip(gauss(ti, 1.0) * 4 - .15, 0, 1); to = rellena(l, w, .5, (2, 4, 8, 16))
    c = np.dstack([rellena(g[..., i], w, .5, (2, 4, 8, 16)) for i in range(3)]); mx, mn = c.max(-1), c.min(-1); sat = (mx - mn) / np.maximum(mx, .01); R, G, B = np.moveaxis(c, -1, 0); azul = B > R + .03
    if pelo_gris: q = np.select([(mx > .90) & (sat < .06), (sat < .17) & (mx < .80), (sat > .40)], [0, 3, 2], 1)
    else: q = np.select([(mx > .90) & (sat < .06), azul, mx < .40], [0, 1, 3], 2)
    return to, ti, np.argmax([gauss((q == i).astype(float), 2.0) for i in range(4)], 0)


def interior(q):
    """Lo que no es fondo, sin las líneas de la cuadrícula: el fondo es lo que se alcanza desde el borde de la imagen."""
    m = q != 0; e = -maximo(-m.astype(float), 3.0) > .5; m = maximo(e.astype(float), 3.0) > .5; im = Image.fromarray(np.where(m, 255, 0).astype(np.uint8)); h, w = m.shape
    for x, y in [(x, y) for x in range(0, w, 8) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 8) for x in (0, w - 1)]:
        if im.getpixel((x, y)) == 0: ImageDraw.floodfill(im, (x, y), 128)
    return np.asarray(im) != 128


def main():
    n, T = sys.argv[1:3]; im = Image.open(os.path.join(AQUI, "referencia", f"{n}_cabeza.jpeg")).convert("RGB"); w = im.width / 4; sal = {}
    for i in range(4):
        ho = np.asarray(im.crop((round(i * w), 0, round((i + 1) * w), im.height)), float) / 255; m = Image.open(os.path.join(T, f"r_{n}_{i}.png")).convert("RGBA"); f = Image.new("RGBA", m.size, (244, 244, 239, 255)); f.alpha_composite(m); mo = np.asarray(f, float)[..., :3] / 255; ho[:int(TOPE * w / LADO)] = (.957, .957, .937)
        tr, e = registrar(ho, mo); to, ti, q = separar(ho, n == "pastor"); print(f"CABEZA {n} vista {i}: escala {tr[0]:.4f}, desplazamiento {tr[1]:.1f} {tr[2]:.1f}, diferencia {e:.4f}", flush=True); sal |= {f"tono{i}": (to * 255).astype(np.uint8), f"tinta{i}": (ti * 255).astype(np.uint8), f"material{i}": q.astype(np.uint8), f"tr{i}": np.array(tr), f"dentro{i}": interior(q), f"color{i}": (ho * 255).astype(np.uint8)}
    np.savez_compressed(os.path.join(AQUI, "construido", f"cabeza_{n}.npz"), **sal)


if __name__ == "__main__": main()
