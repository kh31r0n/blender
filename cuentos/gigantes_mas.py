"""Los cinco amigos gigantes, los tres animales pequeños y los objetos del mundo «Amigos gigantes». Lo importa gigantes.py.

Un amigo tiene varios cuerpos con su esqueleto y una cabeza común. «asiento» es el punto donde se sienta el niño cuando lo monta.
Las poses que se pueden montar (quieto y camina) suben y bajan igual que la pose «monta» del niño: raiz ya=1.2, n=1.
"""
import math
from trazo import *
from mayores import tubo, junta
from gigantes import *

CARAS = {"normal": ("abierto", "calma"), "feliz": ("risa", "risa"), "triste": ("triste", "triste"), "sonido": ("cerrado", "suena"), "dormida": ("cerrado", "calma"), "curiosa": ("grande", "o")}


def sube(qs, dx, dy, k=1.0): return grupo(qs, dx=dx, dy=dy, kx=k, ky=k)
def jardin(x, y, k=1.0, s=1, hojas="Selva hoja", flores=("Flor blanca", "Rosa nenúfar"), n=9, ancho=16):
    """Un poco de jardín que ha crecido encima del animal."""
    r = random.Random(s); q = [O(x, y - 1 * k, ancho * .8 * k, 3.6 * k, "Selva tierna", None, 0, 14)]
    for i in range(n):
        u = (i + .5) / n * 2 - 1; g = 90 - u * 86 + r.uniform(-9, 9); a = math.radians(g); L = r.uniform(12, 19) * k * (1 - .25 * abs(u)); bx, by = x + u * ancho * .7 * k, y; ex, ey = bx + math.cos(a) * L, by + math.sin(a) * L; nx, ny = -math.sin(a) * L * .26, math.cos(a) * L * .26; mx, my = (bx + ex) / 2, (by + ey) / 2; c = (hojas, "Selva tierna", "Selva jade")[i % 3]
        q += [F([(bx, by), (mx + nx, my + ny), (ex, ey, 1), (mx - nx, my - ny)], c), T([(bx, by), (mx, my), (ex, ey)], c, .8 * k, 3, .5, .1, 3)]
    for i, c in enumerate(flores * 2): fx, fy = x + (i - 1.4) * ancho * .42 * k, y + (5 + 5 * (i % 2)) * k; q += flor(fx, fy, 2.5 * k, c)
    return q


# ---------- Ojos y bocas de animal ----------
def ojo_a(e, x, y, r, c="tinta", blanco=False):
    if e == "cerrado": return [T([(x - r * 1.3, y + r * .2), (x - r * .5, y - r * .6), (x + r * .5, y - r * .6), (x + r * 1.3, y + r * .2)], w=r * .42, ini=.5, fin=.5)]
    if e == "risa": return [T([(x - r * 1.3, y - r * .5), (x - r * .5, y + r * .5), (x + r * .5, y + r * .5), (x + r * 1.3, y - r * .5)], w=r * .46, ini=.5, fin=.5)]
    k = 1.22 if e == "grande" else 1.0; q = []
    if blanco: q.append(O(x, y, r * 1.34, r * 1.44, "Flor blanca", 3, 0, 18))
    q += [O(x, y - (r * .15 if e == "triste" else 0), r * k, r * 1.14 * k, "tinta", 0, 0, 18), O(x, y - r * .45, r * .62 * k, r * .42 * k, c if c != "tinta" else "Caoba", 1, 0, 12), O(x + r * .34, y + r * .42, r * .36, r * .40, "Flor blanca", 3, 0, 10), O(x - r * .34, y - r * .30, r * .16, r * .17, "Flor blanca", 3, 0, 7)]
    if e == "triste": q.append(T([(x - r * 1.4, y + r * (1.0 if x < 0 else 1.7)), (x, y + r * 1.55), (x + r * 1.4, y + r * (1.7 if x < 0 else 1.0))], w=r * .3))
    return q
def boca_a(e, y, w, k=1.0, lengua="Coral"):
    """Boca de animal de frente, con el centro bajo el hocico en (0, y)."""
    if e == "calma": return [T([(0, y + 4 * k), (0, y)], w=1.1 * k, ini=1, fin=1), T([(-w, y + 1 * k), (-w * .5, y - 2.4 * k), (0, y), (w * .5, y - 2.4 * k), (w, y + 1 * k)], w=1.2 * k, ini=.4, fin=.4)]
    if e == "triste": return [T([(0, y + 4 * k), (0, y)], w=1.1 * k, ini=1, fin=1), T([(-w * .8, y - 4 * k), (-w * .3, y - 1.4 * k), (w * .3, y - 1.4 * k), (w * .8, y - 4 * k)], w=1.2 * k, ini=.4, fin=.4)]
    if e == "o": return [T([(0, y + 4 * k), (0, y)], w=1.1 * k, ini=1, fin=1), O(0, y - 3.2 * k, w * .32, 3.4 * k, "Granate", 0)]
    h = (10 if e == "suena" else 8) * k; W = w * (.72 if e == "suena" else 1); return [T([(0, y + 4 * k), (0, y)], w=1.1 * k, ini=1, fin=1), F([(-W, y + .6 * k), (-W * .5, y - 1.4 * k), (0, y), (W * .5, y - 1.4 * k), (W, y + .6 * k), (W * .72, y - h * .7), (0, y - h * 1.15), (-W * .72, y - h * .7)], "Granate", 0), O(0, y - h * .78, W * .46, h * .26, lengua, 2, 0, 12)]
def nariz(y, w, h, c="tinta"): return [F([(-w, y + h * .55), (0, y + h), (w, y + h * .55), (w * .62, y - h * .35), (0, y - h), (-w * .62, y - h * .35)], c, 0), O(-w * .30, y + h * .46, w * .34, h * .22, "Niebla", 3, 12, 8)]
def mofletes(x, y, r): return [O(-x, y, r, r * .66, "Coral", "rubor", 0, 16), O(x, y, r, r * .66, "Coral", "rubor", 0, 16)]
def cara_a(o, b): return {"ojos": o, "boca": b}


# ---------- Cabezas (de frente, centradas en (0, 0)) ----------
def cab_oso():
    c = "Pardo oso"; h = F([(-28, 30), (0, 36), (28, 30), (45, 13), (50, -7), (41, -26), (21, -37), (0, -39), (-21, -37), (-41, -26), (-50, -7), (-45, 13)], c); q = [h, *pelaje(h["p"], 46, c, lambda x, y: math.degrees(math.atan2(y + 12, x or .1)), 7, .95, (0, 0, 3, 1), 11), *[O(s * 18, 15.6, 4.8, 3.8, c, 3, s * -16, 12) for s in (-1, 1)], F([(-20, -8), (-10, 0), (0, 2), (10, 0), (20, -8), (21, -21), (12, -31), (0, -33), (-12, -31), (-21, -21)], "Crema casa"), *mofletes(33, -12, 8.4), *nariz(-6.4, 9.4, 6.6)]
    oreja = lambda s: [O(s * 36, 29, 15, 15, c, None, 0, 20), O(s * 35, 27, 8.6, 8.6, "Barro viejo", 1, 0, 14), *[T([(s * 36 + a, 38 + b), (s * 36 + a * 1.4, 43 + b)], c, .9, 3) for a, b in ((-5, 0), (0, 1), (5, 0))]]
    return dict(cabeza=q, orejaI=oreja(-1), orejaD=oreja(1), jardin=jardin(-4, 32, 1.4, 3, n=13), ojos=lambda e: ojo_a(e, -18, 4, 5.8) + ojo_a(e, 18, 4, 5.8), boca=lambda e: boca_a(e, -17, 9.5, 1.15), orejas=((-32, 20), (32, 20)), yo=4, yb=-18)
