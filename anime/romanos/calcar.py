"""Separa las hojas del centurión en silueta, tono, tinta y color, por vistas. Con el Python del sistema:

    python3 -I calcar.py [cuerpo] [vestido] [escena] [cabeza] [pelo]

Escribe construido/hoja_<nombre>_<vista>.npz: «dentro» (silueta), «tono» (luminosidad sin las líneas), «tinta» (0 a 1) y «color» (sin las líneas), a la resolución de la hoja por ESC.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "personajes")]
import numpy as np
from multiprocessing import Pool
try: from PIL import Image
except ImportError: Image = None   # dentro de Blender solo se usan los filtros
from filtros import gauss, rellena
LUZ = np.array([.30, .59, .11])


def disco(a, r, f=np.maximum):
    """Máximo (o mínimo) en un disco de radio r."""
    r = int(round(r)); s = a.copy(); h = a.copy(); ant = 0; anchos = {}
    for dy in range(r + 1): anchos.setdefault(int(np.sqrt(r * r - dy * dy) + .5), []).append(dy)
    for w in range(r + 1):   # h: máximo horizontal de medio ancho w
        if w: h = f(h, f(np.roll(a, w, 1), np.roll(a, -w, 1)))
        for dy in anchos.get(w, ()): s = f(s, f(np.roll(h, dy, 0), np.roll(h, -dy, 0)))
    return s


def silueta(g, fondo, tol=.085, r=3, cierra=0):
    """Lo que no es papel, sin las líneas de guía: el papel es lo que se alcanza desde el borde de la imagen."""
    papel = np.abs(g - fondo).max(-1) < tol; m = (~papel).astype(float); m = disco(disco(m, r, np.minimum), r) > .5   # fuera las rayas finas
    m |= (~papel) & (disco(m.astype(float), 2) > .5); e = etiquetas(~m); fuera = np.unique(np.concatenate([e[0], e[-1], e[:, 0], e[:, -1]])); return ~np.isin(e, fuera[fuera > 0])


def etiquetas(m):
    """Número de trozo conexo de cada punto (0 fuera de m), por tramos de fila."""
    pad = []; tr = []; d = np.diff(np.pad(m.astype(np.int8), ((0, 0), (1, 1))), axis=1); ant = []
    def raiz(i):
        while pad[i] != i: pad[i] = pad[pad[i]]; i = pad[i]
        return i
    for y in range(m.shape[0]):
        act = []; k = 0
        for a, b in zip(np.flatnonzero(d[y] == 1), np.flatnonzero(d[y] == -1)):
            i = len(pad); pad.append(i); tr.append((y, a, b)); act.append((a, b, i))
            while k < len(ant) and ant[k][1] < a: k += 1
            j = k
            while j < len(ant) and ant[j][0] <= b: pad[raiz(i)] = raiz(ant[j][2]); j += 1
        ant = act
    e = np.zeros(m.shape, int)
    for i, (y, a, b) in enumerate(tr): e[y, a:b] = raiz(i) + 1
    return e


def mayor(m, minimo=400):
    """Quita los trozos sueltos pequeños."""
    e = etiquetas(m); n = np.bincount(e.ravel()); n[0] = 0; return (n >= minimo)[e]


def separar(g, r, negro=.12, fuerte=1.25):
    """Tono y color sin las líneas, y tinta. r: medio ancho del trazo más grueso, en píxeles."""
    l = gauss(g @ LUZ, .5); cierre = gauss(-disco(-disco(l, r), r), 1.0); ti = np.clip(fuerte * (cierre - l - .02) / np.maximum(cierre - negro, .06), 0, 1); w = 1 - np.clip(gauss(ti, .8) * 4 - .15, 0, 1); ra = (2, 4, 8, 16)
    return rellena(l, w, .5, ra), np.clip(ti + 1.2 * (ti - gauss(ti, 1.4)), 0, 1), np.dstack([rellena(g[..., i], w, .5, ra) for i in range(3)])


def guarda(n, v, g, de, r, esc, **k):
    to, ti, co = separar(g, r, **k); np.savez_compressed(os.path.join(AQUI, "construido", f"hoja_{n}_{v}.npz"), dentro=de, tono=(np.clip(to, 0, 1) * 255).astype(np.uint8), tinta=(ti * 255).astype(np.uint8), color=(np.clip(co, 0, 1) * 255).astype(np.uint8), orig=(g * 255).astype(np.uint8), esc=esc); print("CALCADO", n, v, to.shape, flush=True)


def recorte(im, c, esc): q = im.crop(c); q = q.resize((q.width * esc, q.height * esc), Image.BICUBIC) if esc > 1 else q; return np.asarray(q, float) / 255


def sin_guias(im, x0=80, x1=105, y0=480, y1=1300):
    """Borra las rayas horizontales de la hoja de cabeza, que cruzan la cara: se buscan en el margen y se rellenan con lo de encima y lo de debajo."""
    g = np.asarray(im, float).copy(); c = g[:, x0:x1].mean((1, 2)); f = [y for y in range(y0, y1) if c[y] < c[y0:y1].max() - 9]; tr = []
    for y in f: tr = tr[:-1] + [(tr[-1][0], y)] if tr and y - tr[-1][1] <= 2 else tr + [(y, y)]
    for a, b in tr:
        a, b = a - 5, b + 6; k = (np.arange(a, b) - a + 1)[:, None, None] / (b - a + 1); q = g[a:b].copy(); r = g[a - 1] * (1 - k) + g[b] * k; igual = np.abs(g[a - 1] - g[b]).mean(-1) < 26; raya = np.maximum(np.clip(((r - q) @ np.ones(3) / 3 - 2) / 6, 0, 1) * (((r - q) @ np.ones(3) / 3) < 70), igual[None] * ((r - q).mean(-1) < 60)); g[a:b] = q * (1 - raya[..., None]) + r * raya[..., None]
    print("GUÍAS borradas en las filas", tr); return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))


def una(a):
    import papel as L; n, v = a; H = getattr(L, n.upper()); c = H.caja[v]; im = Image.open(H.archivo).convert("RGB"); im = sin_guias(im) if n == "cabeza" else im; esc = {"vestido": 3, "escena": 3}.get(n, 1); r = {"cuerpo": 6, "cabeza": 7, "pelo": 7, "vestido": 8, "escena": 11}[n]; g = recorte(im, c, esc)
    if n == "escena": de = np.ones(g.shape[:2], bool)
    elif n == "pelo": de = np.asarray(Image.open(H.archivo).getchannel("A").crop(c)) > 128; de = mayor(disco(disco(de.astype(float), 3, np.minimum), 3) > .5, 4000)   # la hoja trae su recorte en el canal alfa
    else: de = mayor(silueta(g, np.array([.961, .945, .900]) if n != "vestido" else np.array([.945, .933, .905]), r=3 if esc == 1 else 5), 1500 * esc * esc)
    guarda(n, v, g, de, r, esc)


def main():
    import papel as L; que = sys.argv[1:] or ["cuerpo", "vestido", "escena", "cabeza", "pelo"]
    with Pool(6) as p: p.map(una, [(n, v) for n in que for v in getattr(L, n.upper()).caja], 1)


if __name__ == "__main__": main()
