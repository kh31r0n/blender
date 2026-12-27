"""El mundo «Amigos gigantes» (3 a 6 años): un niño de cabeza grande, cinco animales enormes, tres animales pequeños y objetos de la naturaleza.

    python3 gigantes.py          # escribe gigantes.json

Mismo formato que mayores.json (ver trazo.py), más «amigos»: cada animal tiene varios cuerpos (sentado, de pie, dormido) y cada pose dice cuál usa.
Unidades: el niño mide 100; x a la derecha, y hacia arriba, origen entre los pies. En las poses de montar, el origen es el asiento.
"""
import json, math, os, random
from trazo import *
from rostro import *
import rostro
from mayores import tonos

AQUI = os.path.dirname(os.path.abspath(__file__))
PADRES = {"raiz": None, "cuerpo": "raiz", "piernaI": "raiz", "rodillaI": "piernaI", "piernaD": "raiz", "rodillaD": "piernaD", "cabeza": "cuerpo", "ojos": "cabeza", "boca": "cabeza", "coleta": "cabeza", "brazoI": "cuerpo", "codoI": "brazoI", "brazoD": "cuerpo", "codoD": "brazoD",
          "hoja": "cuerpo", "cola": "cuerpo", "orejaI": "cabeza", "orejaD": "cabeza", "pataI": "raiz", "pataD": "raiz", "traseraI": "raiz", "traseraD": "raiz", "buche": "cuerpo"}




# ---------- Textura a trazos ----------
def dentro(p, x, y):
    d = False
    for (a, b), (c, e) in zip(p, p[1:] + p[:1]):
        if (b > y) != (e > y) and x < (c - a) * (y - b) / (e - b) + a: d = not d
    return d
def pelaje(p, n, c, giro, L=6.0, w=.7, modos=(0, 0, 3), semilla=1, margen=0.0):
    """Trazos sueltos dentro de un contorno, como el pelo pintado a pincel seco. giro: grados, o función (x, y) → grados."""
    r = random.Random(semilla); xs, ys = [q[0] for q in p], [q[1] for q in p]; out = []; k = 0
    while len(out) < n and k < n * 40:
        k += 1; x, y = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)); g = math.radians((giro(x, y) if callable(giro) else giro) + r.uniform(-16, 16)); l = L * r.uniform(.55, 1.2); dx, dy = math.cos(g) * l, math.sin(g) * l; cu = r.uniform(-.12, .12) * l
        if all(dentro(p, x + dx * u, y + dy * u) for u in (-margen, 0, 1, 1 + margen)): out.append(T([(x, y), (x + dx * .5 - dy / l * cu, y + dy * .5 + dx / l * cu), (x + dx, y + dy)], c, w * r.uniform(.6, 1.15), modos[len(out) % len(modos)], .25, .05, 3))
    return out