def cab_zorro():
    c = "Zorro"; h = F([(-13, 30), (0, 33), (13, 30), (29, 21), (38, 7), (49, -7, 1), (33, -14), (18, -25), (0, -33), (-18, -25), (-33, -14), (-49, -7, 1), (-38, 7), (-29, 21)], c); q = [h, *pelaje(h["p"], 34, c, lambda x, y: math.degrees(math.atan2(y - 4, x or .1)), 6, .9, (0, 3, 1), 12), F([(-49, -7, 1), (-32, -2), (-17, 1), (-7, -7), (0, -9), (7, -7), (17, 1), (32, -2), (49, -7, 1), (33, -14.6), (18, -25.6), (0, -33.6), (-18, -25.6), (-33, -14.6)], "Flor crema"), *[T([(s * a, b), (s * (a + 5), b - 2.4)], "Flor crema", .8, 0) for s in (-1, 1) for a, b in ((26, -7), (31, -8), (21, -13))], *mofletes(27, -8, 7), *nariz(-14, 6.2, 4.6)]
    oreja = lambda s: [F([(s * 7, 27), (s * 16, 42), (s * 35, 58, 1), (s * 39, 36), (s * 35, 16)], c), F([(s * 15, 30), (s * 21, 42), (s * 33, 51, 1), (s * 34, 34), (s * 30, 22)], "Caoba", 1), F([(s * 16, 28), (s * 20, 38), (s * 25, 30), (s * 28, 36), (s * 30, 24), (s * 24, 20)], "Flor crema", 2)]
    return dict(cabeza=q, orejaI=oreja(-1), orejaD=oreja(1), jardin=jardin(0, 29, 1.0, 5, "Arce naranja", ("Flor de guayacán", "Flor crema"), 9, 13), ojos=lambda e: ojo_a(e, -17, 5, 5.6) + ojo_a(e, 17, 5, 5.6), boca=lambda e: boca_a(e, -22, 7, .9), orejas=((-24, 20), (24, 20)), yo=5, yb=-22)
def cab_gato():
    c = "Gris luna"; h = F([(-22, 27), (0, 30), (22, 27), (38, 14), (43, -4), (36, -20), (18, -29), (0, -31), (-18, -29), (-36, -20), (-43, -4), (-38, 14)], c); ray = [T(l, c, 3.4, 0, .5, .1) for l in ([(0, 29), (0, 21), (0, 15)], [(-10, 28.6), (-8.6, 21), (-7.6, 17)], [(10, 28.6), (8.6, 21), (7.6, 17)], [(-41, 5), (-34, 4), (-29, 5)], [(41, 5), (34, 4), (29, 5)], [(-42.4, -4), (-35, -4.6), (-30, -3)], [(42.4, -4), (35, -4.6), (30, -3)])]
    q = [h, *ray, *pelaje(h["p"], 30, c, lambda x, y: math.degrees(math.atan2(y + 4, x or .1)), 6, .85, (0, 3, 1), 13), F([(-15, -6), (-6, -3), (0, -5), (6, -3), (15, -6), (18, -16), (10, -26), (0, -28.6), (-10, -26), (-18, -16)], "Flor crema"), *mofletes(29, -9, 7), F([(-4.4, -5.6), (0, -4.4), (4.4, -5.6), (0, -10.4)], "Rosa nenúfar", 1), *[T([(s * 15, -13 - i * 4), (s * 32, -11 - i * 6), (s * 47, -13 - i * 8)], "Flor blanca", .8, 3, .8, .1) for s in (-1, 1) for i in range(2)]]
    oreja = lambda s: [F([(s * 6, 25), (s * 18, 38), (s * 34, 47, 1), (s * 39, 28), (s * 36, 12)], c), F([(s * 15, 27), (s * 21, 35), (s * 31.6, 40.6, 1), (s * 33.6, 28), (s * 30, 19)], "Rosa nenúfar", 1)]
    return dict(cabeza=q, orejaI=oreja(-1), orejaD=oreja(1), jardin=jardin(1, 26, 1.0, 7, "Trigo tierno", ("Flor de jacaranda", "Flor de guayacán"), 9, 12), ojos=lambda e: ojo_a(e, -18, 3, 6.0, "Follaje lima") + ojo_a(e, 18, 3, 6.0, "Follaje lima"), boca=lambda e: boca_a(e, -14, 7.4, .95), orejas=((-26, 18), (26, 18)), yo=3, yb=-16)


# ---------- Cuerpos de cuatro patas ----------
SENTADO = [{"n": "cola", "h": "cola"}, {"n": "traseraD", "h": "traseraD"}, {"n": "traseraI", "h": "traseraI"}, {"n": "torso", "h": "cuerpo"}, {"n": "brazoD", "h": "brazoD"}, {"n": "brazoI", "h": "brazoI"}, {"n": "orejaD", "h": "orejaD"}, {"n": "orejaI", "h": "orejaI"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "jardin", "h": "cabeza"}]
DE_PIE = [{"n": "cola", "h": "cola"}, {"n": "brazoD", "h": "pataD"}, {"n": "traseraD", "h": "traseraD"}, {"n": "traseraI", "h": "traseraI"}, {"n": "torso", "h": "cuerpo"}, {"n": "brazoI", "h": "pataI"}, *SENTADO[6:]]
DORMIDO = [{"n": "torso", "h": "cuerpo"}, {"n": "traseraI", "h": "traseraI"}, *SENTADO[6:], {"n": "brazoI", "h": "brazoI"}, {"n": "cola", "h": "cola"}]


def con_cabeza(H, x, y, k, piezas, capas_, huesos, asiento=None, sin=()):
    """Une un cuerpo con la cabeza H puesta en (x, y) a tamaño k."""
    p = {**piezas, **{n: sube(H[n], x, y, k) for n in ("cabeza", "orejaI", "orejaD", "jardin") if n not in sin}}; o = H["orejas"]; h = {"raiz": (0, 0), "cuerpo": (0, 8), "cabeza": (x, y - 26 * k), "ojos": (x, y + H["yo"] * k), "boca": (x, y + H["yb"] * k), "orejaI": (x + o[0][0] * k, y + o[0][1] * k), "orejaD": (x + o[1][0] * k, y + o[1][1] * k), **huesos}
    q = dict(huesos=h, capas=capas_, piezas=p, caras={e: cara_a(sube(H["ojos"](a), x, y, k), sube(H["boca"](b), x, y, k)) for e, (a, b) in CARAS.items()})
    if asiento: q["asiento"] = list(asiento)
    return q
def dedos(x, y, c, n=3, d=5.4, w=1.2): return [T([(x + (i - (n - 1) / 2) * d, y + 4.6), (x + (i - (n - 1) / 2) * d, y)], c, w, 0, .6, .4) for i in range(n)]
def garras(x, y, c="Caoba", n=3, d=5.6): return [F([(x + (i - (n - 1) / 2) * d - 1.7, y + 2), (x + (i - (n - 1) / 2) * d + 1.7, y + 2), (x + (i - (n - 1) / 2) * d, y - 2.4, 1)], c, 0) for i in range(n)]
baja = lambda x, y: -90


