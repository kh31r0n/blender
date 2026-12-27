"""El rostro, las orejas y las manos de los niños de todos los cuentos, con las proporciones medidas en las ilustraciones que dejó el usuario (2026-12-23).

Coordenadas: las del niño de «Amigos gigantes» (cuerpo de 65, barbilla en y = 65,4 y coronilla en 97). mayores.py las lleva a una cabeza más estrecha.
"""
import math
from trazo import *
import trazo


def O(x, y, rx, ry, c, m=None, g=0, n=0): return trazo.O(x, y, rx, ry, c, m, g, max(n, 10 if max(rx, ry) < 1.6 else 18 if max(rx, ry) < 5 else 22 if max(rx, ry) < 12 else 36))   # un animal gigante enseña las esquinas


# ---------- Mano ----------
def mano(tipo="suelta"):
    """Colgada de la muñeca, con el pulgar hacia delante: suelta, abierta (saluda u ofrece) o puño (agarra)."""
    dedo = lambda a, b, w: tubo([b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - .1), a], [w * .92, w, w * 1.05], "piel", tapa=True)
    if tipo == "abierta": q = [dedo((-1.4, -2.4), (-2.9, -5.6), 1.7), dedo((-.5, -2.8), (-1.2, -6.7), 1.75), dedo((.6, -2.8), (.7, -6.6), 1.75), dedo((1.4, -2.4), (2.4, -5.6), 1.6), dedo((1.2, -.6), (3.9, -2.9), 1.8), F([(-1.9, 1.6), (-2.5, -.8), (-2.4, -2.9), (-.9, -3.7), (.9, -3.7), (2.2, -2.8), (2.4, -.8), (1.9, 1.6)], "piel")]
    elif tipo == "puno": q = [F([(-1.9, 1.6), (-2.7, -.6), (-2.9, -2.8), (-2.2, -4.6), (0, -5.2), (2.2, -4.6), (2.9, -2.8), (2.6, -.6), (1.9, 1.6)], "piel"), *[T([(a, -2.6), (a * 1.05, -4.9)], "piel", .34, 1) for a in (-1.3, 0, 1.2)], F([(1.0, -.6), (2.6, -1.0), (3.3, -2.3), (2.7, -3.5), (1.2, -3.3), (.5, -2.1)], "piel")]
    else: q = [F([(-1.9, 1.6), (-2.5, -.8), (-2.7, -3.0), (-2.1, -5.1), (-.8, -6.1), (.6, -5.9), (1.6, -4.7), (2.0, -2.4), (1.9, 1.6)], "piel"), T([(-1.0, -3.4), (-.9, -5.8)], "piel", .32, 1), T([(.3, -3.3), (.5, -5.6)], "piel", .32, 1), F([(.8, -.2), (2.2, -.9), (3.1, -2.5), (3.0, -4.0), (2.2, -4.3), (1.5, -3.1), (.7, -2.1)], "piel")]
    return q


# ---------- Cabeza ----------
CABEZA = [(-12.6, 84), (-9.4, 92), (-1, 97), (9, 95.6), (14.8, 89.6), (15.9, 84.2), (15.5, 80.4), (16.5, 76.0), (15.9, 71.8), (13.0, 68.2), (8.6, 66.1), (3.6, 65.4), (-2.2, 66.2), (-7.8, 68.6), (-11.8, 72.8), (-13.2, 78)]
CARA_BASE = [F(CABEZA, "piel"), O(-5.4, 72.2, 4.4, 3.1, "Coral", "rubor", -6), O(13.1, 72.6, 2.4, 2.9, "Coral", "rubor", 6), O(6.3, 74.7, 1.7, 1.3, "Coral", "rubor"), T([(5.3, 74.0), (5.9, 73.55), (6.6, 73.5), (7.3, 73.95)], "piel", .6, 0, .5, .5, 12)]   # con mofletes y nariz
OREJA = [F([(-10.4, 78.4), (-12.4, 80.0), (-15.2, 79.8), (-17.0, 77.4), (-16.8, 74.2), (-14.8, 71.6), (-12.2, 70.8), (-10.6, 72.6)], "piel"), O(-13.6, 75.2, 2.0, 2.8, "Coral", "rubor", 12), T([(-12.0, 77.6), (-13.9, 77.9), (-15.0, 76.2), (-14.4, 74.2), (-13.0, 73.9)], "piel", .6, 0, .4, .3, 12)]