def mechas(p, o, n, c="pelo", semilla=1, w=.55, modos=(0, 0, 0, 3), desde=(.12, .5), curva_=.10):
    """Mechones que salen de la coronilla o y llegan casi al borde del contorno p."""
    r = random.Random(semilla); out = []
    for i in range(n):
        q = p[int((i + r.uniform(-.3, .3)) * len(p) / n) % len(p)]; a, b = r.uniform(*desde), r.uniform(.84, .97); P = [(o[0] + (q[0] - o[0]) * u, o[1] + (q[1] - o[1]) * u) for u in (a, (a + b) / 2, b)]; d = math.dist(P[0], P[2]) or 1
        if d < 2.5: continue
        nx, ny = -(P[2][1] - P[0][1]) / d, (P[2][0] - P[0][0]) / d; k = d * curva_ * (1 if q[0] < o[0] else -1); P[1] = (P[1][0] + nx * k, P[1][1] + ny * k); X = curva(P, 4, False)
        while len(X) > 3 and not all(dentro(p, *z) for z in X): X = X[:-1]   # un mechón que cruzaría la cara se queda corto
        if len(X) < 4 or not all(dentro(p, *z) for z in X): continue
        P = [X[0], X[len(X) // 2], X[-1]]; out.append(T(P, c, w * r.uniform(.6, 1.2), modos[i % len(modos)], .2, .06, 3))
    return out


# ---------- Cuerpo del niño ----------
# Proporciones medidas en ocho ilustraciones infantiles que dejó el usuario (2026-12-23): unas 2,8 cabezas de alto; rostro más ancho que alto, con las mejillas abajo;
# ojos separados casi un ojo entre sí y con el iris pegado al párpado; oreja grande a la altura de la nariz; brazos y piernas que se afinan hacia la muñeca y el tobillo.
NINO = {"raiz": (0, 0), "cuerpo": (-.4, 38), "piernaI": (-4.0, 38), "rodillaI": (-4.6, 20.5), "piernaD": (3.5, 38), "rodillaD": (4.2, 20.5), "cabeza": (.6, 65), "ojos": (5.2, 78.4), "boca": (5.8, 70), "coleta": (-11.4, 78.8), "brazoI": (-6.6, 58.4), "codoI": (-9.0, 49.2), "brazoD": (5.8, 58.4), "codoD": (8.0, 49.2), "hoja": (6.8, 49)}
def capas(cod=49.2, rod=20.5): return [
    {"n": "hoja_atras", "h": "hoja"}, {"n": "pelo_atras", "h": "coleta"}, {"n": "brazoD", "h": "brazoD", "h2": "codoD", "corte": cod, "ancho": 3.0}, {"n": "piernaD", "h": "piernaD", "h2": "rodillaD", "corte": rod, "ancho": 3.4}, {"n": "piernaI", "h": "piernaI", "h2": "rodillaI", "corte": rod, "ancho": 3.4}, {"n": "torso", "h": "cuerpo"}, {"n": "tallo", "h": "hoja"},
    {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "pelo", "h": "cabeza"}, {"n": "frente", "h": "cabeza"}, {"n": "delante", "h": "cuerpo"}, {"n": "brazoI", "h": "brazoI", "h2": "codoI", "corte": cod, "ancho": 3.0}]
BRAZO = {"I": [(-6.6, 58.4), (-8.2, 53.8), (-9.0, 49.2), (-9.4, 44.8), (-9.2, 40.6)], "D": [(5.8, 58.4), (7.3, 53.8), (8.0, 49.2), (8.5, 44.8), (8.4, 40.6)]}
PIERNA = {"I": [(-4.0, 40), (-4.4, 30), (-4.6, 20.5), (-4.9, 12.5), (-4.9, 5)], "D": [(3.5, 40), (4.0, 30), (4.2, 20.5), (4.5, 12.5), (4.6, 5)]}
LADO = {"I": -1, "D": 1}
PUNTA = {"I": 6.2, "D": 7.2}   # hasta dónde llega la punta del pie desde el tobillo; el de delante se ve más de frente


def mano(l, tipo="suelta"): return grupo(rostro.mano(tipo), dx=BRAZO[l][-1][0], dy=BRAZO[l][-1][1])


def base():
    return junta({"brazo" + l: [tubo([(BRAZO[l][0][0] + LADO[l] * .6, 56.2), *BRAZO[l][1:]], [5.2, 5.6, 5.1, 4.8, 3.8], "piel", tapa=True)] for l in "ID"}, {"pierna" + l: [tubo(PIERNA[l], [9.4, 8.4, 6.4, 6.1, 4.3], "piel"), O(PIERNA[l][2][0] + .3, 21.2, 2.5, 2.0, "Coral", "rubor")] for l in "ID"}, {
        "torso": [tubo([(0, 56), (.3, 61), (.9, 68)], [8.0, 5.6, 5.8], "piel")],
        "cabeza": CARA_BASE})


# ---------- Cabello ----------
def gorro(*frente): return [(-14.2, 70.5), (-17.0, 75), (-18.2, 82), (-16.4, 91), (-10.4, 98.2), (0, 101.8), (10.2, 100.2), (17.2, 94.8), (19.8, 87.4), *frente]
def cabello(p, o=(1, 98), n=26, s=1, brillos=((-9, 93), (-3, 96.6), (4, 97.4)), c="pelo", **k):
    """Una masa de pelo con mechones y un brillo a pinceladas."""
    q = F(p, c); m = [T([(x, y), (x + 1.6, y + .7), (x + 3.6, y + .8)], c, 1.0, 3, .4, .2) for x, y in brillos]; return [q, *mechas(q["p"], o, n, c, s, **k), *m]
def nuca(bajo=66): return F([(-6, bajo), (-12.4, bajo + .6), (-17.0, 73), (-18.4, 82), (-15.6, 92), (-7, 99), (6, 100), (13, 94), (8, 80), (0, 68)], "pelo")
def bucles(L, r=3.6, s=1):
    """Rizos: bolas irregulares con su espiral."""
    out = []
    for i, (x, y, *k) in enumerate(L):
        q = r * (k[0] if k else 1); a = i * 2.1 + s; out += [F([(x + math.cos(a + t) * q * (1 + .10 * math.sin(3 * t + i)), y + math.sin(a + t) * q * (1 + .10 * math.cos(2 * t + i))) for t in [j * math.pi / 4 for j in range(8)]], "pelo", n=4), T([(x + math.cos(a + t) * q * (.74 - t * .11), y + math.sin(a + t) * q * (.74 - t * .11)) for t in (0, 1.1, 2.2, 3.3, 4.4)], "pelo", .5, 0)]
        if i % 2 == 0: out.append(T([(x + q * .1, y + q * .66), (x + q * .5, y + q * .44), (x + q * .66, y)], "pelo", .8, 3, .1, .1))
    return out
def sombrero(c="Trigo", cinta="Rojo colonial"):
    ala = F([(-24.6, 86.0), (-20, 91.6), (-8, 94.4), (6, 95.4), (18, 93.8), (26.6, 88.0), (25.4, 85.4), (15, 87.8), (2, 88.6), (-12, 87.0), (-22, 84.2)], c); copa = F([(-14.0, 92.4), (-13.4, 100), (-8, 106.4), (1.6, 108.4), (10.6, 106.0), (15.6, 99.6), (16.0, 92.8), (2, 95.2)], c)
    return [ala, copa, F([(-14.1, 92.2), (-13.8, 96.6), (1.6, 98.8), (15.9, 96.8), (16.0, 92.6), (2, 95.0)], cinta), *pelaje(ala["p"], 22, c, 8, 6, .5, (0, 0, 3), 5), *pelaje(copa["p"], 16, c, 82, 5, .5, (0, 3), 6), T([(-22.6, 85.4), (-10, 88.4), (4, 89.8), (18, 88.6), (25.4, 86.4)], c, .8, 0, .4, .4), O(12.4, 95.4, 2.0, 2.0, "Flor de guayacán", 2), *[O(12.4 + math.cos(a) * 2.6, 95.4 + math.sin(a) * 2.6, 1.7, 1.4, "Flor blanca", 3, math.degrees(a), 8) for a in (.3, 1.56, 2.8, 4.07, 5.3)]]


_corto = gorro((18.2, 82.4, 1), (15.2, 87.8), (9.6, 89.4), (3.6, 86.4, 1), (-.6, 90.0), (-5.0, 86.2), (-7.6, 81.8), (-9.2, 76.0, 1), (-12.0, 72.4))
_flequillo = gorro((18.8, 80.0, 1), (15.6, 84.6), (14.4, 82.6, 1), (10.8, 85.6), (8.4, 82.8, 1), (4.6, 85.6), (1.6, 82.6, 1), (-2.4, 85.4), (-5.6, 82.0, 1), (-8.4, 82.4), (-9.0, 74.6), (-10.6, 68.4, 1), (-12.8, 68.8))
_puntas = [(-10.4, 72.4, 1), (-14.0, 71.4), (-19.4, 73.4, 1), (-18.0, 78.0), (-23.4, 81.6, 1), (-19.4, 85.0), (-23.0, 91.6, 1), (-17.4, 92.6), (-18.6, 99.8, 1), (-11.6, 98.8), (-9.4, 106.6, 1), (-4.0, 102.4), (1.4, 109.0, 1), (4.6, 102.8), (12.0, 106.8, 1), (12.4, 100.0), (19.6, 99.6, 1), (17.6, 93.6), (22.4, 88.0, 1), (18.4, 87.4), (17.6, 82.6, 1), (13.4, 87.6), (11.2, 84.0, 1), (7.4, 88.6), (3.4, 83.4, 1), (.4, 88.6), (-3.6, 83.8, 1), (-6.0, 86.4), (-8.4, 80.4)]
_raya = gorro((19.0, 80.0, 1), (16.4, 86.0), (11.4, 90.4), (5.4, 93.4), (-.6, 89.4), (-5.4, 84.2), (-8.0, 78.4), (-9.0, 73.0, 1), (-12, 71))
_melena = [(-9.0, 58.4, 1), (-13.6, 56.6), (-19.6, 57.6), (-22.0, 61.6, 1), (-19.6, 66), (-19.4, 74), (-19.0, 84), (-16.4, 93), (-9.6, 99.8), (1, 103), (11, 101.4), (18.2, 95.4), (20.8, 86.6), (20.4, 76), (20.8, 67), (23.0, 61.4, 1), (18.6, 59.6), (15.8, 61.4), (17.6, 68), (18.4, 76), (17.4, 84), (12.6, 89.6), (6.4, 92.6), (-.6, 88.6), (-5.6, 82.6), (-8.0, 75), (-8.0, 66)]
PEINADOS = {
    "nino": {
        "corto": ("Corto", ["Barro viejo", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(68)], "pelo": [*cabello(_corto, n=26, s=2), *OREJA]}),
        "flequillo": ("Flequillo", ["Mostaza", "Barro viejo", "Caoba-", "Carbón-"], {"pelo_atras": [nuca(66)], "pelo": cabello(_flequillo, n=30, s=3)}),
        "rizado": ("Rizado", ["Barro viejo", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(68)], "pelo": [F(gorro((18.6, 84), (12, 88), (4, 88), (-4, 85.6), (-8.4, 80), (-9.6, 73.6)), "pelo"), *bucles([(-13.4, 72.4, .7), (-16.4, 76.4, .85), (-18.2, 82.0), (-18.0, 88.2), (-14.6, 93.8), (-9.4, 98.2, 1.05), (-3.0, 100.8, 1.1), (4.0, 101.4, 1.1), (10.6, 99.6, 1.05), (16.0, 95.6), (19.2, 90.2, .95), (18.8, 85.0, .7), (-11.8, 79.6, .8), (-12.4, 85.6), (-9.0, 90.8), (-3.0, 93.4), (4.0, 94.6), (10.6, 92.6, .95), (15.2, 88.6, .75), (-7.0, 84.4, .66), (-2.4, 87.0, .7), (3.2, 88.2, .7), (8.6, 87.6, .66)]), *OREJA]}),
        "puntas": ("Alborotado", ["Caoba", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(67)], "pelo": [*cabello(_puntas, (0, 94), 40, 4), *[T(l, "pelo", .5, 0) for l in ([(-6, 105), (-12, 110)], [(6, 104), (9, 111)], [(15, 101), (22, 104)], [(-19, 90), (-26, 91)])], *OREJA]}),
        "gorra": ("Con sombrero", ["Barro viejo", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(66)], "pelo": [*cabello([(-9.4, 70, 1), (-14, 69.6), (-17.6, 74.6), (-18.2, 83), (-14, 90), (0, 91), (14, 91), (18.6, 87.4), (18.2, 80.4, 1), (15.2, 85.6), (12.0, 82.8, 1), (7.6, 87.0), (3.4, 83.0, 1), (-1.4, 87.0), (-5.6, 83.0, 1), (-8.4, 79.6)], (0, 92), 22, 5, ()), *OREJA, *sombrero()]}),
    },
    "nina": {
        "coletas": ("Coletas", ["Barro viejo", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [*cabello([(14, 76), (20, 77.6), (26, 73), (28.6, 64), (26.6, 55, 1), (23.4, 59), (20.6, 54.4, 1), (19.4, 62), (16.6, 69)], (17, 76), 10, 6, ()), nuca(66)], "pelo": [*cabello(_raya, (5.4, 97), 28, 7), *cabello([(-14.2, 74.6), (-20.4, 76.0), (-26.4, 71.4), (-29.0, 61.6), (-27.8, 51.4, 1), (-24.0, 55.6), (-20.8, 49.6, 1), (-18.0, 56.6), (-14.6, 53.6, 1), (-14.0, 62), (-13.4, 69)], (-15, 74), 14, 8, ((-25, 69),)), O(-14.6, 74.6, 2.8, 2.4, "Coral"), O(17.6, 76, 2.0, 2.2, "Coral"), *OREJA]}),
        "trenzas": ("Trenzas", ["Mostaza", "Barro viejo", "Caoba-", "Carbón-"], {"pelo_atras": [nuca(66)], "pelo": []}),
        "melena": ("Melena", ["Caoba", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [F([(-12, 60), (12, 61), (17, 70), (16, 90), (0, 98), (-16, 90), (-18, 70)], "pelo", 0)], "pelo": [*cabello(_melena, (5.4, 97), 44, 9), F([(-16.8, 88.8), (-11.0, 94.8), (-9.4, 93.0), (-15.4, 86.8)], "Flor de guayacán"), *OREJA]}),
        "afro": ("Rizado con diadema", ["Barro viejo", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [O(-1.5, 84, 25, 23, "pelo"), *bucles([(24.4 * math.cos(a) - 1.5, 84 + 22.4 * math.sin(a)) for a in [math.radians(-42 + i * 264 / 15) for i in range(16)]] + [(-17, 68), (-19, 76), (-18, 86), (-13, 94), (-4, 99), (6, 99.6), (15, 94)], 5.4)], "pelo": [*bucles([(-12.6, 72, .8), (-14.8, 78), (-14.8, 84.6), (-12.4, 90.6), (-10.6, 80.4, .7), (-9.0, 86.0, .75)], 4.2), F([(-13.8, 87.2), (-9.0, 93.2), (0, 96.4), (9.6, 95.2), (17.2, 89.8), (18.4, 86.0), (12, 90.4), (2, 92.0), (-6.4, 89.2), (-12.0, 83.4)], "Rosa nenúfar"), *bucles([(-6.6, 86.2, .6), (-1.8, 88.8, .62), (3.8, 89.8, .62), (9.4, 89.0, .6), (14.4, 86.4, .55)], 4.0), O(13.6, 93.2, 2.6, 2.6, "Flor de guayacán", 2), *[O(13.6 + math.cos(a) * 3.2, 93.2 + math.sin(a) * 3.2, 2.1, 1.7, "Flor blanca", 3, math.degrees(a), 8) for a in (.3, 1.56, 2.8, 4.07, 5.3)]]}),
        "mono": ("Moño", ["Caoba", "Caoba", "Carbón-", "Carbón-"], {"pelo_atras": [*cabello([(-9, 99), (-13.4, 101), (-14.0, 107), (-9.4, 112.4), (-2.6, 113.2), (3.4, 109.6), (4.0, 103.4), (-1, 100)], (-5, 101), 12, 10, ((-9, 108),)), nuca(67)], "pelo": [*cabello(gorro((18.8, 81.0, 1), (16.2, 86.2), (11.0, 89.6), (4.0, 90.2), (-2.4, 88.0), (-6.6, 83.2), (-8.6, 76.4), (-9.4, 68.2, 1), (-11.0, 72)), (-4, 99), 30, 11), F([(-10.4, 99.6), (-3.4, 102.0), (2.8, 101.8), (2.4, 99.4), (-3.4, 99.4), (-9.8, 97.4)], "Turquesa"), *OREJA]}),
    },
}
def _ajusta(q): return mueve(q, dy=10.38, kx=.94, ky=.90, ox=1)   # el cabello se dibujó sobre una cabeza más alta: se encoge hasta la nueva
def _trenza(x, s, d=0):
    q = []
    for i in range(5): y, k = 69 - i * 6.0, 1.25 - i * .10; a = x - .5 * s * i; q += [F([(a - 3.2 * k * s, y + 2.4 * k), (a - .2 * s, y + 3.2 * k), (a + 2.8 * k * s, y + .6 * k), (a + 1.6 * k * s, y - 2.8 * k), (a - .6 * s, y - 3.0 * k), (a - 2.8 * k * s, y - .4 * k)], "pelo"), T([(a - 2.4 * k * s, y + 1.6 * k), (a - .2 * s, y + .8 * k), (a + 1.2 * k * s, y - 2.0 * k)], "pelo", .5, 0), T([(a - .8 * s, y + 2.3 * k), (a + 1.3 * k * s, y + 1.0 * k)], "pelo", .8, 3, .1, .1)]
    a = x - 2.6 * s; return q + [F([(a - 1.6, 41.6), (a + 1.6, 41.6), (a + 2.8, 37.4), (a + .4, 33.4, 1), (a - 2.8, 37.4)], "pelo"), F([(a - 2.4, 43.4), (a + 2.2, 43.4), (a + 2.0, 40.8), (a - 2.2, 40.8)], "Flor de buganvilla")]