def oso():
    H = cab_oso(); c = "Pardo oso"; t = F([(-32, 122), (-52, 100), (-65, 68), (-68, 34), (-56, 10), (-24, 0), (24, 0), (56, 10), (68, 34), (65, 68), (52, 100), (32, 122), (0, 128)], c); b = F([(-34, 88), (-46, 60), (-45, 30), (-26, 12), (0, 8), (26, 12), (45, 30), (46, 60), (34, 88), (0, 100)], "Crema casa")
    pie = lambda s: [O(s * 47, 17, 24, 21, c, None, 0, 22), O(s * 48, 15, 17, 16, "Barro viejo", 1, 0, 18), O(s * 48, 11, 8.6, 6.6, "Crema casa", 1, 0, 14), *[O(s * 48 + a, 23 + d, 3.4, 3.6, "Crema casa", 1, 0, 10) for a, d in ((-9.6, -2), (0, 2), (9.6, -2))]]
    br = lambda s: F([(s * 38, 118), (s * 56, 108), (s * 70, 88), (s * 73, 66), (s * 64, 48), (s * 48, 37), (s * 32, 34), (s * 25, 43), (s * 29, 55), (s * 41, 62), (s * 44, 78), (s * 36, 96)], c)
    brazo = lambda s: [br(s), *pelaje(br(s)["p"], 13, c, -84, 8, 1.1, (0, 3), 21 + s), *[T([(s * 31 + s * a * .9, 45 - a * .5), (s * 27 + s * a, 38 - a * .3)], c, 1.4, 0) for a in (-2, 4, 10)]]
    sen = con_cabeza(H, 0, 154, 1.0, {"traseraI": pie(-1), "traseraD": pie(1), "torso": [t, *pelaje(t["p"], 60, c, baja, 9, 1.15, (0, 0, 3, 1), 14), b, *pelaje(b["p"], 26, "Crema casa", baja, 8, 1.0, (0, 1), 15)], "brazoI": brazo(-1), "brazoD": brazo(1)}, SENTADO, {"cabeza": (0, 122), "brazoI": (-46, 106), "brazoD": (46, 106), "traseraI": (-47, 6), "traseraD": (47, 6)})
    t = F([(-84, 78), (-82, 108), (-62, 130), (-24, 137), (14, 134), (44, 128), (62, 104), (62, 76), (48, 54), (18, 46), (-24, 46), (-62, 52)], c)
    pata = lambda x, w, cc, s: [F([(x - w * .30, 92), (x + w * .22, 94), (x + w * .56, 78), (x + w * .44, 48), (x + w * .38, 24), (x + w * .40, 6), (x - w * .40, 6), (x - w * .40, 24), (x - w * .46, 48), (x - w * .58, 76)], cc), F([(x - w * .44, 13), (x + w * .40, 14), (x + w * .66, 8), (x + w * .66, 1), (x - w * .46, 0)], cc), *[T([(x + w * (.18 + .18 * i), 7), (x + w * (.20 + .18 * i), 1)], cc, 1.3, 0) for i in range(3)], *pelaje(tubo([(x, 74), (x, 16)], [w * .7, w * .6], cc)["p"], 8, cc, -90, 9, 1.1, (0, 3), 30 + s)]
    pie_ = con_cabeza(H, 74, 122, .94, {"cola": [O(-85, 106, 9, 8, c)], "torso": [t, *pelaje(t["p"], 80, c, lambda x, y: -90 - x * .5, 9, 1.15, (0, 0, 3, 1), 16), T([(-42, 120), (-22, 128), (4, 128)], c, 3.4, 3, .1, .1), *[O(x, y, 5, 2.6, "Musgo", 2, g, 10) for x, y, g in ((-58, 127, 32), (-40, 133, 14))]], "traseraI": pata(-58, 40, c, 0), "traseraD": pata(-34, 34, "Pardo oso-", 1), "brazoI": pata(34, 36, c, 2), "brazoD": pata(56, 32, "Pardo oso-", 3)}, DE_PIE, {"cabeza": (58, 112), "cola": (-80, 104), "pataI": (34, 82), "pataD": (56, 82), "traseraI": (-58, 82), "traseraD": (-34, 82)}, (-12, 133))
    t = F([(-78, 0), (-88, 26), (-72, 70), (-36, 100), (12, 108), (56, 96), (86, 62), (94, 26), (82, 0)], c)
    dor = con_cabeza(H, -34, 45, 1.0, {"torso": [t, *pelaje(t["p"], 90, c, lambda x, y: math.degrees(math.atan2(y - 10, x)) - 90, 9, 1.15, (0, 0, 3, 1), 17)], "traseraI": [F([(30, 0), (26, 26), (42, 46), (66, 48), (84, 34), (86, 10), (78, 0)], c), T([(28, 14), (32, 36), (50, 47), (68, 46)], c, 1.6, 0), O(44, 6, 20, 9, c), *dedos(34, 3, c, 3, 6, 1.4)], "brazoI": [O(-78, 9, 24, 13, c), O(4, 8, 22, 11, c), *dedos(-88, 4, c, 3, 6, 1.4), *dedos(-4, 3, c, 3, 6, 1.4)]}, DORMIDO, {"cabeza": (-34, 12), "brazoI": (-40, 4), "traseraI": (60, 0)})
    return sen, pie_, dor


def calcetin(x, w, y, c):
    """La mancha de la pata, con el borde de arriba en picos."""
    h = w / 2; return F([(x - h * .92, 6), (x - h, y - 7), (x - h * 1.02, y - 2, 1), (x - h * .5, y - 6), (x - h * .1, y + 3, 1), (x + h * .4, y - 5), (x + h * 1.02, y, 1), (x + h, y - 8), (x + h * .92, 6)], c)
def cuadrupedo(H, c, vientre, sen_cola, pie_cola, dor_cola, calceta=None, rayas_=False, kc=1.0):
    """Zorro y gato: el mismo cuerpo ágil con otra cola, otras patas y otra cabeza."""
    ray = (lambda L: [T(l, c, 4.2, 0, .3, .1) for l in L]) if rayas_ else (lambda L: []); cc = calceta or c
    t = F([(-18, 112), (-32, 88), (-44, 52), (-46, 20), (-34, 2), (0, 0), (34, 2), (46, 20), (44, 52), (32, 88), (18, 112), (0, 116)], c); b = F([(-17, 106), (-24, 84), (-19, 66), (-10, 56, 1), (-6, 62), (0, 50, 1), (6, 62), (10, 56, 1), (19, 66), (24, 84), (17, 106)], vientre)
    muslo = lambda s: [F([(s * 14, 2), (s * 18, 26), (s * 32, 42), (s * 48, 38), (s * 54, 18), (s * 46, 2)], c), T([(s * 18, 12), (s * 22, 30), (s * 34, 40)], c, 1.3, 0), O(s * 30, 5, 17, 6.4, cc), *dedos(s * 24, 2, cc, 3, 5, 1.1)]
    brazo = lambda s: [tubo([(s * 13, 70), (s * 12, 40), (s * 11, 8)], [22, 16, 13], c, tapa=True), calcetin(s * 11.6, 15.2, 34, cc), O(s * 11.6, 5, 10.4, 6.2, cc), *dedos(s * 11.6, 2, cc, 3, 4.6, 1.1)]
    sen = con_cabeza(H, 0, 138, kc, {"cola": sen_cola, "traseraI": muslo(-1), "traseraD": muslo(1), "torso": [t, *ray([[(-43, 60), (-34, 62), (-27, 58)], [(-45, 46), (-36, 48), (-29, 45)], [(43, 60), (34, 62), (27, 58)], [(45, 46), (36, 48), (29, 45)]]), *pelaje(t["p"], 38, c, baja, 8, 1.0, (0, 3, 1), 18), b, *pelaje(b["p"], 16, vientre, baja, 7, .9, (0, 1), 19)], "brazoI": brazo(-1), "brazoD": brazo(1)}, SENTADO, {"cabeza": (0, 110), "brazoI": (-13, 68), "brazoD": (13, 68), "traseraI": (-34, 4), "traseraD": (34, 4), "cola": (34, 10)})
    t = F([(-71, 88), (-66, 103), (-48, 112), (-20, 110), (8, 108.6), (34, 112), (55, 106), (65, 91), (62, 74), (49, 61), (32, 58), (12, 65), (-12, 72), (-34, 72), (-54, 68), (-67, 76)], c)   # pecho hondo y vientre recogido
    pie = lambda x, w, z: [F([(x - w * .52, 12), (x + w * .46, 13), (x + w * 1.02, 8), (x + w * 1.0, 0), (x - w * .54, 0)], z), *[T([(x + w * (.30 + .30 * i), 6.4), (x + w * (.33 + .30 * i), 1)], z, 1.0, 0) for i in range(2)]]
    delantera = lambda x, k, a, z: [tubo([(x, 85), (x + 1.4, 62), (x - .8, 38), (x, 9)], [30 * k, 21 * k, 14.4 * k, 14 * k], a, tapa=True), calcetin(x - .4, 15.6 * k, 34, z), *pie(x, 14 * k, z)]
    def trasera(x, k, a, z):   # muslo lleno, rodilla hacia delante y corvejón hacia atrás
        P = [(-20, 82), (-14, 98), (0, 104), (14, 97), (21, 82), (17, 64), (8, 50), (5.6, 36), (7, 22), (7, 9), (-7, 9), (-7.4, 22), (-13, 35), (-12, 47), (-18, 62)]
        return [F([(x + u * k, y) for u, y in P], a), T([(x + 17 * k, 90), (x + 18.4 * k, 74), (x + 9 * k, 55)], a, 1.3, 0), calcetin(x - .3, 15.6 * k, 27, z), *pie(x, 14 * k, z)]
    pie_ = con_cabeza(H, 72, 122, .92 * kc, {"cola": pie_cola, "torso": [t, *ray([[(x, 111), (x + 2, 98), (x + 1, 86)] for x in (-50, -36, -22, -8, 6)]), *pelaje(t["p"], 46, c, lambda x, y: 184, 8, 1.0, (0, 3, 1), 20), F([(48, 106), (62, 98), (64, 84), (56, 70), (46, 62), (44, 76), (40, 92)], vientre), *pelaje([[46, 102], [62, 96], [62, 82], [52, 68], [44, 80]], 8, vientre, -80, 6, .9, (0, 1), 22)], "traseraI": trasera(-51, 1.0, c, cc), "traseraD": trasera(-26, .92, c + "-", cc), "brazoI": delantera(32, 1.0, c, cc), "brazoD": delantera(51, .9, c + "-", cc)}, DE_PIE, {"cabeza": (56, 106), "cola": (-68, 96), "pataI": (32, 84), "pataD": (51, 84), "traseraI": (-51, 86), "traseraD": (-26, 86)}, (-10, 109))
    t = F([(-62, 0), (-74, 22), (-60, 56), (-28, 76), (12, 80), (48, 68), (72, 42), (76, 14), (66, 0)], c)
    dor = con_cabeza(H, -36, 33, .96 * kc, {"torso": [t, *ray([[(x, 78 - abs(x - 8) * .22), (x + 3, 64), (x + 1, 52)] for x in (-14, 2, 18, 34)]), *pelaje(t["p"], 54, c, lambda x, y: math.degrees(math.atan2(y - 6, x)) - 90, 8, 1.0, (0, 3, 1), 23)], "traseraI": [F([(20, 0), (18, 22), (32, 40), (54, 42), (70, 26), (70, 6), (62, 0)], c), T([(20, 12), (24, 32), (40, 41)], c, 1.4, 0)], "brazoI": [O(-66, 6, 17, 7, cc), O(-4, 6, 16, 7, cc), *dedos(-74, 3, cc, 3, 4.8, 1.1), *dedos(-12, 3, cc, 3, 4.8, 1.1)], "cola": dor_cola}, DORMIDO, {"cabeza": (-36, 8), "brazoI": (-36, 4), "traseraI": (50, 0), "cola": (66, 8)})
    return sen, pie_, dor