# ---------- Cara ----------
LINEA = dict(c="Caoba", m=0, n=12)   # párpados y boca van en castaño muy oscuro: el negro endurece la cara
def ojo(e, cx, cy, k, chica):
    """El iris, grande y oscuro, llena el ojo de párpado a párpado y mira hacia delante; el blanco solo asoma detrás. El párpado de arriba es la línea fuerte. |k| estrecha el del lado lejano; con k negativo, las pestañas (solo las niñas) salen hacia el otro lado."""
    s, k = (1 if k > 0 else -1), abs(k); X = lambda ps: [(cx + x * k * s, cy + y) for x, y in ps]
    if e == "cerrado": return [T(X([(-3.3, .6), (-1.9, -.8), (.1, -1.3), (2.1, -.8), (3.3, .5)]), w=.85, ini=.35, fin=.35, **LINEA)] + ([T(X([(-2.9, -.1), (-4.2, -.9)]), w=.45, ini=.8, fin=0, **LINEA), T(X([(-1.9, -.9), (-2.7, -2.0)]), w=.4, ini=.8, fin=0, **LINEA)] if chica else [])
    if e == "risa": return [T(X([(-3.3, -1.1), (-2.0, 1.0), (0, 1.8), (2.0, 1.0), (3.3, -1.0)]), w=.95, ini=.35, fin=.35, **LINEA)] + ([T(X([(-3.1, -.3), (-4.3, .3)]), w=.45, ini=.8, fin=0, **LINEA)] if chica else [])
    a, r = {"normal": (1, 1), "abierto": (1.05, .97), "triste": (.92, .97), "firme": (.94, .97)}[e]; bl = O(cx, cy, 3.25 * k, 3.7 * a, "Flor crema", 3, 0, 36); R = (2.62 * k * r, 3.42 * r); ix, iy = cx + .52 * k, cy + (3.7 * a - R[1]) * -.25
    q = [bl, recorta(O(ix, iy, *R, "Caoba", 0, 0, 36), bl), recorta(O(ix, iy - R[1] * .50, R[0] * .74, R[1] * .40, "Barro viejo", 1, 0, 24), bl), O(ix - .80 * k, iy + 1.25 * r, .95 * k, 1.05, "Flor blanca", 3, 0, 20), O(ix + 1.0 * k, iy - 1.2 * r, .42 * k, .46, "Flor blanca", 3, 0, 12)]
    if e == "triste": q.append(recorta(F(X([(-5, 6), (5, 6), (4.4, 3.3), (0, 2.8), (-4.4, 1.0)]), "piel", 1), bl))
    if e == "firme": q.append(recorta(F(X([(-5, 6), (5, 6), (4.4, 1.0), (0, 2.6), (-4.4, 3.2)]), "piel", 1), bl))
    q.append(T(X([(-3.7, .2), (-3.0, 2.3 * a), (-1.4, 3.6 * a), (.3, 3.95 * a), (2.1, 3.3 * a), (3.4, 1.5)] if e not in ("triste", "firme") else [(-3.6, .1), (-2.6, 1.7), (0, 2.9), (2.5, 3.3), (3.4, 2.2)] if e == "triste" else [(-3.7, 1.0), (-2.6, 3.0), (0, 2.8), (2.4, 1.7), (3.4, .5)]), w=1.15, ini=.55, fin=.2, **LINEA))
    return q + ([T(X([(-3.3, 1.2), (-4.9, 1.9)]), w=.62, ini=.9, fin=0, **LINEA), T(X([(-2.6, 2.7 * a), (-3.9, 3.7 * a)]), w=.55, ini=.9, fin=0, **LINEA)] if chica and e != "triste" else [])