PEINADOS["nina"]["trenzas"][2]["pelo_atras"] = [*_trenza(17.0, -1), nuca(66)]
PEINADOS["nina"]["trenzas"][2]["pelo"] = [*cabello(_raya, (5.4, 97), 28, 12), *_trenza(-15.6, 1), *OREJA]


for _g in PEINADOS.values():
    for _k, (_n, _c, _p) in list(_g.items()): _g[_k] = (_n, _c, {k: [q if any(q is z for z in OREJA) else _ajusta(q) for q in v] for k, v in _p.items()})


# ---------- Ropa ----------
def manga(l, c, largo=1.0, holgura=1.0, puno=None):
    """La manga nace de la línea del hombro, sin bola, y sigue al brazo."""
    s, (sx, sy) = LADO[l], BRAZO[l][0]; h = holgura
    if largo <= .5: return [F([(sx - s * 3.4, sy + 3.1), (sx + s * .2, sy + 1.7), (sx + s * 3.0 * h, sy - 1.6), (sx + s * 4.9 * h, sy - 6.4), (sx + s * 2.0, sy - 7.9), (sx - s * 1.8, sy - 8.0), (sx - s * 2.8, sy - 3)], c), T([(sx + s * 4.5 * h, sy - 5.7), (sx + s * 1.8, sy - 6.9), (sx - s * 1.7, sy - 7.0)], c, .45, 0)]
    q = curva(BRAZO[l], 6, False); q = q[:max(4, round(len(q) * largo))][2:]; w = [6.9 * h - i * (1.5 * h) / (len(q) - 1) for i in range(len(q))]; q = [(x, y, k) for (x, y), k in zip(q, w)][::3] + ([] if (len(q) - 1) % 3 == 0 else [(*q[-1], w[-1])])
    out = [F([(sx - s * 3.4, sy + 3.1), (sx + s * .2, sy + 1.7), *[(x + s * k / 2, y) for x, y, k in q], *[(x - s * k / 2, y) for x, y, k in q[::-1]]], c)]; x, y = BRAZO[l][2]; out += [T([(x - 2.4, y + 1.2), (x - .2, y + .2), (x + 1.6, y + 1.0)], c, .5, 0), T([(x + 2.4, y - 1.0), (x + .4, y - 1.6)], c, .45, 0)]
    if puno: x, y, k = q[-1]; k = k / 2 + .4; out.append(F([(x - k, y + 1.5), (x, y + 1.7), (x + k, y + 1.5), (x + k, y - .9), (x, y - 1.2), (x - k, y - .9)], puno))
    return out