def zorro():
    c, v = "Zorro", "Flor crema"
    def cola(e, a, punta, n, g, s): b = tubo(e, a, c); return [b, *pelaje(b["p"], n, c, g, 9, 1.1, (0, 3, 1), s), F(punta, v), *pelaje([list(p[:2]) for p in punta], 7, v, g, 6, .9, (0, 1), s + 1)]
    return cuadrupedo(cab_zorro(), c, v, cola([(30, 10), (62, 12), (82, 38), (80, 74), (64, 96)], [14, 32, 42, 34, 6], [(97, 70, 1), (92, 58), (84, 64, 1), (76, 56), (66, 64, 1), (62, 82), (60, 100, 1), (78, 96), (92, 84)], 22, 80, 24), cola([(-66, 96), (-92, 88), (-116, 96), (-138, 118)], [12, 30, 36, 6], [(-116, 78, 1), (-112, 88), (-120, 94, 1), (-114, 102), (-122, 114, 1), (-134, 122), (-146, 128, 1), (-142, 108), (-132, 88)], 18, 165, 26), cola([(70, 16), (56, 2), (24, 6), (-4, 13)], [18, 30, 32, 6], [(12, -9, 1), (15, 0), (8, 6, 1), (15, 13), (12, 21, 1), (0, 20), (-14, 14, 1), (-6, 2)], 16, 180, 28), "Caoba")
def gato():
    c, v = "Gris luna", "Flor crema"
    def cola(e, a, g, s): b = tubo(e, a, c); q = curva(e, 6, False); an = [q[int(len(q) * u)] for u in (.35, .5, .65, .8)]; return [b, O(*e[-1], a[-1] * .56, a[-1] * .56, c, None, 0, 14), *pelaje(b["p"], 10, c, g, 7, .9, (0, 3), s), *[O(x, y, a[-1] * .5, 2.6, c, 0, g - 90, 10) for x, y in an]]
    return cuadrupedo(cab_gato(), c, v, cola([(34, 8), (62, 8), (78, 28), (68, 52), (82, 72)], [13, 14, 14, 13, 12], 60, 32), cola([(-68, 98), (-92, 100), (-106, 122), (-98, 146), (-110, 164)], [13, 13, 13, 12, 12], 100, 33), cola([(70, 14), (58, 3), (28, 4), (0, 6)], [14, 14, 13, 12], 180, 34), "Flor crema", True, 1.04)


# ---------- La rana ----------
RANA = [{"n": "traseraD", "h": "traseraD"}, {"n": "traseraI", "h": "traseraI"}, {"n": "torso", "h": "cuerpo"}, {"n": "brazoD", "h": "brazoD"}, {"n": "brazoI", "h": "brazoI"}, {"n": "buche", "h": "buche"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "jardin", "h": "cabeza"}]
def rana():
    c, v = "Naranja rana", "Flor crema"; man = lambda L: [O(x, y, a, b, "Selva turquesa", 1, g, 14) for x, y, a, b, g in L]; ded = lambda x, y, s, L=12: [q for a in (-24, 6, 36) for ex, ey in [(x + s * math.cos(math.radians(a)) * L, y - math.sin(math.radians(a)) * L * .42)] for q in (T([(x, y), (ex, ey)], c, 4.6, 1, 1, 1), O(ex, ey, 3.6, 3.0, "Selva turquesa", 2, 0, 10))]
    ancas = lambda s: [*ded(s * 62, 4, s, 17), F([(s * 26, 6), (s * 32, 42), (s * 52, 60), (s * 76, 52), (s * 86, 28), (s * 78, 6), (s * 52, 0)], c), T([(s * 40, 10), (s * 58, 14), (s * 74, 30)], c, 1.8, 0), F([(s * 40, 0), (s * 44, 10), (s * 66, 11), (s * 72, 3), (s * 62, -1)], c), *man([(s * 70, 42, 7, 4.4, s * -40), (s * 58, 50, 4.4, 3, s * -20), (s * 77, 30, 4, 3, s * -60)])]
    brazo = lambda s: [*ded(s * 30, 4, s, 10), *ded(s * 27, 4, -s, 7)[:2], tubo([(s * 34, 60), (s * 45, 34), (s * 30, 6)], [21, 15, 12], c, tapa=True), T([(s * 38, 40), (s * 41, 28)], c, 1.2, 0), *man([(s * 43, 46, 4.4, 3, 60 * s)])]
    t = F([(-34, 88), (-50, 62), (-52, 32), (-38, 8), (0, 0), (38, 8), (52, 32), (50, 62), (34, 88)], c); b = F([(-30, 80), (-37, 50), (-31, 18), (0, 6), (31, 18), (37, 50), (30, 80)], v); q = F([(-30, 118), (-58, 106), (-70, 88), (-62, 72), (-32, 62), (0, 60), (32, 62), (62, 72), (70, 88), (58, 106), (30, 118), (0, 114)], c)
    cab = [q, F([(-64, 82), (-32, 74), (0, 71), (32, 74), (64, 82), (56, 70), (30, 62.6), (0, 60.6), (-30, 62.6), (-56, 70)], v), *[O(s * 37, 117, 20, 20, c, None, 0, 24) for s in (-1, 1)], *man([(-8, 106, 8, 4, 10), (12, 109, 5, 3, -12), (-55, 97, 5.4, 3.4, 40), (54, 98, 6, 3.6, -40)]), *[O(s * 6, 90, 1.5, 1.1, c, 0, 0, 8) for s in (-1, 1)], *pelaje(q["p"], 22, c, 4, 7, 1.0, (3, 0), 41), *mofletes(50, 82, 8)]
    def ojos_r(e):
        o = []
        for s in (-1, 1):
            x, y = s * 38, 119
            if e in ("cerrado", "risa"): o += ojo_a(e, x, y - (2 if e == "risa" else 0), 8.4)
            else: k = {"grande": 1.14, "triste": .92}.get(e, 1); o += [O(x, y, 13.6, 13.8, "Flor blanca", 3, 0, 22), O(x - s * 1.6, y - (2 if e == "triste" else 0), 8.4 * k, 9.4 * k, "tinta", 0, 0, 20), O(x - s * 1.6, y - 4.4, 5, 3.2, "Barro", 2, 0, 12), O(x - s * 1.6 + 3, y + 3.6, 3, 3.3, "Flor blanca", 3, 0, 10), T([(x - 13, y + 3), (x - 6, y + 12), (x + 6, y + 12), (x + 13, y + 3)], c, 2.2, 0, .5, .5)] + ([F([(x - 14.4, y + 4 + (0 if s < 0 else 5)), (x, y + 15), (x + 14.4, y + 4 + (5 if s < 0 else 0)), (x, y + 6)], c)] if e == "triste" else [])
        return o
    def boca_r(e):
        if e == "suena": return [F([(-30, 82), (0, 80), (30, 82), (22, 72), (0, 67), (-22, 72)], "Granate", 0), O(0, 72.4, 12, 3.6, "Coral", 2, 0, 14), T([(-52, 88), (-32, 82), (0, 79.6), (32, 82), (52, 88)], w=1.7, ini=.4, fin=.4)]
        if e == "risa": return [F([(-42, 84), (0, 78), (42, 84), (28, 69), (0, 64), (-28, 69)], "Granate", 0), O(0, 69.4, 16, 4.4, "Coral", 2, 0, 16), T([(-56, 90), (-34, 82), (0, 77.6), (34, 82), (56, 90)], w=1.7, ini=.4, fin=.4)]
        if e == "triste": return [T([(-42, 74), (-20, 80), (0, 81), (20, 80), (42, 74)], w=1.7, ini=.4, fin=.4)]
        if e == "o": return [T([(-40, 84), (-20, 79), (-7, 78)], w=1.5, ini=.4, fin=1), T([(40, 84), (20, 79), (7, 78)], w=1.5, ini=.4, fin=1), O(0, 77, 7, 5.6, "Granate", 0, 0, 14)]
        return [T([(-56, 89), (-34, 80), (0, 76.6), (34, 80), (56, 89)], w=1.8, ini=.4, fin=.4)]
    h = {"raiz": (0, 0), "cuerpo": (0, 6), "cabeza": (0, 64), "ojos": (0, 119), "boca": (0, 80), "brazoI": (-36, 58), "brazoD": (36, 58), "traseraI": (-52, 4), "traseraD": (52, 4), "buche": (0, 60)}
    q = dict(huesos=h, capas=RANA, piezas={"torso": [t, b, *pelaje(b["p"], 12, v, -90, 8, .9, (0, 1), 42)], "traseraI": ancas(-1), "traseraD": ancas(1), "brazoI": brazo(-1), "brazoD": brazo(1), "buche": [O(0, 58, 30, 15, v, None, 0, 24), T([(-22, 52), (0, 46), (22, 52)], v, 1.2, 0)], "cabeza": cab, "jardin": [F([(-24, 117), (-12, 125), (4, 126), (22, 119), (10, 113), (-10, 112)], "Selva hoja"), *[T([(-2, 119), (x, y)], "Selva hoja", 1, 3, .5, .1) for x, y in ((-18, 118), (-9, 123), (6, 124), (16, 119))], *[F([(0, 121), (dx * .5 - 3.4, 121 + dy * .6), (dx, 121 + dy, 1), (dx * .5 + 3.4, 121 + dy * .6)], "Rosa nenúfar") for dx, dy in ((-13, 8), (13, 8), (-7, 14), (7, 14), (0, 16))], O(0, 123, 4, 2.6, "Flor de guayacán", 2)]},
             caras={e: cara_a(ojos_r(a), boca_r(b_)) for e, (a, b_) in CARAS.items()}, asiento=[0, 116]); return q