def ojos(e, chica): return ojo(e, -.6, 78.4, 1.0, chica) + ojo(e, 11.2, 78.5, -.86, chica)
def cejas(e): a, b = {"normal": (0, 0), "alta": (.9, 1.0), "triste": (-.9, 1.5), "firme": (.4, -1.2)}[e]; return [T([(-4.0, 84.3 + a), (-2.2, 85.5 + a), (-.2, 85.8 + (a + b) / 2), (1.9, 85.2 + b)], "pelo", 1.15, 1, .2, .5, 12), T([(9.0, 85.2 + b), (10.7, 85.7 + (a + b) / 2), (12.3, 85.4 + a), (13.7, 84.4 + a)], "pelo", 1.05, 1, .5, .2, 12)]
def boca(e): return {"sonrisa": [T([(2.3, 71.1), (3.9, 69.5), (6.0, 68.9), (8.1, 69.5), (9.5, 71.0)], w=.62, ini=.3, fin=.3, **LINEA)],
                         "risa": [F([(1.6, 71.6), (5.9, 71.0), (10.2, 71.6), (9.6, 69.0), (7.8, 67.4), (5.8, 67.0), (3.8, 67.5), (2.2, 69.1)], "Granate", 0), recorta(O(5.9, 67.4, 2.5, 1.5, "Coral", 2), F([(1.6, 71.6), (10.2, 71.6), (9.6, 69.0), (7.8, 67.4), (5.8, 67.0), (3.8, 67.5), (2.2, 69.1)], "Granate")), F([(2.2, 71.3), (5.9, 70.8), (9.6, 71.3), (9.0, 70.1), (5.9, 69.7), (2.8, 70.1)], "Flor blanca", 3), T([(1.2, 71.9), (5.9, 71.0), (10.6, 71.9)], w=.5, ini=.4, fin=.4, **LINEA)],
                         "triste": [T([(3.8, 69.1), (5.2, 70.1), (7.0, 70.1), (8.4, 69.1)], w=.6, ini=.3, fin=.3, **LINEA)], "habla": [F([(3.1, 70.9), (5.9, 71.3), (8.8, 70.9), (8.2, 69.0), (6.0, 67.8), (3.8, 69.0)], "Granate", 0), F([(3.8, 70.8), (5.9, 71.1), (8.1, 70.8), (7.5, 70.0), (4.4, 70.0)], "Flor blanca", 3), O(6.0, 68.6, 1.4, .6, "Coral", 2)],
                         "firme": [T([(3.4, 69.9), (5.6, 70.2), (8.2, 69.5)], w=.62, ini=.35, fin=.35, **LINEA)], "o": [O(6.0, 69.6, 1.55, 1.85, "Granate", 0), O(6.0, 68.7, .9, .6, "Coral", 2)], "chica": [T([(4.4, 70.1), (6.0, 69.4), (7.6, 70.1)], w=.55, ini=.35, fin=.35, **LINEA)]}[e]
EXPRESIONES = {"normal": ("normal", "normal", "sonrisa"), "feliz": ("risa", "alta", "risa"), "triste": ("triste", "triste", "triste"), "habla": ("normal", "normal", "habla"), "sorpresa": ("abierto", "alta", "o"), "tierna": ("cerrado", "normal", "sonrisa"), "dormida": ("cerrado", "normal", "chica")}
def cara(e, chica=True): o, c, b = EXPRESIONES[e]; return {"ojos": ojos(o, chica), "cabeza": cejas(c), "boca": boca(b)}   # las cejas van en la cabeza: en una capa aparte dejarían su sombra en la frente