def pernera(l, c, hasta=5.0, ancho=1.0, vuelta=None):
    x = PIERNA[l][-1][0]; e = [p for p in PIERNA[l] if p[1] > hasta + 3]; a, b = PIERNA[l][len(e) - 1:len(e) + 1] if len(e) < 5 else PIERNA[l][-2:]; x = a[0] + (b[0] - a[0]) * (a[1] - hasta) / (a[1] - b[1]); e.append((x, hasta)); w = [9.4, 8.8 * ancho, 7.8 * ancho, 7.2 * ancho] if hasta < 18 else [9.6, 10.2 * ancho, 10.9 * ancho]; out = [tubo(e, w, c)]
    if hasta < 18: out += [T([(x - 2.6, 21.6), (x - .4, 20.8), (x + 1.6, 21.6)], c, .5, 0), T([(x + 3.0, 19.0), (x + .8, 18.4)], c, .45, 0)]
    if vuelta: h = w[-1] / 2 + .4; out.append(F([(x - h, hasta + 2.6), (x, hasta + 2.9), (x + h, hasta + 2.6), (x + h, hasta - .2), (x, hasta - .5), (x - h, hasta - .2)], vuelta))
    return out
def media(l, c, alto=14, raya=None): x = PIERNA[l][-1][0]; return [tubo([(x - .05 * LADO[l], alto), (x, 9), (x, 4)], [7.0 if alto > 16 else 6.6, 6.0, 4.9], c)] + ([T([(x - 2.9, alto - 2.2), (x + 2.9, alto - 2.2)], raya, .9, 1, 1, 1)] if raya else [])
def suela(x, L, c, m, alto=2.2): return F([(x - 3.9, alto), (x + 1, alto - .1), (x + L - .6, alto + .1), (x + L + .5, alto * .55), (x + L - .3, .1), (x + 1, 0), (x - 3.4, 0), (x - 4.3, alto * .5)], c, m)
def tenis(l, c, cordon="Flor blanca"):
    x, L = PIERNA[l][-1][0], PUNTA[l]; return [F([(x - 3.1, 7.8), (x, 7.2), (x + 2.8, 7.7), (x + 3.7, 6.0), (x + L - 1.5, 5.0), (x + L, 3.2), (x + L - .2, 1.2), (x - 3.4, 1.2), (x - 3.9, 4.2)], c), F([(x + L - 2.6, 4.9), (x + L - 1.0, 4.6), (x + L + .1, 3.0), (x + L - .2, 1.6), (x + L - 2.9, 1.6)], "Flor crema", 2), suela(x, L, "Flor crema", 2), *[T([(x + a, 6.3 - a * .42), (x + a + 1.8, 7.0 - a * .5)], cordon, .75, 2, 1, 1) for a in (1.0, 2.6)]]