# ---------- El caracol ----------
CARACOL = [{"n": "torso", "h": "cuerpo"}, {"n": "concha", "h": "pataI"}, {"n": "jardin", "h": "pataI"}, {"n": "cabeza", "h": "cabeza"}, {"n": "orejaD", "h": "orejaD"}, {"n": "orejaI", "h": "orejaI"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}]
def caracol():
    c, k = "Amarillo caracol", "Índigo de selva"; t = F([(-118, 0, 1), (-96, 10), (-56, 16), (-10, 20), (26, 26), (44, 40), (52, 64), (66, 70), (84, 60), (92, 36), (94, 16), (104, 5), (100, 0), (0, -1)], c); cx, cy, R = -38, 74, 60
    linea = [T(l, "Flor crema", 1.5, 2, .3, .1) for l in ([(-90, 6), (-50, 10), (-6, 13), (32, 18), (56, 34)], [(-40, 5), (4, 7), (44, 13), (70, 34), (74, 52)], [(20, 4), (56, 8), (80, 22), (84, 42)])]
    con = O(cx, cy, R, R * .98, k, None, 0, 40); esp = [(cx + R * .02 + (R * .84 * (1 - u) ** 1.05 + 1.2) * math.cos(-2.2 + u * 15.4), cy - R * .02 + (R * .84 * (1 - u) ** 1.05 + 1.2) * math.sin(-2.2 + u * 15.4)) for u in [i / 34 for i in range(35)]]
    cost = [T([(cx + math.cos(a) * R * .97, cy + math.sin(a) * R * .95), (cx + math.cos(a + .10) * R * .86, cy + math.sin(a + .10) * R * .84)], k, 2.0, 0 if i % 2 else 3, .7, .1) for i, a in enumerate([math.radians(-40 + 14 * j) for j in range(22)])]; ban = [O(cx + math.cos(a) * r, cy + math.sin(a) * r, 5.4 * r / 36, 3.8 * r / 36, "Coral", 2, math.degrees(a) + 90, 12) for a, r in ((.5, 47), (1.3, 47), (2.1, 47), (2.9, 46), (3.7, 45), (.9, 29), (2.0, 29), (3.1, 27))]
    cue = F([(66, 92), (60, 66), (54, 46), (55, 29), (66, 18), (82, 17), (93, 27), (95, 46), (94, 66), (96, 92)], c); cab = [cue, F([(62, 98), (68, 114), (86, 118), (104, 110), (110, 94), (104, 78), (86, 72), (68, 78)], c), *pelaje(cue["p"], 10, c, 90, 8, 1.0, (3, 0), 51), *[O(x, y, a, b, "Coral", "rubor", 0, 14) for x, y, a, b in ((74, 88, 6, 4.4), (105, 90, 4, 4))], T([(66, 52), (72, 62), (82, 64)], c, 1.4, 0), T([(64, 42), (72, 50), (84, 52)], c, 1.2, 0)]
    cuerno = lambda x, y, dx, L: [tubo([(x, y), (x + dx * .5, y + L * .5), (x + dx, y + L)], [6.4, 5, 5], c), O(x + dx, y + L + 6, 11, 11, c, None, 0, 20)]; P1, P2 = (76, 108, -7, 28), (98, 106, 9, 28)
    def ojo_c(e, x, y, dx, L):
        X, Y = x + dx, y + L + 6
        if e in ("cerrado", "risa"): return ojo_a(e, X, Y, 5)
        q = {"grande": 1.14, "triste": .92}.get(e, 1); o = [O(X, Y, 8.4, 8.6, "Flor blanca", 3), O(X + 1.2, Y - (1.4 if e == "triste" else 0), 5.2 * q, 5.8 * q, "tinta", 0), O(X + 3, Y + 2.2, 1.9, 2.1, "Flor blanca", 3), O(X - .6, Y - 2.4, .9, .9, "Flor blanca", 3)]
        return o + ([T([(X - 9, Y + (8 if x < 90 else 11)), (X, Y + 11), (X + 9, Y + (11 if x < 90 else 8))], c, 2.4, 0)] if e == "triste" else [])
    def boca_c(e):
        x, y = 92, 88
        if e in ("risa", "suena"): w = 9 if e == "risa" else 6; return [F([(x - w, y + 1), (x, y - .6), (x + w, y + 1), (x + w * .7, y - 6), (x, y - 9), (x - w * .7, y - 6)], "Granate", 0), O(x, y - 6, w * .5, 2, "Coral", 2, 0, 12)] + ([O(x + d, y + e_, r, r, "Menta de claro", 3, 0, 12) for d, e_, r in ((14, -2, 2.6), (20, 5, 3.6), (17, 13, 2.2))] if e == "suena" else [])
        if e == "triste": return [T([(x - 7, y - 4), (x - 2, y - 1), (x + 3, y - 1), (x + 8, y - 4)], w=1.4, ini=.4, fin=.4)]
        if e == "o": return [O(x, y - 2, 3, 3.6, "Granate", 0, 0, 12)]
        return [T([(x - 9, y + 1), (x - 4, y - 3), (x + 3, y - 3.4), (x + 9, y)], w=1.5, ini=.4, fin=.4)]
    h = {"raiz": (0, 0), "cuerpo": (0, 0), "pataI": (cx + 14, 20), "cabeza": (74, 40), "ojos": (88, 142), "boca": (92, 86), "orejaI": P1[:2], "orejaD": P2[:2]}
    return dict(huesos=h, capas=CARACOL, piezas={"torso": [t, *linea, *pelaje(t["p"], 26, c, 8, 8, 1.0, (0, 3), 52)], "concha": [con, *ban, *cost, T(esp, k, 3.6, 0, .8, .2, 3), *pelaje(con["p"], 26, k, lambda x, y: math.degrees(math.atan2(y - cy, x - cx)) + 90, 8, 1.0, (3, 0), 53), T([(cx - R * .3, cy + R * .78), (cx + R * .1, cy + R * .82), (cx + R * .42, cy + R * .68)], k, 4.4, 3, .1, .1)], "jardin": jardin(cx - 8, cy + R - 4, 1.6, 9, "Selva jade", ("Flor de guayacán", "Flor blanca"), 11, 17), "cabeza": cab, "orejaI": cuerno(*P1), "orejaD": cuerno(*P2)}, caras={e: {"orejaI": ojo_c(a, *P1), "orejaD": ojo_c(a, *P2), "boca": boca_c(b)} for e, (a, b) in CARAS.items()}, asiento=[28, 34])


# ---------- Poses de los amigos ----------
q_ = lambda **k: k
MONTA = q_(ya=1.2, n=1)   # el mismo vaivén que lleva el niño encima
_or = lambda a=3, **k: {"orejaI": q_(ra=a, d=.1, **k), "orejaD": q_(ra=-a, d=.25)}
def poses(tres):
    """tres: si tiene cuerpo sentado, de pie y dormido; la rana y el caracol usan siempre el mismo."""
    s, p, d = ("sentado", "pie", "dormido") if tres else ("solo",) * 3; pl = {"cola": q_(ra=5)}
    return {"quieto": (s, "normal", {"cuerpo": q_(sya=.010), "cabeza": q_(ra=1.4, d=.25), **_or(), **pl}), "feliz": (s, "feliz", {"raiz": q_(y=3, ya=3, n=2, d=-.25), "cuerpo": q_(ra=.8), "cabeza": q_(ra=3, n=1), "brazoI": q_(r=-34, ra=8, n=2), "brazoD": q_(r=34, ra=-8, n=2), **_or(6), "cola": q_(ra=10, n=2)}),
            "triste": (s, "triste", {"cuerpo": q_(sy=.985, sya=.006), "cabeza": q_(r=-3, ra=1, y=-7), "orejaI": q_(r=26), "orejaD": q_(r=-26), "cola": q_(r=-8)}), "camina": (p, "normal", {"raiz": MONTA, "cabeza": q_(r=1, ra=1.6, d=.2), "pataI": q_(ra=13), "pataD": q_(ra=-13), "traseraI": q_(ra=-13), "traseraD": q_(ra=13), **_or(), "cola": q_(ra=6)}),
            "sonido": (s, "sonido", {"cuerpo": q_(sy=1.01, sya=.014, n=2), "cabeza": q_(r=2, ra=1.6, y=2, n=2), "boca": q_(sy=.92, sya=.16, n=4), "buche": q_(sy=1.25, sya=.35, n=2), **_or(5), **pl}), "duerme": (d, "dormida", {"cuerpo": q_(sya=.022, n=1), "cabeza": q_(y=-1, ya=.8), "cola": q_(ra=1.5)}),
            "curioso": (s, "curiosa", {"cuerpo": q_(sya=.008), "cabeza": q_(r=10, ra=2.4, d=.2), "orejaI": q_(r=-6, ra=3), "orejaD": q_(r=-4, ra=3), "cola": q_(ra=8)})}
def amigo(nombre, quien, genero, sonido, cuerpos, tres=True, **cambios):
    P = {k: {**v[2], **cambios.get(k, {})} for k, v in poses(tres).items()}; return dict(nombre=nombre, quien=quien, genero=genero, sonido=sonido, cuerpos=cuerpos, poses={k: {"cuerpo": v[0], "cara": v[1], "huesos": P[k]} for k, v in poses(tres).items()})
_tres = lambda f: dict(zip(("sentado", "pie", "dormido"), f()))
_hop = {"brazoI": q_(ra=5), "brazoD": q_(ra=-5), "traseraI": q_(ra=3), "traseraD": q_(ra=-3), "cabeza": q_(ra=1.2, d=.2)}
_cue = {"orejaI": q_(ra=5, d=.1), "orejaD": q_(ra=-5, d=.25)}
_salta = {"brazoI": q_(r=-3, ra=5, n=2), "brazoD": q_(r=3, ra=5, n=2, d=.5)}   # da pasitos en el sitio: con las patas abiertas parecía despatarrado
AMIGOS.update(
    oso=amigo("Bruno", "el oso", "m", "¡Grrrum!", _tres(oso)), rana=amigo("Lima", "la rana", "f", "¡Croac, croac!", {"solo": rana()}, False, camina=_hop, duerme={"cabeza": q_(y=-9, ya=.8), "cuerpo": q_(sy=.93, sya=.02)}, feliz={"brazoI": q_(ra=4), "brazoD": q_(ra=-4)}),
    caracol=amigo("Tito", "el caracol", "m", "¡Blup, blup!", {"solo": caracol()}, False, quieto=_cue, camina=_cue, feliz={**_cue, "cabeza": q_(ra=4)}, triste={"orejaI": q_(r=34), "orejaD": q_(r=-30), "cabeza": q_(r=-12, ra=1)}, duerme={"orejaI": q_(r=44), "orejaD": q_(r=-34), "cabeza": q_(r=-15, sy=1.26, ra=1), "cuerpo": q_(sy=.76)}, curioso={"cabeza": q_(r=-8, ra=2.4), "orejaI": q_(r=10, ra=4), "orejaD": q_(r=-12, ra=4)}),
    zorro=amigo("Candil", "el zorro", "m", "¡Yip, yip!", _tres(zorro), feliz=_salta), gato=amigo("Bruma", "el gato", "m", "¡Rrrmiau!", _tres(gato), feliz=_salta))
AMIGOS["caracol"].update(perfil=True, cama=44)   # siempre se ve de lado; dormido, el niño se acuesta junto a la concha y no sobre su cara

# ---------- Animales pequeños ----------
_mari = {"raiz": (0, 0), "cuerpo": (0, 60), "cabeza": (0, 60), "ojos": (5, 66), "boca": (6, 63), "brazoI": (-1, 60), "brazoD": (1, 60)}
def _ala_m(s, c, c2): return [F([(0, 61), (s * 6, 74), (s * 18, 82), (s * 27, 78), (s * 26, 66), (s * 14, 59)], c), F([(0, 59), (s * 13, 58), (s * 21, 50), (s * 17, 42), (s * 8, 44), (s * 2, 52)], c2), O(s * 18, 73, 4.4, 4, "Flor blanca", 3, 0, 12), O(s * 13, 50, 3, 2.6, "Flor blanca", 3, 0, 10), *[T([(s * 3, 62), (s * a, b)], c, .8, 0) for a, b in ((14, 77), (21, 70))]]
def _ojito(e, L, r): return [q for x, y in L for q in ojo_a("cerrado" if e == "cerrado" else "risa" if e == "risa" else "abierto", x, y, r)]
mariposa = dict(nombre="Brisa", quien="una mariposa", piel="Rosa nenúfar", pelo="Caoba", huesos=_mari, capas=[{"n": "brazoD", "h": "brazoD"}, {"n": "torso", "h": "cuerpo"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "brazoI", "h": "brazoI"}],
    piezas={"brazoD": _ala_m(1, "Flor de buganvilla", "Flor de guayacán"), "brazoI": _ala_m(-1, "Flor de buganvilla", "Flor de guayacán"), "torso": [tubo([(1, 64), (0, 54), (-2, 44)], [6, 5.6, 2.4], "Caoba"), *[T([(-2.6 - i * .3, 56 - i * 4), (2.6 - i * .5, 56 - i * 4)], "Flor de guayacán", 1.3, 2, 1, 1) for i in range(3)]], "cabeza": [O(3, 67, 5.6, 5.4, "Caoba", None, 0, 16), T([(2, 71), (1, 78), (-3, 82)], "Caoba", .9, 0, 1, 1), T([(5, 71), (8, 78), (12, 81)], "Caoba", .9, 0, 1, 1), O(-3, 82.4, 1.5, 1.5, "Flor de guayacán", 2, 0, 8), O(12, 81.4, 1.5, 1.5, "Flor de guayacán", 2, 0, 8)]},
    caras={e: {"ojos": [O(1.4, 67.4, 1.9, 2.1, "Flor blanca", 3, 0, 10), O(5.8, 67.4, 1.7, 2.1, "Flor blanca", 3, 0, 10), O(1.9, 67.4, 1.1, 1.3, "tinta", 0, 0, 8), O(6.2, 67.4, 1.0, 1.3, "tinta", 0, 0, 8)], "boca": [T([(2.4, 64.6), (4.0, 63.8), (5.6, 64.6)], "Flor crema", .7, 3)]} for e in EXPRESIONES})