def botas(l, c, suela_="Caoba", alto=15): x, L = PIERNA[l][-1][0], PUNTA[l] + .3; return [F([(x - 3.9, alto), (x + 3.7, alto), (x + 3.3, 9.0), (x + 4.2, 6.4), (x + L - 1.4, 5.2), (x + L + .2, 3.4), (x + L, 1.2), (x - 3.4, 1.2), (x - 3.9, 5)], c), suela(x, L, suela_, 1, 2.0), F([(x - 4.3, alto + .8), (x, alto + 1.1), (x + 4.1, alto + .8), (x + 4.0, alto - 1.8), (x, alto - 1.5), (x - 4.2, alto - 1.8)], c, 3), T([(x - 2.0, alto - 4), (x - 2.2, 6)], c, .9, 3, .2, .1)]


CAMISA = [(-3, 57.6), (-5.8, 56.4), (-7.8, 53.6), (-8.0, 48), (-8.8, 41), (-10.0, 34), (-9.6, 31.6), (-1, 30.4), (8.6, 31.4), (9.2, 34), (8.4, 41), (7.2, 48), (6.8, 53.4), (4.8, 56.4), (2.6, 57.6), (-.2, 56.0)]
def camisa(c, k=1.0): return F([(x * k, y) for x, y in CAMISA], c)
def cuello(c): return [F([(-3.8, 58.4), (-.2, 55.8), (3.2, 58.2), (3.8, 56.6), (-.2, 53.6), (-4.6, 56.6)], c)]
def falda(c, y0=42, y1=21, w0=17, w1=28, x=-.8, ondas=6): return [F([(x - w0 / 2, y0), (x + w0 / 2, y0), (x + w0 / 2 + 2, y0 - 5), *[(x + w1 / 2 - w1 * i / ondas, y1 + (.9 if i % 2 else .1) + 2.0 * (2 * i / ondas - 1) ** 2) for i in range(ondas + 1)], (x - w0 / 2 - 2, y0 - 5)], c), *[T([(x + w0 * a, y0 - 2), (x + w1 * a * .84, (y0 + y1) / 2), (x + w1 * a * .97, y1 + 2)], c, .55, 0) for a in (-.36, -.14, .08, .3)], *[T([(x + w0 * a, y0 - 4), (x + w1 * a * .92, y1 + 4)], c, 1.2, 3, .05, .05) for a in (-.05, .4)]]
def rayas(c, ys): return [F([(-9.4, y + 1.3), (-1, y + .5), (7.8, y + 1.1), (7.7, y - 1.1), (-1, y - 1.7), (-9.3, y - .9)], c, 2) for y in ys]
def viste(piernas, brazos, torso, delante=()): return junta({"pierna" + l: piernas(l) for l in "ID"}, {"brazo" + l: brazos(l) for l in "ID"}, {"torso": grupo(torso, dy=4.6), "delante": grupo(delante, dy=4.6)})   # la ropa del torso se dibujó 4,6 más abajo
def flor(x, y, r, c, centro="Flor de guayacán", n=5): return [O(x + math.cos(a) * r, y + math.sin(a) * r, r * .82, r * .62, c, 2 if i % 2 else 3, math.degrees(a), 8) for i, a in enumerate([.3 + 2 * math.pi * i / n for i in range(n)])] + [O(x, y, r * .55, r * .55, centro, 2, 0, 8)]
def punto(c): return [T([(x - 1.3, y + .9), (x, y - .6), (x + 1.3, y + .9)], c, .6, 0) for j, y in enumerate((52, 47.6, 43.2, 38.8)) for x in (-6.6, -2.6, 1.4, 5.4)[j % 2:]]


ROPAS = {
    "nino": {
        "camiseta": ("Camiseta y bermuda", viste(lambda l: [*media(l, "Flor blanca", 12, "Rojo colonial"), *tenis(l, "Selva turquesa"), *pernera(l, "Añil", 24.5)], lambda l: manga(l, "Naranja rana", .36), [F([(-8.8, 36), (7.4, 36), (8.6, 30), (-.4, 28.2), (-9.6, 30)], "Añil"), camisa("Naranja rana"), *rayas("Flor crema", (49, 43, 37)), F([(-3.8, 58.4), (-.2, 56.2), (3.2, 58.2), (3.2, 56.6), (-.2, 54.6), (-4.2, 56.6)], "Rojo colonial")])),
        "overol": ("Overol", viste(lambda l: [*botas(l, "Rojo colonial"), *pernera(l, "Azul cobalto", 12, 1.02, "Teja azul vidriada")], lambda l: manga(l, "Flor de guayacán", .74, 1, "Mostaza"), [camisa("Flor de guayacán"), *cuello("Flor de guayacán"), F([(-7.6, 49.6), (5.8, 49.6), (6.4, 43), (8.0, 37), (8.8, 30), (-.4, 28.2), (-9.8, 30), (-9.4, 37), (-8.4, 43)], "Azul cobalto"), tubo([(-6.4, 49), (-5.8, 53), (-4.6, 57)], [2.8, 2.8, 2.6], "Azul cobalto"), tubo([(4.6, 49), (5.0, 53), (4.6, 57)], [2.6, 2.6, 2.4], "Azul cobalto"), O(-6.3, 48.6, 1.3, 1.3, "Flor de guayacán", 2), O(4.6, 48.6, 1.2, 1.2, "Flor de guayacán", 2), F([(-4.8, 45.6), (3.0, 45.6), (2.8, 40.4), (-.8, 39.4), (-4.6, 40.4)], "Teja azul vidriada", n=2), T([(-.6, 37), (-.4, 29)], "Azul cobalto", .5, 0)])),
        "sueter": ("Suéter y pantalón", viste(lambda l: [*botas(l, "Caoba", "Carbón", 9), *pernera(l, "Madera de portón", 7.4, 1.16)], lambda l: manga(l, "Selva jade", 1.0, 1.14, "Selva honda"), [F([(-9, 36), (7.4, 36), (8.6, 30), (-.4, 28.2), (-9.8, 30)], "Madera de portón"), camisa("Selva jade", 1.06), *punto("Selva jade"), F([(-10.2, 35.0), (-1, 33.8), (8.4, 34.8), (8.4, 31.2), (-1, 30.2), (-10.0, 31.4)], "Selva honda"), F([(-5.0, 60.4), (-.2, 58.2), (4.2, 60.2), (4.6, 56.4), (-.2, 53.8), (-5.8, 56.4)], "Selva honda"), *flor(-1.0, 45.5, 2.5, "Flor crema")])),
        "impermeable": ("Impermeable y botas", viste(lambda l: [*botas(l, "Selva turquesa", "Selva honda"), *pernera(l, "Teja pizarra", 14, .94)], lambda l: manga(l, "Flor de guayacán", 1.0, 1.2, "Mostaza"), [F([(-3.4, 57.8), (-7.6, 56.4), (-10.6, 53), (-10.4, 44), (-11.6, 34), (-13.4, 24), (-2, 22), (11.4, 23.6), (10.0, 34), (8.8, 44), (9.0, 53), (5.8, 56.4), (2.8, 57.8), (-.4, 56)], "Flor de guayacán"), T([(-.2, 55), (.6, 40), (1.4, 23)], "Flor de guayacán", .7, 0), *[O(3.2, y, 1.2, 1.2, "Flor crema", 2) for y in (49, 41, 33)], F([(-9.4, 37), (-4.4, 37), (-4.6, 31.6), (-9.8, 31.6)], "Mostaza", n=2)], [F([(-6.8, 58.0), (-11.0, 60.4), (-13.2, 56.4), (-10.0, 52.2), (-3.2, 51.0), (4.2, 52.2), (7.4, 56.2), (5.2, 58.6), (-.2, 55.6)], "Flor de guayacán"), T([(-10.8, 57.6), (-5.0, 54.6), (.4, 53.8), (5.8, 55.8)], "Flor de guayacán", .55, 0)])),
    },
    "nina": {
        "vestido": ("Vestido", viste(lambda l: [*media(l, "Flor crema", 15), *botas(l, "Barro", "Caoba", 9)], lambda l: manga(l, "Coral", .38, 1.18), [*falda("Coral", 43, 19, 15, 30), *[O(x, y, 1.1, 1.1, "Flor crema", 2) for x, y in ((-9, 29), (-3.6, 35), (1.4, 27), (5.6, 34), (10.0, 26), (-5.6, 23), (4.4, 22), (-12.0, 23.4))], F([(x * .95, max(y, 41)) for x, y in CAMISA], "Coral"), F([(-8.0, 44.0), (-1, 42.8), (6.8, 43.8), (6.9, 40.6), (-1, 39.6), (-8.2, 40.8)], "Granate"), F([(-6.2, 57.6), (-.6, 55.4), (-.8, 51.8), (-5.2, 51.4), (-8.0, 54)], "Flor crema"), F([(-.6, 55.4), (4.8, 57.4), (6.6, 54.6), (5.0, 51.8), (.4, 51.8)], "Flor crema")])),
        "jardinera": ("Jardinera", viste(lambda l: [*media(l, "Flor blanca", 14, "Coral"), *tenis(l, "Coral")], lambda l: manga(l, "Flor de guayacán", .40, 1.16), [camisa("Flor de guayacán"), *falda("Azul cobalto", 42, 21, 16, 27), F([(-7.0, 50), (5.2, 50), (6.8, 40), (-8.4, 40)], "Azul cobalto", n=3), tubo([(-6.0, 49.6), (-5.6, 53), (-4.6, 57)], [2.6, 2.6, 2.4], "Azul cobalto"), tubo([(4.2, 49.6), (4.8, 53), (4.6, 57)], [2.4, 2.4, 2.2], "Azul cobalto"), O(-5.8, 49.2, 1.2, 1.2, "Flor blanca", 2), O(4.0, 49.2, 1.1, 1.1, "Flor blanca", 2), T([(-8.6, 41), (-1, 40), (7.0, 41)], "Azul cobalto", .6, 0), *flor(-1.0, 45.4, 2.1, "Flor blanca")])),
        "sueter": ("Suéter y falda", viste(lambda l: [*media(l, "Flor blanca", 19), *tenis(l, "Selva turquesa")], lambda l: manga(l, "Selva turquesa", 1.0, 1.14, "Selva honda"), [*falda("Mostaza", 38, 22, 17, 25), camisa("Selva turquesa", 1.05), *punto("Selva turquesa"), F([(-10.0, 35.0), (-1, 33.8), (8.2, 34.8), (8.2, 31.6), (-1, 30.6), (-9.8, 31.8)], "Selva honda"), F([(-5.0, 60.4), (-.2, 58.2), (4.2, 60.2), (4.6, 56.2), (-.2, 53.6), (-5.8, 56.2)], "Selva honda")])),
        "abrigo": ("Capa de lluvia", viste(lambda l: [*media(l, "Flor crema", 17), *botas(l, "Flor de guayacán", "Mostaza", 13)], lambda l: manga(l, "Rojo colonial", 1.0, 1.2, "Granate"), [F([(-3.4, 57.8), (-7.8, 56.4), (-10.8, 53), (-9.6, 45), (-11.4, 34), (-15.4, 21), (-7, 18.6), (1, 18.2), (13.6, 20.6), (10.2, 34), (8.2, 45), (9.2, 53), (5.8, 56.4), (2.8, 57.8), (-.4, 56)], "Rojo colonial"), T([(-.2, 55), (.8, 40), (1.8, 19)], "Rojo colonial", .7, 0), *[O(3.4, y, 1.3, 1.3, "Flor de guayacán", 2) for y in (49, 42, 35)], T([(-8.0, 40), (-9.4, 30), (-11.6, 22)], "Rojo colonial", .55, 0), T([(6.6, 38), (8.0, 29), (10.0, 22)], "Rojo colonial", .55, 0)], [F([(-6.8, 58.0), (-11.0, 60.4), (-13.2, 56.4), (-10.0, 52.2), (-3.2, 51.0), (4.2, 52.2), (7.4, 56.2), (5.2, 58.6), (-.2, 55.6)], "Rojo colonial"), T([(-10.8, 57.6), (-5.0, 54.6), (.4, 53.8), (5.8, 55.8)], "Rojo colonial", .55, 0)])),
    },
}