_vm = lambda y=0, **k: {"raiz": q_(y=y, ya=4), "brazoI": q_(r=8, ra=24, n=2), "brazoD": q_(r=-8, ra=-24, n=2), "cabeza": q_(ra=3), **k}
mariposa["poses"] = {"quieto": _vm(), "feliz": _vm(16), "triste": _vm(-26, brazoI=q_(r=20, ra=6), brazoD=q_(r=-20, ra=-6)), "camina": _vm(6), "habla": _vm(8), "ofrece": _vm(-4), "piensa": _vm(4), "duerme": {"raiz": q_(y=-42), "brazoI": q_(r=-24, ra=3), "brazoD": q_(r=24, ra=-3)}, "monta": _vm(6), "hoja": _vm(-10), "monta_hoja": _vm(0)}
_rat = {"raiz": (0, 0), "cuerpo": (0, 4), "cabeza": (0, 22), "ojos": (0, 32), "boca": (0, 25), "orejaI": (-7, 38), "orejaD": (7, 38), "brazoI": (-7, 19), "brazoD": (7, 19), "cola": (8, 3), "piernaI": (-6, 4), "piernaD": (6, 4)}
_ore = lambda s: [O(s * 11, 43, 8, 8, "Piedra rosada", None, 0, 16), O(s * 11, 42.6, 5, 5, "Rosa nenúfar", 2, 0, 12)]
raton = dict(nombre="Migas", quien="un ratón", piel="Piedra rosada", pelo="Caoba", huesos=_rat, capas=[{"n": "cola", "h": "cola"}, {"n": "piernaI", "h": "piernaI"}, {"n": "piernaD", "h": "piernaD"}, {"n": "torso", "h": "cuerpo"}, {"n": "brazoD", "h": "brazoD"}, {"n": "orejaD", "h": "orejaD"}, {"n": "orejaI", "h": "orejaI"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "brazoI", "h": "brazoI"}],
    piezas={"cola": [tubo([(6, 4), (17, 3), (24, 10), (21, 20), (28, 27)], [2.8, 2.4, 2.2, 1.8, 1.2], "Rosa nenúfar")], **{"pierna" + l: [O(s * 6.4, 2.6, 5.4, 2.8, "Rosa nenúfar", None, 0, 12)] for l, s in (("I", -1), ("D", 1))}, "torso": [F([(-7, 24), (-11, 14), (-9.6, 4), (0, 1), (9.6, 4), (11, 14), (7, 24)], "Piedra rosada"), O(0, 11, 6.4, 8, "Flor crema", None, 0, 14), tubo([(-7, 22.6), (0, 20.6), (7, 22.6)], [4, 4.4, 4], "Selva turquesa"), F([(3, 21), (8, 13), (4, 14), (1.6, 11, 1), (0, 20)], "Selva turquesa")], **{"brazo" + l: [tubo([(s * 7, 19), (s * 10.6, 14), (s * 7.4, 10)], [4.4, 3.8, 3.4], "Piedra rosada", tapa=True), O(s * 7, 9.6, 2.2, 2, "Rosa nenúfar", None, 0, 10)] for l, s in (("I", -1), ("D", 1))}, "orejaI": _ore(-1), "orejaD": _ore(1),
            "cabeza": [F([(-8, 41), (0, 43.4), (8, 41), (13, 33), (10, 25.6), (0, 21), (-10, 25.6), (-13, 33)], "Piedra rosada"), F([(-6, 28.6), (0, 30.4), (6, 28.6), (5, 23.6), (0, 21.6), (-5, 23.6)], "Flor crema"), O(-9, 28, 2.6, 1.8, "Coral", "rubor", 0, 10), O(9, 28, 2.6, 1.8, "Coral", "rubor", 0, 10), O(0, 29.4, 2, 1.5, "Rosa nenúfar", 0, 0, 10), *[T([(s * 5, 27 - i), (s * 12, 27.4 - i * 2), (s * 17, 27 - i * 3)], "Caoba", .5, 1, .8, .1) for s in (-1, 1) for i in (0, 1)]]},
    caras={e: {"ojos": _ojito(o if o != "triste" else "abierto", ((-5, 34), (5, 34)), 2.0), "boca": boca_a({"risa": "risa", "habla": "suena", "o": "o", "triste": "triste"}.get(b, "calma"), 25.4, 3, .44)} for e, (o, _, b) in EXPRESIONES.items()})
_vr = lambda **k: {"cuerpo": q_(sya=.014), "cabeza": q_(ra=2, d=.25), "orejaI": q_(ra=4), "orejaD": q_(ra=-4), "cola": q_(ra=7), **k}
raton["poses"] = {"quieto": _vr(), "feliz": _vr(raiz=q_(y=3, ya=3, n=2, d=-.25), brazoI=q_(r=-110, ra=8, n=2), brazoD=q_(r=110, ra=-8, n=2)), "triste": _vr(cabeza=q_(r=-6, y=-2), orejaI=q_(r=34), orejaD=q_(r=-34)), "camina": _vr(raiz=q_(y=1, ya=1, n=4), piernaI=q_(ra=16, n=2), piernaD=q_(ra=-16, n=2), brazoI=q_(ra=-18, n=2), brazoD=q_(ra=18, n=2)), "habla": _vr(brazoD=q_(r=60, ra=8), boca=q_(sy=.85, sya=.25, n=4)), "ofrece": _vr(brazoI=q_(r=50), brazoD=q_(r=60)), "piensa": _vr(cabeza=q_(r=9, ra=2), brazoI=q_(r=80)), "duerme": _vr(cuerpo=q_(sy=.86, sya=.02), cabeza=q_(r=10, y=-5), orejaI=q_(r=20), orejaD=q_(r=-20)), "monta": _vr(), "hoja": _vr(), "monta_hoja": _vr()}
_paj = {"raiz": (0, 0), "cuerpo": (0, 8), "cabeza": (4, 24), "ojos": (8, 30), "boca": (14, 27), "cola": (-11, 14), "brazoI": (-4, 21), "brazoD": (4, 21), "piernaI": (-2, 7), "piernaD": (4, 7), "coleta": (3, 37)}
def _ala_p(s=1): return [F([(2, 22), (-6, 24), (-15, 19), (-22, 10, 1), (-15, 11.4), (-14, 6.6, 1), (-7, 9), (0, 14)], "Selva turquesa"), *[T([(-3 - i * 2, 19 - i * 2.4), (-14 - i, 13 - i * 2.4)], "Selva turquesa", .8, 3, .3, .1) for i in range(2)]]
pajarito = dict(nombre="Pico", quien="un pajarito", piel="Turquesa", pelo="Selva turquesa", huesos=_paj, capas=[{"n": "brazoD", "h": "brazoD"}, {"n": "cola", "h": "cola"}, {"n": "piernaI", "h": "piernaI"}, {"n": "piernaD", "h": "piernaD"}, {"n": "torso", "h": "cuerpo"}, {"n": "pelo_atras", "h": "coleta"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "brazoI", "h": "brazoI"}],
    piezas={"brazoD": _ala_p(), "brazoI": _ala_p(), "cola": [F([(-8, 18), (-20, 19), (-29, 15, 1), (-23, 13.6), (-26, 9.4, 1), (-15, 10.4), (-7, 11)], "Selva turquesa")], **{"pierna" + l: [T([(x, 8), (x + .4, 1.4)], "Barro", 1.4, 1, 1, 1), T([(x - 2.4, .8), (x + .4, 1.6), (x + 4, .6)], "Barro", 1.2, 1, 1, .6)] for l, x in (("I", -2), ("D", 4))}, "torso": [F([(-12, 15), (-9, 24), (0, 29), (10, 26), (14, 17), (10, 8), (0, 4), (-8, 7)], "Turquesa"), F([(13.4, 20), (12.6, 12), (7, 6.4), (0, 5.4), (2, 12), (7, 19)], "Flor de guayacán"), *[T([(x, y), (x + 1.2, y - 1), (x + 2.4, y - .2)], "Flor de guayacán", .6, 0) for x, y in ((6, 10), (9, 13), (7.6, 16))]], "pelo_atras": [F([(0, 35), (-5, 44, 1), (0, 41), (2, 47, 1), (5, 40.6), (9, 44, 1), (8, 35)], "Coral")],
            "cabeza": [F([(-5, 28), (-4, 36), (3, 40), (11, 38), (15, 31), (13, 24), (4, 21), (-3, 23)], "Turquesa"), F([(14.8, 31), (13.4, 24), (6, 21.4), (7, 26), (10, 30)], "Flor crema"), O(7, 26, 2.8, 2, "Coral", "rubor", 0, 10)]},
    caras={e: {"ojos": _ojito(o if o != "triste" else "abierto", ((8.6, 31.6),), 2.5), "boca": [F([(13.6, 31), (18, 31), (22.6, 28.4, 1), (14, 27)], "Flor de flamboyán"), F([(14, 26.6), (20, 23.4 if b in ("risa", "habla", "o") else 26, 1), (13.4, 24)], "Barro")]} for e, (o, _, b) in EXPRESIONES.items()})
_vuela = lambda y=70, **k: {"raiz": q_(y=y, ya=3), "brazoI": q_(r=-30, ra=30, n=3), "brazoD": q_(r=-40, ra=30, n=3), "cola": q_(ra=4), "piernaI": q_(r=-50), "piernaD": q_(r=-50), **k}
_posa = lambda **k: {"cuerpo": q_(sya=.016), "cabeza": q_(ra=4), "cola": q_(ra=4), "brazoI": q_(r=6), "brazoD": q_(r=6), "coleta": q_(ra=5), **k}
pajarito["poses"] = {"quieto": _posa(), "feliz": _vuela(78), "triste": _posa(cabeza=q_(r=-16)), "camina": _vuela(66), "habla": _posa(cabeza=q_(r=8, ra=4), boca=q_(sy=.8, sya=.3, n=4)), "ofrece": _posa(), "piensa": _posa(cabeza=q_(r=16, ra=3)), "duerme": _posa(cabeza=q_(r=-14, ra=1)), "monta": _vuela(60), "hoja": _posa(), "monta_hoja": _vuela(56)}
SECUNDARIOS.update(mariposa=mariposa, raton=raton, pajarito=pajarito)


# ---------- Objetos ----------
def hoja_(x, y, L, g, c, k=.30, n=4):
    a = math.radians(g); P = lambda u, v: (x + math.cos(a) * u * L - math.sin(a) * v * L, y + math.sin(a) * u * L + math.cos(a) * v * L); return [F([P(0, 0), P(.22, k * .8), P(.55, k), P(.84, k * .5), (*P(1, 0), 1), P(.84, -k * .5), P(.55, -k), P(.22, -k * .8)], c), F([P(0, 0), P(.5, .015), (*P(1, 0), 1), P(.84, -k * .5), P(.55, -k), P(.22, -k * .8)], c, 1), T([P(0, 0), P(.5, .02), P(.96, 0)], c, L * .035, 3, .8, .2), *[T([P(.18 + .17 * i, 0), P(.30 + .17 * i, s * k * (.72 - abs(i - 1.5) * .10))], c, L * .02, 3, .8, .1) for i in range(n) for s in (-1, 1)]]
OBJETOS.update(
    hoja=("una hoja grande", hoja_(-24, 3, 50, 12, "Selva hoja")), flor=("una flor de colores", [T([(0, 0), (1, 10), (0, 20)], "Selva hoja", 2, 1, 1, .8), *hoja_(0, 6, 14, 40, "Selva tierna"), *flor(0, 25, 8, "Flor de buganvilla", n=6)]),
    semilla=("una semilla", [F([(-9, 2), (-11, 10), (-4, 19), (3, 24, 1), (9, 17), (11, 8), (6, 1), (-2, 0)], "Barro"), *[T([(x, 3), (x * .7, 12), (x * .1 + 2, 21)], "Barro", .9, 0 if i % 2 else 3) for i, x in enumerate((-6, -2, 3, 7))]]),
    brote=("un brote que nace", [O(0, 2, 16, 4.4, "Caoba", None, 0, 16), T([(0, 3), (-1, 12), (1, 20)], "Selva jade", 2.6, 2, 1, .8), *hoja_(0, 19, 18, 34, "Selva hoja", .36), *hoja_(0, 19, 17, 150, "Selva jade", .36)]),
    nido=("un nido con huevos", [F([(-20, 12), (-17, 2), (-6, -1), (8, -1), (18, 3), (21, 12), (0, 8)], "Amarillo caracol"), *[O(x, 13, 5.4, 7, c, None, g, 14) for x, c, g in ((-7, "Turquesa", 12), (6, "Azul cielo", -10), (-.6, "Verde menta", 0))], F([(-22, 13), (-18, 3), (-6, 0), (8, 0), (19, 4), (22.6, 13), (12, 9), (0, 7.6), (-12, 9)], "Amarillo caracol"), *[T([(x, y), (x + 9, y + 2.4)], "Amarillo caracol", 1.1, 3 if i % 2 else 0) for i, (x, y) in enumerate(((-19, 9), (-14, 4), (-4, 2), (4, 5), (10, 3), (-8, 7), (9, 8)))]]),
    canasta=("una canasta de moras", [T([(-15, 16), (-10, 31), (0, 35), (10, 31), (15, 16)], "Barro viejo", 2.6, 2, 1, 1), *[O(x, y, 4.6, 4.4, c, None, 0, 12) for x, y, c in ((-10, 17, "Violeta"), (-3, 19, "Granate"), (4, 18, "Violeta"), (10, 17, "Granate"), (0, 22, "Violeta"))], F([(-17, 16), (17, 16), (13, 0), (-13, 0)], "Mostaza"), *[T([(-15.4 + i * .8, y), (15.4 - i * .8, y)], "Mostaza", .8, 0, 1, 1) for i, y in enumerate((12, 8, 4))], *[T([(x, 15), (x * .84, 1)], "Mostaza", .7, 0, 1, 1) for x in (-12, -7, -2, 3, 8, 13)]]),
    farol=("un farol de luciérnagas", [T([(-8, 27), (0, 36), (8, 27)], "Caoba", 1.4, 1, 1, 1), F([(-8, 26), (8, 26), (10.4, 19), (10.4, 5), (7, 1), (-7, 1), (-10.4, 5), (-10.4, 19)], "Menta de claro", 2), F([(-8.6, 29), (8.6, 29), (8.6, 25), (-8.6, 25)], "Barro", n=2), *[O(x, y, 5, 5, "Flor de guayacán", "rubor", 0, 14) for x, y in ((-3, 9), (4, 15), (-3, 19))], *[O(x, y, 2, 2, "Luz de claro", 3, 0, 10) for x, y in ((-3, 9), (4, 15), (-3, 19))], T([(-7.4, 21), (-7.6, 8)], "Flor blanca", 1.4, 3)]),
    piedra=("una piedra redonda", [F([(-17, 1), (-18, 9), (-10, 17), (2, 19), (13, 14), (18, 5), (15, 0), (0, -1)], "Gris piedra"), *pelaje([[-14, 3], [-12, 12], [2, 17], [12, 11], [14, 2]], 9, "Gris piedra", 20, 6, .9, (0, 3), 71), O(-4, 15.4, 9, 2.6, "Musgo", 2, 14, 12)]),
    barco=("un barquito de nuez", [F([(-20, 14, 1), (-15, 3), (-4, -2), (8, -2), (17, 4), (21, 14, 1), (8, 11), (-7, 11)], "Naranja rana"), T([(-19, 13), (0, 10), (20, 13)], "Naranja rana", 1.3, 3), *[T([(x, 9.6), (x + 1, 3)], "Naranja rana", .8, 0) for x in (-10, -2, 7)], T([(1, 8), (1, 34)], "Caoba", 1.4, 1, 1, 1), F([(2, 32, 1), (15, 21), (17, 13, 1), (2, 12, 1)], "Follaje lima"), T([(2, 13), (8, 19), (13, 21)], "Follaje lima", .8, 0)]),
    hongo=("un hongo rojo", [F([(-5, 0), (-3.6, 13), (3.6, 13), (5.4, 0)], "Flor crema"), F([(-17, 12), (-12, 23), (0, 28), (12, 23), (17, 12), (8, 9.6), (-8, 9.6)], "Rojo colonial"), *[O(x, y, r, r * .8, "Flor blanca", 3, 0, 10) for x, y, r in ((-8, 18, 2.8), (1, 22.6, 3.2), (9, 16.6, 2.6), (-1, 14, 2))]]))