# ---------- Hoja que sirve de paraguas ----------
def _paraguas():
    arriba = F([(-62, 112), (-50, 126), (-24, 140), (8, 147), (38, 142), (64, 128), (80, 110, 1), (58, 112), (30, 114), (4, 113), (-24, 108), (-46, 106)], "Selva hoja"); abajo = F([(-62, 112), (-46, 106), (-24, 108), (4, 113), (30, 114), (58, 112), (80, 110, 1), (62, 103), (40, 101), (22, 95, 1), (8, 99), (-12, 95), (-32, 97), (-52, 102)], "Selva honda"); o = (6, 112)
    ner = [T([o, (o[0] + dx * .55, o[1] + dy * .62), (o[0] + dx, o[1] + dy)], "Selva hoja", 1.1, 3, .5, .1) for dx, dy in ((-54, 8), (-36, 22), (-8, 31), (22, 28), (46, 18))] + [T([o, (o[0] + dx * .5, o[1] + dy * .6), (o[0] + dx, o[1] + dy)], "Selva honda", .9, 3, .5, .1) for dx, dy in ((-50, -7), (-26, -13), (10, -12), (34, -9), (60, -4))]
    gotas = [q for x, y in ((-34, 122), (-6, 137), (28, 133), (52, 121)) for q in (O(x, y, 2.4, 2.0, "Menta de claro", 2, 0, 10), O(x + .6, y + .6, .8, .7, "Flor blanca", 3, 0, 6))]
    return {"hoja_atras": [arriba, abajo, *ner[:5], *ner[5:], *pelaje(arriba["p"], 26, "Selva hoja", 25, 9, .8, (3, 1, 3), 7), *pelaje(abajo["p"], 14, "Selva honda", 5, 9, .8, (2, 0), 8), *gotas], "tallo": [tubo([(5.6, 113), (8.6, 84), (7.6, 62), (6.8, 49), (5.6, 36)], [3.0, 2.6, 2.5, 2.4, 2.2], "Selva jade"), T([(6.2, 108), (8.8, 82), (7.8, 56)], "Selva jade", .7, 3, .1, .1)]}


# ---------- Poses del niño ----------
_sienta = {"piernaI": {"r": 62}, "rodillaI": {"r": -58, "ra": 3}, "piernaD": {"r": 74}, "rodillaD": {"r": -64, "ra": -3}}
POSES = {
    "quieto": ("De pie", "normal", {"cuerpo": {"sya": .008}, "cabeza": {"ra": 1.6, "d": .25}, "brazoI": {"r": -13, "ra": 1.6}, "codoI": {"r": 24}, "brazoD": {"r": 5, "ra": -1.6}, "codoD": {"r": 20}, "piernaD": {"r": 4.5}, "piernaI": {"r": -3.5}, "coleta": {"ra": 1.6}}),
    "feliz": ("Celebra", "feliz", {"raiz": {"y": 2.4, "ya": 2.4, "n": 2, "d": -.25}, "cuerpo": {"r": 2, "ra": 1}, "cabeza": {"r": 3, "ra": 2}, "brazoI": {"r": -112, "ra": 7, "n": 2}, "codoI": {"r": -14}, "brazoD": {"r": 112, "ra": -7, "n": 2}, "codoD": {"r": 16}, "piernaI": {"r": -10, "ra": 3, "n": 2}, "rodillaI": {"r": -10}, "piernaD": {"r": 10, "ra": -3, "n": 2}, "rodillaD": {"r": -6}, "coleta": {"r": -5, "ra": 5, "n": 2}}),
    "triste": ("Triste", "triste", {"cuerpo": {"r": -3, "sya": .006}, "cabeza": {"r": -9, "ra": 1.2, "x": .6, "y": -1}, "brazoI": {"r": 3}, "codoI": {"r": 10}, "brazoD": {"r": 3}, "codoD": {"r": 8}, "coleta": {"r": 4}}),
    "camina": ("Camina", "normal", {"raiz": {"y": -.4, "ya": .7, "n": 4, "d": .1}, "cuerpo": {"r": -3, "ra": .8, "n": 2}, "cabeza": {"r": 2, "ra": -1, "n": 2}, "piernaI": {"ra": 25, "n": 2}, "rodillaI": {"r": -16, "ra": 14, "n": 2, "d": -.25}, "piernaD": {"ra": -25, "n": 2}, "rodillaD": {"r": -16, "ra": -14, "n": 2, "d": -.25}, "brazoI": {"ra": -26, "n": 2}, "codoI": {"r": 24}, "brazoD": {"ra": 26, "n": 2}, "codoD": {"r": 24}, "coleta": {"r": -5, "ra": 3, "n": 2}}),
    "habla": ("Habla", "habla", {"cuerpo": {"ra": .8}, "cabeza": {"r": -1, "ra": 2}, "brazoI": {"r": -10, "ra": 1.4}, "codoI": {"r": 24}, "brazoD": {"r": 48, "ra": 6}, "codoD": {"r": 48}, "piernaD": {"r": 3}, "boca": {"sy": .78, "sya": .30, "n": 6}, "coleta": {"ra": 1.6}}),
    "ofrece": ("Ofrece algo", "tierna", {"cuerpo": {"r": -4, "ra": .6}, "cabeza": {"r": -3, "ra": 1.2}, "brazoI": {"r": 44, "ra": 1.5}, "codoI": {"r": 36}, "brazoD": {"r": 48, "ra": 1.5}, "codoD": {"r": 32}, "piernaD": {"r": 5}, "piernaI": {"r": -3}, "coleta": {"r": 3}}),
    "piensa": ("Se asombra", "sorpresa", {"cuerpo": {"ra": .5}, "cabeza": {"r": 5, "ra": 1.6}, "brazoI": {"r": 26}, "codoI": {"r": 124, "ra": 2}, "brazoD": {"r": 10}, "codoD": {"r": 30}, "piernaD": {"r": 3}, "coleta": {"r": -3}}),
    "duerme": ("Duerme", "dormida", {"raiz": {"r": 84, "x": 40, "y": 10}, "cuerpo": {"sya": .012}, "cabeza": {"r": -4, "ra": .8}, "brazoI": {"r": -16}, "codoI": {"r": 60, "ra": 1.2}, "brazoD": {"r": -22}, "codoD": {"r": 20, "ra": 1.2}, "piernaI": {"r": 46}, "rodillaI": {"r": -100}, "piernaD": {"r": 24}, "rodillaD": {"r": -80}, "coleta": {"r": 5}}),   # boca arriba, con las rodillas dobladas y las manos en la barriga
    "monta": ("Va montado", "normal", {"raiz": {"y": -34, "ya": 1.2, "n": 1}, "cuerpo": {"r": -2, "ra": 1.2, "d": .2}, "cabeza": {"r": 3, "ra": 1.6, "d": .3}, "brazoI": {"r": 26, "ra": 2}, "codoI": {"r": 34}, "brazoD": {"r": 34, "ra": 2}, "codoD": {"r": 26}, "coleta": {"r": -3, "ra": 2.4}, **_sienta}),
    "hoja": ("Bajo una hoja", "normal", {"cuerpo": {"sya": .006}, "cabeza": {"ra": 1.4, "d": .25}, "hoja": {"ra": 1.6, "d": .1}, "brazoI": {"r": 30}, "codoI": {"r": 62}, "brazoD": {"r": 2}, "codoD": {"r": 24}, "piernaD": {"r": 3}, "piernaI": {"r": -2}, "coleta": {"ra": 1.4}}),
    "monta_hoja": ("Montado bajo una hoja", "feliz", {"raiz": {"y": -34, "ya": 1.2, "n": 1}, "cuerpo": {"r": -2, "ra": 1.0, "d": .2}, "cabeza": {"r": 2, "ra": 1.4, "d": .3}, "hoja": {"r": 9, "ra": 1.8, "d": .1, "x": -7}, "brazoI": {"r": 32}, "codoI": {"r": 60}, "brazoD": {"r": 30}, "codoD": {"r": 26}, "coleta": {"r": -3, "ra": 2}, **_sienta}),
}
MANOS = {"feliz": ("abierta", "abierta"), "camina": ("puno", "puno"), "habla": ("suelta", "abierta"), "ofrece": ("abierta", "abierta"), "piensa": ("puno", "suelta"), "monta": ("puno", "puno"), "hoja": ("puno", "suelta"), "monta_hoja": ("puno", "puno")}
def manos(pose): return {"brazo" + l: mano(l, t) for l, t in zip("ID", MANOS.get(pose, ("suelta", "suelta")))}
PIELES = {"clara": ("Clara", "Flor melocotón~"), "trigueña": ("Trigueña", "Durazno~"), "morena": ("Morena", "Barro viejo~"), "oscura": ("Oscura", "Caoba~")}
AMIGOS, SECUNDARIOS, OBJETOS = {}, {}, {}


CELDAS = {"protagonistas": [170, 180, 30, 3], "amigos": [350, 230, 16, 3], "secundarios": [70, 140, 6, 4], "objetos": [72, 60, 8, 6]}   # ancho, alto, lo que queda bajo el origen y píxeles por unidad


def mide(q, pose, clip):
    """Hasta dónde llega un cuerpo en una pose, contando el vaivén: izquierda, derecha y arriba."""
    from cuentos_movimientos import evaluar
    xs, ys = [], []
    for i in range(24):
        B = matrices({"padres": PADRES}, q["huesos"], evaluar(clip, i / 24), 0)
        for c in q["capas"]:
            for g in (q["piezas"], q["caras"][pose["cara"]]):
                for f in g.get(c["n"], []): v = [pt(B[c["h"]], *p) for p in f["p"]]; xs += [p[0] for p in v]; ys += [p[1] for p in v]
    return [round(min(xs)), round(max(xs)), round(max(ys))]


GRANDE = 1.055
def _crece(d): return {k: ([mueve(q, kx=GRANDE, ky=GRANDE, ox=1.5, oy=102) for q in v] if k in ("pelo_atras", "cabeza", "ojos", "boca", "pelo", "frente") else v) for k, v in d.items()}
def _huesos(): return {h: (tuple(round(o + (a - o) * GRANDE, 2) for a, o in zip(p, (1.5, 102))) if h in ("cabeza", "ojos", "boca", "coleta") else p) for h, p in NINO.items()}


def main():
    P = {n: d["tonos"] for n, d in json.load(open(os.path.join(AQUI, "paleta.json"))).items()}; usados = {"tinta", "Añil"}
    def anota(d):
        for v in d.values():
            for q in v: usados.add(q["c"])
        return {k: v for k, v in d.items() if v}
    def cuerpo(d): return {**d, "piezas": anota(d["piezas"]), "caras": {e: anota(q) for e, q in d["caras"].items()}}
    pro = {g: {"huesos": _huesos(), "capas": capas(), "base": anota(_crece(base())), "caras": {e: anota(_crece(cara(e, g == "nina"))) for e in EXPRESIONES}, "ropas": {k: {"nombre": n, "piezas": anota(p)} for k, (n, p) in ROPAS[g].items()}, "peinados": {k: {"nombre": n, "colores": dict(zip(PIELES, c)), "piezas": anota(_crece(p))} for k, (n, c, p) in PEINADOS[g].items()}} for g in ("nino", "nina")}
    ex = {k: anota({**(_paraguas() if "hoja" in k else {}), **manos(k)}) for k in POSES}; zo = {k: v["hojas"] for k, v in json.load(open(os.path.join(AQUI, "zonas.json"))).items() if "hojas" in v}
    D = {"bucle": 2.0, "padres": PADRES, "pieles": {k: {"nombre": n, "color": c} for k, (n, c) in PIELES.items()}, "protagonista": pro, "amigos": {k: {**d, "cuerpos": {c: cuerpo(q) for c, q in d["cuerpos"].items()}, "asiento": d["cuerpos"][d["poses"]["camina"]["cuerpo"]]["asiento"]} for k, d in AMIGOS.items()}, "secundarios": {k: cuerpo(d) for k, d in SECUNDARIOS.items()},
         "objetos": {k: {"nombre": n, "formas": anota({"x": q})["x"]} for k, (n, q) in OBJETOS.items()}, "poses": {k: {"nombre": n, "cara": e, "huesos": h, **({"extra": ex[k]} if k in ex else {})} for k, (n, e, h) in POSES.items()}, "zonas": zo, "celdas": CELDAS}
    import cuentos_movimientos
    cuentos_movimientos.preparar(D)
    for nombre, amigo in D["amigos"].items(): amigo["mide"] = {p: mide(amigo["cuerpos"][q["cuerpo"]], q, D["movimientos"][nombre][p]["pistas"]) for p, q in amigo["poses"].items()}
    for g in PEINADOS.values():
        for _, c, _ in g.values(): usados |= set(c)
    usados |= {c for _, c in PIELES.values()} | {d[k] for d in SECUNDARIOS.values() for k in ("piel", "pelo")}
    D["colores"] = {c: tonos(c, P) for c in sorted(usados - {"piel", "pelo"})}; ruta = os.path.join(AQUI, "gigantes.json"); json.dump(D, open(ruta, "w"), ensure_ascii=False, separators=(",", ":"))
    n = len(PIELES) * sum(len(PEINADOS[g]) * len(ROPAS[g]) for g in PEINADOS); assert n == 160; print("protagonistas", n, "| amigos", len(AMIGOS), "| pequeños", len(SECUNDARIOS), "| objetos", len(OBJETOS), "| poses", len(POSES), "| colores", len(D["colores"]), "| KB", os.path.getsize(ruta) // 1024)


if __name__ == "__main__":
    import gigantes, gigantes_mas; gigantes.main()   # el mismo módulo que rellena gigantes_mas
