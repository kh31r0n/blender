"""Personajes de los cuentos de 7 a 10 años, dibujados con contornos curvos en vista de tres cuartos, mirando a la derecha.

    python3 mayores.py          # escribe mayores.json

Unidades: un niño mide 120; x a la derecha, y hacia arriba, origen entre los pies. Las formas van en coordenadas de reposo y cada
capa sigue a un hueso; brazos y piernas se doblan entre dos (ver trazo.py).

Todo se dibuja sobre un mismo patrón (cuello en 95,5, cadera en 58) y `talla` le da a cada personaje sus proporciones: un niño de
8 a 10 años mide unas 3,8 cabezas (TALLAS). El rostro y las manos son los de rostro.py, comunes a los tres libros.
"""
import json, math, os
from collections import namedtuple
from trazo import *
from rostro import *
import rostro

AQUI = os.path.dirname(os.path.abspath(__file__))

# ---------- Esqueleto ----------
PADRES = {"raiz": None, "cuerpo": "raiz", "piernaI": "raiz", "rodillaI": "piernaI", "piernaD": "raiz", "rodillaD": "piernaD", "cabeza": "cuerpo", "ojos": "cabeza", "boca": "cabeza", "coleta": "cabeza",
          "brazoI": "cuerpo", "codoI": "brazoI", "brazoD": "cuerpo", "codoD": "brazoD", "cola": "cuerpo"}
NINO = {"raiz": (0, 0), "cuerpo": (-.5, 58), "piernaI": (-4.1, 58), "rodillaI": (-4.5, 32), "piernaD": (3.5, 58), "rodillaD": (4.1, 32), "cabeza": (-.8, 95.5), "ojos": (3.6, 105), "boca": (3.8, 98.6), "coleta": (-9, 106),
        "brazoI": (-7.4, 87.2), "codoI": (-9.8, 76.2), "brazoD": (5.9, 87.2), "codoD": (8.0, 76.2)}
# De atrás hacia delante. I es el lado de la cámara; D, el de atrás.
def capas(cod, rod): return [
    {"n": "pelo_atras", "h": "coleta"}, {"n": "brazoD", "h": "brazoD", "h2": "codoD", "corte": cod, "ancho": 3.4}, {"n": "cola", "h": "cola"}, {"n": "piernaD", "h": "piernaD", "h2": "rodillaD", "corte": rod, "ancho": 4.5},
    {"n": "piernaI", "h": "piernaI", "h2": "rodillaI", "corte": rod, "ancho": 4.5}, {"n": "torso", "h": "cuerpo"}, {"n": "cabeza", "h": "cabeza"}, {"n": "ojos", "h": "ojos"}, {"n": "boca", "h": "boca"}, {"n": "pelo", "h": "cabeza"},
    {"n": "frente", "h": "cabeza"}, {"n": "delante", "h": "cuerpo"}, {"n": "brazoI", "h": "brazoI", "h2": "codoI", "corte": cod, "ancho": 3.4}]


# ---------- Tallas ----------
DE_CABEZA = ("cabeza", "ojos", "boca", "pelo", "pelo_atras", "frente")
# Respecto al patrón: ancho del cuerpo, alto de las piernas y del torso, tamaño de la cabeza (ancho, alto), lo que se hunde en los hombros y tamaño de las manos
Talla = namedtuple("Talla", "ancho piernas torso cabeza hunde mano")
TALLAS = {"nino": Talla(1.14, .86, .96, (1.21, 1.19), 2.6, 1.10)}
PIE = 7   # por debajo no se estira ni se aplasta: el zapato conserva su forma
def alto(y, t): return y if y < PIE else PIE + (y - PIE) * (58 * t.piernas - PIE) / (58 - PIE) if y < 58 else 58 * t.piernas + (y - 58) * t.torso
def _lleva(q, t):
    """Una forma del cuerpo a la talla t. Las pequeñas (botones, flores) se mueven enteras para no quedar chafadas."""
    xs, ys = zip(*q["p"]); a, b = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; k = min(t.ancho, 1.25)
    if max(max(xs) - min(xs), max(ys) - min(ys)) < 4.4: return {**q, "p": red([(a * t.ancho + (x - a) * k, alto(b, t) + (y - b) * k) for x, y in q["p"]])}
    return {**q, "p": red([(x * t.ancho, alto(y, t)) for x, y in q["p"]])}
def talla(piezas, t):
    """Lleva las piezas del patrón a las proporciones t: el cuerpo se ensancha y se acorta por tramos, y la cabeza crece desde el cuello."""
    cx, cy = NINO["cabeza"]; (kx, ky), dx, dy = t.cabeza, cx * t.ancho - cx, alto(cy, t) - cy - t.hunde
    return {n: grupo(fs, dx=dx, dy=dy, kx=kx, ky=ky, ox=cx, oy=cy) if n in DE_CABEZA else [_lleva(q, t) for q in fs] for n, fs in piezas.items()}
def manos(pose, t): return {"brazo" + l: grupo(rostro.mano(k), dx=EJE_BRAZO[l][-1][0] * t.ancho, dy=alto(EJE_BRAZO[l][-1][1], t), kx=t.mano, ky=t.mano) for l, k in zip("ID", MANOS.get(pose, ("suelta", "suelta")))}
def huesos_de(t):
    cx, cy = NINO["cabeza"]; (kx, ky) = t.cabeza
    return {k: ((round(cx * t.ancho + (x - cx) * kx, 2), round(alto(cy, t) - t.hunde + (y - cy) * ky, 2)) if k in ("cabeza", "ojos", "boca", "coleta") else (round(x * t.ancho, 2), round(alto(y, t), 2))) for k, (x, y) in NINO.items()}
def capas_de(t): return capas(round(alto(76.2, t), 2), round(alto(32, t), 2))


# ---------- Cuerpo ----------
EJE_BRAZO = {"I": [(-7.4, 87.2), (-9.0, 81.6), (-9.8, 76.2), (-10.1, 70.4), (-9.8, 64.6)], "D": [(5.9, 87.2), (7.2, 81.6), (8.0, 76.2), (8.4, 70.4), (8.4, 64.6)]}
EJE_PIERNA = {"I": [(-4.1, 60), (-4.4, 46), (-4.5, 32), (-4.7, 18), (-4.7, 5)], "D": [(3.5, 60), (3.9, 46), (4.1, 32), (4.4, 18), (4.5, 5)]}
LADO = {"I": -1, "D": 1}


def brazo(l, c="piel"): return tubo([(EJE_BRAZO[l][0][0] + LADO[l] * .7, 84.8), *EJE_BRAZO[l][1:]], [4.9, 5.0, 4.4, 4.1, 3.2], c, tapa=True)
def pierna(l, c="piel"):
    """Muslo lleno, rodilla marcada, gemelo por detrás y tobillo fino."""
    x = EJE_PIERNA[l][-1][0]; return tubo([EJE_PIERNA[l][0], (EJE_PIERNA[l][1][0], 47), (x + .5, 33), (x - .35, 23), (x - .1, 13), (x, 5)], [9.6, 8.6, 6.2, 6.7, 5.0, 3.9], c)
def _cara(qs): return grupo(qs, kx=.70, ky=.77, ox=1.65, oy=65.4, dx=-.78, dy=29.6)   # del rostro común a esta cabeza: más estrecha, de niño mayor


def base():
    return junta({"brazo" + l: [brazo(l)] for l in "ID"}, {"pierna" + l: [pierna(l), O(EJE_PIERNA[l][2][0] + .3, 32.6, 2.0, 1.9, "Coral", "rubor")] for l in "ID"}, {
        "torso": [tubo([(-1.0, 87), (-.7, 92), (-.2, 99)], [8.4, 4.7, 4.9], "piel")], "cabeza": _cara(CARA_BASE)})
OREJA = _cara(rostro.OREJA)


# ---------- Cara ----------
EXPRESIONES = {**{k: v for k, v in rostro.EXPRESIONES.items() if k != "dormida"}, "firme": ("firme", "firme", "firme")}
def cara(e, chica=True, ojo_=(.97, .90)):
    """ojo_: tamaño de los ojos; con la edad ocupan menos cara."""
    o, c, b = EXPRESIONES[e]; return {"ojos": _cara(grupo(ojos(o, chica), kx=ojo_[0], ky=ojo_[1], ox=5.2, oy=77.6)), "cabeza": _cara(cejas(c)), "boca": _cara(boca(b))}


# ---------- Pelo ----------
def hebras(ls, w=.3, c="pelo", m=0): return [T(l, c, w, m) for l in ls]
def brillo(ls, w=1.0): return [T(l, "pelo", w, 3, .05, .05) for l in ls]
CASCO = [(-8.0, 103.4), (-10.8, 105.4), (-12.4, 110), (-11.6, 115.6), (-7.8, 120), (-1.6, 122.4), (5.0, 121.6), (9.8, 118.2), (11.9, 113.4)]
def nuca(largo=99.5): return F([(-3.4, largo), (-8.6, largo + .4), (-12.2, 104.6), (-13.2, 111), (-11.2, 117.4), (-5, 121.6), (3, 121.8), (8, 118), (4, 108), (0, 101)], "pelo")
_raya = [[(-2.2, 121.6), (-7.4, 119.0), (-10.6, 114.4), (-11.4, 109)], [(-.8, 121.9), (-5.0, 118.6), (-7.6, 114), (-8.4, 109.4)]]
PEINADOS = {
    "nino": {
        "corto": ("Corto", ["Barro viejo", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(100.6)], "pelo": [
            F([*CASCO, (11.2, 111.2, 1), (9.6, 113.6), (6.6, 115.0), (2.4, 115.0), (-1.6, 113.6, 1), (-3.4, 115.0), (-5.2, 112.4), (-6.0, 109.0), (-6.6, 105.4, 1)], "pelo"),
            F([(-3.0, 121.4), (3.2, 122.8), (9.0, 120.2), (12.6, 115.4), (12.2, 111.6, 1), (9.4, 115.2), (5.0, 116.8), (.4, 116.2), (-2.6, 113.8, 1), (-5.0, 117.4)], "pelo"),
            *hebras([[(-3.6, 120.6), (2.6, 121.0), (8.2, 118.8), (11.4, 114.8)], [(-2.8, 118.6), (3.0, 119.2), (8.0, 117.2)], [(-9.8, 116.6), (-10.6, 111.8), (-9.2, 106.6)], [(-7.6, 117.4), (-8.4, 113), (-7.6, 108.2)]]), *brillo([[(-1.0, 120.6), (3.6, 120.6), (7.4, 118.9)]])]}),
        "flequillo": ("Flequillo", ["Mostaza", "Barro viejo", "Caoba-", "Carbón-"], {"pelo_atras": [nuca(98.8)], "pelo": [
            F([(-7.6, 101.6, 1), (-10.6, 103.4), (-13.0, 109), (-12.2, 115.8), (-8, 120.4), (-1.6, 122.8), (5.2, 122.0), (10.2, 118.4), (12.6, 113), (12.2, 107.2, 1), (10.4, 111.4), (9.4, 109.2, 1), (7.2, 112.6), (5.6, 109.4, 1), (3.0, 112.8), (.8, 109.0, 1), (-1.6, 112.6), (-4.0, 108.6, 1), (-5.8, 109.4), (-6.2, 105.4)], "pelo"),
            *hebras([[(0, 122), (4.4, 118.8), (6.6, 113.4)], [(-1.4, 121.8), (.6, 117.6), (1.4, 111.6)], [(-3, 121.4), (-3.4, 116.8), (-3.4, 110.8)], [(1.6, 122), (8, 118.6), (11, 112)], [(-4.6, 120.8), (-8.4, 116), (-8.6, 108.6), (-7.8, 104)], [(-6.6, 120), (-11, 114.6), (-10.6, 107)]]), *brillo([[(-6.8, 116.4), (-1.8, 118.2), (3.4, 117.8), (7.8, 115.8)]], 1.3)]}),
        "rizado": ("Rizado", ["Barro viejo", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(101)], "pelo": []}),
        "puntas": ("Alborotado", ["Caoba", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(100)], "pelo": [
            F([(-7.6, 102.6, 1), (-9.8, 103.6), (-14.2, 105.4, 1), (-12.8, 109), (-15.4, 113.2, 1), (-12.0, 115), (-13.0, 120, 1), (-8.4, 119.6), (-6.2, 124.6, 1), (-2.4, 122), (1.8, 126.0, 1), (4.0, 122.2), (9.6, 123.4, 1), (9.4, 119.4), (13.8, 117.4, 1), (12.0, 114.4), (12.4, 109.8, 1), (9.4, 112.6), (8.0, 110.4, 1), (5.4, 114.0), (2.6, 109.8, 1), (.6, 114), (-2.4, 111.2, 1), (-4.2, 113.4), (-5.8, 108.6), (-6.4, 104.6, 1)], "pelo"),
            *hebras([[(-1, 119), (4, 118.6), (8.6, 115.6)], [(-1.6, 119.4), (.8, 116), (1.8, 111.6)], [(-2.6, 119.8), (-6.8, 117.6), (-8.6, 112.4), (-8.0, 106)], [(-3.0, 120.6), (-8.6, 117.8), (-12.4, 112.6)], [(0, 120), (1.4, 123.2)], [(3, 119.8), (8, 121.6)]]), *brillo([[(-5.4, 118.4), (-1, 120.4), (3.6, 120)]])]}),
        "gorra": ("Con gorra", ["Barro viejo", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(99.6)], "pelo": [
            F([(-7.4, 102.4, 1), (-10.8, 104), (-12.8, 109.6), (-11, 113), (-3, 114), (5, 114), (11, 113), (11.4, 108.4, 1), (9.8, 111.6), (7.8, 109.2, 1), (5.2, 112.4), (2.6, 109.4, 1), (0, 112.6), (-3.0, 109.8, 1), (-5.6, 111.2), (-6.4, 105.4)], "pelo"), *hebras([[(-9, 112), (-9.6, 108), (-8.4, 104.6)]]),
            F([(-13.2, 111.2), (-13.6, 116.4), (-9.6, 122), (-2, 125.0), (6.0, 123.6), (11.2, 119.4), (12.6, 113.6), (5.4, 115.4), (-4.4, 113.6)], "Teja azul vidriada"), F([(12.4, 113.2), (19.6, 111.6), (21.0, 109.8), (17.4, 109.2), (9.6, 110.6), (2.2, 111.8), (-2.0, 113.6), (5.4, 115.6)], "Teja azul vidriada"),
            T([(-13.4, 112.6), (-4.4, 115.0), (5.2, 116.6), (12.6, 114.8)], w=.34), T([(-2, 124.9), (-4.6, 120), (-5.4, 114.6)], w=.28), T([(-.6, 125), (5.6, 121), (7.4, 116.2)], w=.28), O(-1.8, 125, 1.3, .8, "Teja azul vidriada")]}),
    },
    "nina": {
        "coletas": ("Coletas", ["Barro viejo", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [
            F([(8.6, 103.4), (12.4, 102), (14.8, 96), (14.0, 88), (11.2, 82, 1), (11.0, 88), (9.2, 94), (7.4, 99)], "pelo"), *hebras([[(9.8, 101.6), (12.4, 96), (12.2, 88)]]), nuca(99.4)], "pelo": [
            F([*CASCO, (11.7, 108.6, 1), (10.0, 113.0), (6.8, 116.4), (3.4, 118.2), (-1.0, 115.6), (-4.4, 111.4), (-6.0, 106.8), (-6.6, 103.6, 1)], "pelo"), F([(3.0, 119.8), (6.8, 118.0), (10.2, 114.4), (11.8, 108.0), (11.2, 103.6, 1), (13.0, 108.4), (12.6, 114), (9, 119.2)], "pelo"),
            *hebras([[(3.0, 121.6), (-2.6, 118.6), (-6.4, 113), (-7.8, 106)], [(2.2, 121.9), (-5.2, 119.2), (-9.4, 113.4), (-9.8, 107)], [(3.8, 121.4), (8.2, 118.0), (11.0, 112.6)]]), *brillo([[(-7.8, 116.8), (-3.6, 119.2), (.6, 120.2)]], 1.2),
            F([(-9.0, 104.6), (-12.6, 104.2), (-15.8, 99.6), (-16.6, 91.6), (-15.0, 84), (-12.6, 77.6, 1), (-12.4, 83), (-10.6, 78.6, 1), (-10.4, 86), (-9.6, 93), (-8.4, 99.4)], "pelo"), *hebras([[(-10.8, 103), (-13.6, 97.4), (-14.0, 89.4), (-12.8, 82)], [(-9.8, 102.2), (-11.6, 96), (-11.6, 86)]]), *brillo([[(-14.2, 99), (-15.0, 94), (-14.6, 90)]], .9), O(-9.6, 104.4, 2.0, 1.6, "Coral")]}),
        "trenzas": ("Trenzas", ["Mostaza", "Barro viejo", "Caoba-", "Carbón-"], {"pelo_atras": [nuca(99)], "pelo": []}),
        "melena": ("Melena", ["Caoba", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [
            F([(8.8, 106), (11.6, 99), (12.0, 90), (9.2, 82.6, 1), (8.2, 86.6), (5, 80.4, 1), (0, 84), (-4.6, 76.0, 1), (-7.6, 80.6), (-11.4, 73.6, 1), (-14.0, 80), (-18.0, 78.0, 1), (-17.0, 86), (-15.4, 94), (-14.8, 102), (-14.4, 110), (-11.6, 117.6), (-5, 121.8), (3, 121.8)], "pelo"),
            *hebras([[(-10, 112), (-12.4, 102), (-13.2, 92), (-15.4, 82)], [(-8, 104), (-9.6, 94), (-10.2, 84), (-10.8, 77)], [(-12.4, 110), (-14.4, 98), (-15.6, 88)], [(-5, 98), (-5.6, 88), (-5.2, 79)], [(9.6, 102), (10.4, 94), (9.4, 85)]]), *brillo([[(-12.8, 106), (-13.6, 100), (-13.8, 95)]], 1.1)], "pelo": [
            F([(-8.6, 98.4, 1), (-11.6, 102), (-13.6, 109), (-12.2, 116.2), (-8, 120.8), (-1.6, 123), (5.2, 122), (10.2, 118.4), (12.8, 112.6), (12.6, 106), (11.4, 99.4, 1), (11.3, 106), (10.0, 111.6), (6.6, 115.6), (2.6, 117.0), (-1.4, 114.6), (-4.6, 110.2), (-6.0, 105.4), (-6.8, 101)], "pelo"),
            *hebras([[(4.0, 121.6), (-2.6, 118.8), (-7.0, 112.6), (-8.4, 104)], [(3.2, 122.2), (-5.4, 119.6), (-10.4, 113), (-10.8, 105)], [(5, 121.4), (9.8, 117), (12, 109.6)]]), *brillo([[(-9.0, 116.4), (-4.6, 119.6), (.2, 120.8)]], 1.3), O(9.6, 115.4, 1.5, 1.5, "Coral"), O(11.3, 113.2, 1.3, 1.3, "Coral"), O(10.4, 114.3, .7, .7, "Flor de guayacán", 2)]}),
        "afro": ("Rizado con diadema", ["Barro viejo", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [], "pelo": []}),
        "mono": ("Moño", ["Caoba", "Caoba-", "Carbón-", "Carbón-"], {"pelo_atras": [nuca(100), F([(-9.8, 121.4), (-13.6, 118.8), (-15.6, 121.2), (-15.4, 125.6), (-11.8, 128.6), (-7.2, 127.8), (-5.2, 124.4), (-6.2, 121.6)], "pelo"), *hebras([[(-14.4, 121.6), (-12.4, 126.2), (-8, 126.6)], [(-13, 120.4), (-10.6, 124.2), (-6.8, 124)], [(-11.6, 128), (-14, 125.4), (-14.4, 122.6)]]), *brillo([[(-12.4, 127), (-9.4, 127.4)]], .9)], "pelo": [
            F([*CASCO, (11.4, 107.6, 1), (10.2, 112.4), (7.0, 116.0), (2.6, 116.6), (-2.0, 114.8), (-4.8, 111.0), (-6.0, 106.6), (-6.4, 100.4, 1), (-7.2, 103)], "pelo"), *hebras([[(9.8, 117), (2.6, 120.2), (-4.4, 120.8), (-8.6, 120.2)], [(8.2, 116.2), (1.4, 118.2), (-5.4, 118.4), (-9.8, 119)], [(-7.4, 106.4), (-9.2, 111.4), (-10.0, 117.6)], [(-10.4, 107), (-11.6, 112), (-11, 117.6)], [(-5.6, 110.6), (-7.8, 114.6), (-9.8, 118.4)]]), *brillo([[(-7.8, 117.0), (-2.2, 119.4), (3.6, 119.2)]], 1.1),
            T([(-6.0, 105.4), (-6.6, 100.6), (-5.4, 96.6)], "pelo", .55, 1), T([(-11.8, 103.4), (-10.4, 99.4), (-11.4, 95.6)], "pelo", .5, 1), F([(-9.6, 120.8), (-6.2, 122.2), (-5.4, 121.0), (-8.8, 119.4)], "Violeta")]}),
    },
}


def rizos(centros, r=2.9):
    """Rizos: bolas irregulares, cada una con su espiral."""
    out = []
    for i, (x, y, *k) in enumerate(centros):
        q = r * (k[0] if k else 1); a0 = i * 2.1; out.append(F([(x + math.cos(a0 + a) * q * (1 + .1 * math.sin(3 * a + i)), y + math.sin(a0 + a) * q * (1 + .1 * math.cos(2 * a + i))) for a in [t * 2 * math.pi / 8 for t in range(8)]], "pelo", n=4))
        out.append(T([(x + math.cos(a0 + t) * q * (.72 - t * .1), y + math.sin(a0 + t) * q * (.72 - t * .1)) for t in (0, 1.1, 2.2, 3.3, 4.4)], "pelo", .32, 0))
        if i % 2 == 0: out.append(T([(x + q * .1, y + q * .66), (x + q * .52, y + q * .42), (x + q * .66, y + .02 * q)], "pelo", .55, 3, .1, .1))
    return out
PEINADOS["nino"]["rizado"][2]["pelo"] = rizos([(-9.4, 104.4, .7), (-11.6, 107.6, .85), (-13.0, 111.8), (-12.6, 116.2), (-9.4, 119.8), (-5.0, 122.4, 1.05), (0, 123.6, 1.05), (4.8, 122.8), (9.0, 120.4), (11.8, 116.8, .95), (11.8, 113.2, .7), (-8.4, 108.8, .9), (-8.6, 113.2), (-5.6, 116.8), (-1.2, 118.6), (3.6, 118.6), (7.8, 116.6, .9), (-5.0, 112.6, .7), (-1.4, 114.4, .7), (2.8, 114.8, .66)])
for g, k in (("nino", "corto"), ("nino", "puntas"), ("nino", "gorra"), ("nina", "mono")): PEINADOS[g][k][2]["pelo"] += OREJA
PEINADOS["nina"]["afro"][2]["pelo_atras"] = [O(-2.4, 111, 17.5, 15.5, "pelo"), *rizos([(-19.6, 106), (-20.4, 111), (-19, 116.2), (-15.6, 120.8), (-11, 124.6), (-5.6, 126.8), (0, 127.4), (5.6, 126), (10.4, 122.8), (13.6, 118.4), (14.6, 113.4), (13.8, 108.4), (12.4, 104, .8), (-17.4, 101.4), (-13.6, 98), (-9.8, 97.4, .8), (-15, 105.6), (-14.4, 111), (-12, 116)], 4.0)]
PEINADOS["nina"]["afro"][2]["pelo"] = [*rizos([(-10.2, 104, .8), (-11.6, 108.4), (-11.4, 113), (-8.8, 117), (-8.4, 109.4, .8), (-6.6, 113.4, .75)], 3.3), F([(-9.2, 115.4), (-5.6, 119.0), (1.0, 121.0), (7.6, 119.4), (11.6, 115.2), (12.2, 112.6), (8.0, 116.0), (1.4, 117.4), (-4.4, 115.4), (-7.8, 111.8)], "Flor de guayacán"), T([(-7.8, 113.8), (-4.2, 117.2), (1.4, 119.2), (7.6, 117.6), (11.6, 114.0)], w=.24), *rizos([(-4.8, 112.4, .55), (-1.4, 114.4, .55), (2.4, 115.0, .55), (6.2, 114.2, .5)], 3.3)]
_ondas = lambda x: [(x, 97, 1.0), (x - .6, 91.6, .95), (x - .8, 86.4, .9), (x - .8, 81.6, .82), (x - .6, 77.2, .74)]
def _trenza(x, s):
    q = []
    for i, (a, b, k) in enumerate(_ondas(x)): q += [F([(a - 3.0 * k * s, b + 2.4 * k), (a - .2 * s, b + 3.0 * k), (a + 2.6 * k * s, b + .6 * k), (a + 1.6 * k * s, b - 2.6 * k), (a - .6 * s, b - 2.8 * k), (a - 2.6 * k * s, b - .4 * k)], "pelo"), T([(a - 2.2 * k * s, b + 1.6 * k), (a - .2 * s, b + .8 * k), (a + 1.2 * k * s, b - 1.8 * k)], "pelo", .28, 0), T([(a - .8 * s, b + 2.2 * k), (a + 1.2 * k * s, b + .9 * k)], "pelo", .6, 3, .1, .1)]
    a, b, k = _ondas(x)[-1]; return q + [F([(a - 1.5, b - 3.4), (a + 1.4, b - 3.4), (a + 2.2, b - 6.6), (a + .2, b - 9.4, 1), (a - 2.4, b - 6.4)], "pelo"), F([(a - 1.7, b - 2.2), (a + 1.7, b - 2.2), (a + 1.6, b - 4.0), (a - 1.6, b - 4.0)], "Turquesa")]
PEINADOS["nina"]["trenzas"][2]["pelo_atras"] += _trenza(11.4, -1)
PEINADOS["nina"]["trenzas"][2]["pelo"] = [*PEINADOS["nina"]["coletas"][2]["pelo"][:6], *_trenza(-10.8, 1)]


# ---------- Ropa ----------
def manga(l, c, largo=1.0, holgura=1.0, puno=None):
    """largo 0,3 = corta; 0,75 = remangada; 1 = hasta la muñeca. Nace de la línea del hombro, sin bola."""
    s, (sx, sy), h = LADO[l], EJE_BRAZO[l][0], holgura
    if largo <= .5: return [F([(sx - s * 3.4, sy + 4.0), (sx + s * .2, sy + 2.6), (sx + s * 2.9 * h, sy - 1.2), (sx + s * 4.6 * h, sy - 7.0), (sx + s * 1.8, sy - 8.6), (sx - s * 1.9, sy - 8.8), (sx - s * 2.8, sy - 3)], c), T([(sx + s * 4.2 * h, sy - 6.2), (sx + s * 1.7, sy - 7.5), (sx - s * 1.8, sy - 7.7)], c, .34, 0)]
    q = curva(EJE_BRAZO[l], 6, False); q = q[:max(4, round(len(q) * largo))][2:]; w = [6.2 * h - i * (1.2 * h) / (len(q) - 1) for i in range(len(q))]; q = [(x, y, k) for (x, y), k in zip(q, w)][::3] + ([] if (len(q) - 1) % 3 == 0 else [(*q[-1], w[-1])])
    out = [F([(sx - s * 3.4, sy + 4.0), (sx + s * .2, sy + 2.6), *[(x + s * k / 2, y) for x, y, k in q], *[(x - s * k / 2, y) for x, y, k in q[::-1]]], c)]; x, y = EJE_BRAZO[l][2]
    out += [T([(x - 2.2 * h, y + 1.2), (x - .2, y + .2), (x + 1.4, y + 1.0)], c, .36, 0), T([(x + 2.2 * h, y - 1.0), (x + .4, y - 1.6)], c, .32, 0), T([(x + 2.0, y + 6), (x + .8, y + 4.4), (x + .6, y + 2.8)], c, .28, 0)]
    if puno: x, y, k = q[-1]; k = k / 2 + .35; out.append(F([(x - k, y + 1.5), (x, y + 1.7), (x + k, y + 1.5), (x + k, y - .9), (x, y - 1.2), (x - k, y - .9)], puno))
    return out


def pernera(l, c, hasta=4.5, ancho=1.0, vuelta=None):
    e = [p for p in EJE_PIERNA[l] if p[1] > hasta + 2]; x = EJE_PIERNA[l][-1][0]; e = e + [(x if hasta < 20 else e[-1][0], hasta)]; w = [9.8, 9.1 * ancho, 7.6 * ancho, 6.7 * ancho] if hasta < 20 else [9.6, 10.0 * ancho]
    out = [tubo(e, w, c)]
    if hasta < 20: kx, ky = EJE_PIERNA[l][2]; out += [T([(kx - 2.8, ky + 1.4), (kx - .6, ky + .4), (kx + 1.2, ky + 1.2)], c, .34, 0), T([(kx + 2.8, ky - 1.4), (kx + 1.0, ky - 2.2), (kx - .6, ky - 1.6)], c, .3, 0), T([(kx + .8, ky + 18), (kx + .6, ky + 9), (kx + 1.2, ky + 4)], c, .26, 0)]
    if vuelta: h = w[-1] / 2 + .3; X = e[-1][0]; out.append(F([(X - h, hasta + 2.4), (X + h, hasta + 2.4), (X + h, hasta - .2), (X - h, hasta - .2)], vuelta, n=2))
    return out


def zapato(l, c, tipo="zapatilla", media=None, suela="Flor crema"):
    x = EJE_PIERNA[l][-1][0]; q = []
    if media: q.append(tubo([(x - .1, 17.5 if tipo != "bota" else 24), (x, 11), (x, 4.6)], [4.9, 4.4, 4.0], media)); q.append(T([(x - 2.3, 15.6), (x, 15.1), (x + 2.2, 15.7)], media, .3, 0))
    if tipo == "bota":
        q += [F([(x - 3.0, 16.4), (x + 2.9, 16.4), (x + 2.8, 9), (x + 3.4, 5.6), (x + 6.6, 4.2), (x + 8.0, 2.2), (x + 7.6, .9), (x - 3.0, .9), (x - 3.3, 6)], c), F([(x - 3.3, 1.5), (x + 7.9, 1.5), (x + 7.7, 0), (x - 3.2, 0)], suela, 1, n=2), T([(x - 3.0, 14.4), (x, 13.8), (x + 2.8, 14.4)], c, .34, 0), T([(x - 1.8, 6.6), (x + 1.0, 6.0), (x + 3.0, 6.6)], c, .3, 0), T([(x + 3.4, 5.2), (x + 5.2, 3.0), (x + 7.6, 2.8)], c, .26, 0)]
    else:
        q += [F([(x - 2.8, 6.4), (x + .4, 5.8), (x + 2.6, 6.4), (x + 4.4, 4.8), (x + 7.0, 3.8), (x + 8.2, 2.2), (x + 7.8, 1.1), (x - 3.0, 1.1), (x - 3.4, 3.4)], c), F([(x - 3.4, 1.8), (x + 8.1, 1.8), (x + 7.9, 0), (x - 3.2, 0)], suela, 2, n=2), T([(x - 3.3, 1.8), (x + 2, 1.5), (x + 8.0, 1.9)], w=.24)]
        if tipo == "zapatilla": q += [T([(x + 1.4, 5.4), (x + 3.2, 6.0)], "Flor blanca", .55, 2, 1, 1), T([(x + 2.4, 4.4), (x + 4.2, 5.0)], "Flor blanca", .55, 2, 1, 1), T([(x + 3.6, 3.6), (x + 5.4, 4.2)], "Flor blanca", .55, 2, 1, 1)]
        else: q += [T([(x - 2.6, 5.6), (x + .8, 4.8), (x + 3.6, 5.6)], c, .5, 0), O(x + 3.2, 4.4, .5, .5, "Flor de guayacán", 2)]
    return grupo(q, kx=.90 if l == "I" else .98, ky=1.06, ox=x - 1.5)   # el pie de delante se ve más de frente


CAMISA = [(-3.4, 92.6), (-7.0, 90.8), (-9.4, 87.0), (-9.3, 80), (-9.0, 70), (-9.6, 57.4), (-2, 56.2), (7.2, 57.0), (7.6, 58), (7.0, 70), (7.6, 81), (7.4, 87.2), (5.2, 90.8), (2.4, 92.6), (-.6, 91.0)]
def camisa(c, bajo=0): return F([(x, y + (bajo if y < 60 else 0)) for x, y in CAMISA], c)
def pliegues(c, xs=((-7.8, 66), (-6.8, 62)), k=0): return [T([(x, y), (x + 2.4, y - 1.2), (x + 5.0, y - .8)], c, .32, k) for x, y in xs] + [T([(6.2, 74), (4.6, 71), (4.4, 68)], c, .3, k), T([(-8.4, 80), (-6.4, 77.6), (-4.6, 77)], c, .3, k)]
def cuello(c): return [F([(-3.6, 93.4), (-.4, 90.6), (2.8, 93.2), (3.2, 91.8), (-.2, 89.2), (-4.2, 91.8)], c)]
def en(q, l): return {q + l: None}
def falda(c, y0=70, y1=40, w0=16, w1=27, x=-.8, ondas=5):
    abajo = [(x + w1 / 2 - w1 * i / ondas / 1 + (0), y1 + (1.2 if i % 2 else -.4)) for i in range(ondas + 1)]
    return [F([(x - w0 / 2, y0), (x + w0 / 2, y0), (x + w0 / 2 + 1.4, y0 - 6), *abajo, (x - w0 / 2 - 1.4, y0 - 6)], c), *[T([(x + w0 * a, y0 - 2 - abs(a) * 3), (x + w1 * a * .82, (y0 + y1) / 2), (x + w1 * a * .96, y1 + 2)], c, .36, 0) for a in (-.36, -.16, .06, .28)], *[T([(x + w0 * a, y0 - 5), (x + w1 * a * .9, (y0 + y1) / 2 - 2), (x + w1 * a * .96, y1 + 5)], c, .9, 3, .05, .05) for a in (-.06, .4)]]


def viste(piernas, brazos, torso, delante=()): return junta({"pierna" + l: piernas(l) for l in "ID"}, {"brazo" + l: brazos(l) for l in "ID"}, {"torso": list(torso), "delante": list(delante)})
def rayas(c, ys): return [F([(-8.9 + (.0 if y < 76 else -.5), y + 1.1), (-1, y + .3), (6.9 + (.0 if y < 76 else .6), y + .9), (6.8 + (.0 if y < 76 else .6), y - 1.1), (-1, y - 1.7), (-8.8 + (.0 if y < 76 else -.5), y - .9)], c, 2) for y in ys]
def bolsillo(x, y, w, h, c): return [F([(x - w / 2, y + h / 2), (x + w / 2, y + h / 2), (x + w / 2 - .3, y - h / 2), (x, y - h / 2 - .5), (x - w / 2 + .3, y - h / 2)], c, n=2), T([(x - w / 2, y + h / 2 - 1.0), (x + w / 2, y + h / 2 - 1.0)], c, .28, 0)]
def punto(xs, ys, c): return [T([(x - 1.0, y + .6), (x, y - .5), (x + 1.0, y + .6)], c, .42, 0) for j, y in enumerate(ys) for x in xs[j % 2::1]]


ROPAS = {
    "nino": {
        "camiseta": ("Camiseta y bermuda", viste(lambda l: [*zapato(l, "Rojo colonial", media="Flor blanca"), *pernera(l, "Añil", 33, 1.0, "Añil")], lambda l: manga(l, "Azul cielo", .34), [
            F([(-8.6, 60), (6.6, 60), (7.4, 52), (-.4, 50.4), (-9.0, 52)], "Añil"), camisa("Azul cielo"), *rayas("Flor blanca", (83, 76, 69, 62)), *pliegues("Azul cielo"), F([(-3.8, 93.2), (-.4, 91.2), (2.8, 93.0), (2.9, 91.9), (-.3, 90.0), (-4.0, 91.9)], "Añil")])),
        "overol": ("Overol", viste(lambda l: [*zapato(l, "Barro", "bota", suela="Caoba"), *pernera(l, "Azul cobalto", 9, 1.02, "Teja azul vidriada")], lambda l: manga(l, "Flor de guayacán", .72, 1, "Mostaza"), [
            camisa("Flor de guayacán"), *cuello("Flor de guayacán"), F([(-7.4, 80), (4.8, 80), (5.6, 70), (7.2, 62), (7.6, 52), (-.4, 50.4), (-9.4, 52), (-9.2, 62), (-8.4, 70)], "Azul cobalto"), tubo([(-6.4, 79), (-5.8, 85), (-4.8, 91.4)], [2.4, 2.4, 2.2], "Azul cobalto"), tubo([(4.2, 79), (4.8, 85), (4.6, 91)], [2.2, 2.2, 2.0], "Azul cobalto"),
            O(-6.3, 78.4, 1.0, 1.0, "Flor de guayacán", 2), O(4.0, 78.4, .9, .9, "Flor de guayacán", 2), *bolsillo(-1.2, 73.4, 7.2, 5.6, "Azul cobalto"), T([(-9.1, 65.4), (-1, 64.4), (6.8, 65.2)], "Azul cobalto", .4, 0), T([(-.6, 63), (-.4, 56), (-.2, 51)], "Azul cobalto", .36, 0), T([(-8.6, 62), (-6.6, 58.4), (-6.2, 55)], "Azul cobalto", .34, 0)])),
        "sueter": ("Suéter y pantalón", viste(lambda l: [*zapato(l, "Caoba", "bota", suela="Carbón"), *pernera(l, "Madera de portón", 8, 1.0)], lambda l: manga(l, "Verde mar", 1.0, 1.12, "Verde puerta"), [
            F([(-8.8, 60), (6.8, 60), (7.4, 52), (-.4, 50.4), (-9.2, 52)], "Madera de portón"), F([(x * 1.05, y) for x, y in CAMISA], "Verde mar"), *punto([-6.6, -3.4, -.2, 3.0], [84, 80.6, 77.2, 73.8, 70.4, 67, 63.6], "Verde mar"), F([(-9.4, 60.4), (-1, 59.2), (7.2, 60.2), (7.2, 56.2), (-1, 55.2), (-9.3, 56.4)], "Verde puerta"), F([(-4.8, 95.4), (-.4, 93.4), (3.6, 95.2), (4.0, 91.8), (-.2, 89.6), (-5.4, 91.8)], "Verde puerta")])),
        "impermeable": ("Impermeable y botas", viste(lambda l: [*zapato(l, "Verde puerta", "bota", suela="Verde puerta"), *pernera(l, "Teja pizarra", 12, .94)], lambda l: manga(l, "Mostaza", 1.0, 1.16), [
            F([(-3.6, 93), (-8, 91), (-11, 87), (-10.4, 78), (-10.6, 64), (-12.2, 46), (-2, 43.6), (9.2, 45.6), (8.4, 62), (8.0, 76), (8.8, 87), (5.8, 91), (2.6, 93), (-.6, 91.2)], "Mostaza"), T([(-.2, 90), (.8, 70), (1.6, 44.6)], "Mostaza", .5, 0), *[O(2.6 + .12 * i, y, .85, .85, "Flor crema", 2) for i, y in enumerate((84, 74, 64, 54))], *bolsillo(-6.4, 60, 6.4, 6.4, "Mostaza"), T([(-10.2, 76), (-7.6, 73), (-5, 72.4)], "Mostaza", .36, 0), T([(-10.8, 54), (-8.4, 50), (-8.8, 46.4)], "Mostaza", .36, 0), T([(6.4, 60), (6.4, 52), (7.0, 47)], "Mostaza", .34, 0)], [
            F([(-6.8, 93.0), (-9.6, 94.8), (-11.0, 91.6), (-8.4, 88.4), (-3.0, 87.6), (3.0, 88.6), (5.6, 91.4), (4.0, 93.4), (-.4, 91.0)], "Mostaza"), T([(-9.0, 92.8), (-5.0, 90.2), (0, 89.6), (4.4, 91.2)], "Mostaza", .34, 0)])),
    },
    "nina": {
        "vestido": ("Vestido", viste(lambda l: zapato(l, "Caoba", "bota", media="Flor crema", suela="Barro viejo"), lambda l: manga(l, "Coral", .36, 1.12), [
            *falda("Coral", 71, 37, 14, 28), *[O(x, y, .8, .8, "Flor crema", 2) for x, y in ((-9, 50), (-4.6, 58), (0, 48), (4.2, 57), (8.4, 47), (-6.6, 42), (3.4, 41), (-11.4, 42))], F([(x * .94, y) for x, y in CAMISA[:4]] + [(-7.0, 70), (5.4, 70)] + [(x * .94, y) for x, y in CAMISA[10:]], "Coral"), F([(-7.3, 72.6), (-1, 71.6), (5.6, 72.4), (5.6, 69.6), (-1, 68.6), (-7.3, 69.8)], "Granate"),
            F([(-5.6, 92.6), (-.6, 90.6), (-.8, 87.4), (-4.6, 87.0), (-7.0, 89.4)], "Flor crema"), F([(-.6, 90.6), (4.0, 92.6), (5.4, 90.2), (4.2, 87.6), (.2, 87.4)], "Flor crema"), T([(-6.4, 78), (-4.4, 75), (-4.2, 73)], "Coral", .32, 0)])),
        "jardinera": ("Jardinera", viste(lambda l: zapato(l, "Barro viejo", "zapato", media="Flor blanca", suela="Caoba"), lambda l: manga(l, "Flor blanca", .78, 1.12, "Flor crema"), [
            camisa("Flor blanca"), *cuello("Flor blanca"), *falda("Turquesa", 70, 39, 15, 26), F([(-6.6, 81), (4.4, 81), (5.6, 68), (-7.4, 68)], "Turquesa", n=3), tubo([(-5.8, 80), (-5.4, 85), (-4.6, 91.2)], [2.2, 2.2, 2.0], "Turquesa"), tubo([(3.8, 80), (4.4, 85), (4.4, 90.8)], [2.0, 2.0, 1.8], "Turquesa"), O(-5.6, 79.6, .95, .95, "Flor de guayacán", 2), O(3.6, 79.6, .85, .85, "Flor de guayacán", 2), T([(-7.4, 69.6), (-1, 68.6), (5.6, 69.6)], "Turquesa", .4, 0), *bolsillo(-4.8, 58, 6, 6, "Turquesa"),
            O(-1.0, 75.6, 1.3, 1.3, "Coral", 2), *[O(-1.0 + math.cos(a) * 2.0, 75.6 + math.sin(a) * 2.0, 1.1, 1.1, "Flor crema", 2) for a in (.3, 1.56, 2.8, 4.07, 5.3)]])),
        "sueter": ("Suéter y falda", viste(lambda l: [pierna(l, "Carbón"), *zapato(l, "Granate", "bota", suela="Caoba")], lambda l: manga(l, "Mostaza", 1.0, 1.14, "Barro"), [
            *falda("Granate", 62, 39, 16, 25), *[T([(-.8 - w, y), (-1, y - 1), (-.8 + w, y)], "Granate", .5, 3, 1, 1) for y, w in ((52, 9.6), (45, 11.2))], F([(x * 1.03, y) for x, y in CAMISA], "Mostaza"), *punto([-6.4, -3.2, 0, 3.2], [83, 79.6, 76.2, 72.8, 69.4, 66, 62.6], "Mostaza"), F([(-9.2, 60), (-1, 58.8), (7.0, 59.8), (7.0, 56.2), (-1, 55.2), (-9.1, 56.4)], "Barro"), F([(-4.8, 95.6), (-.4, 93.6), (3.6, 95.4), (4.2, 91.6), (-.2, 89.4), (-5.6, 91.6)], "Barro")])),
        "abrigo": ("Abrigo y bufanda", viste(lambda l: [pierna(l, "Teja pizarra"), *zapato(l, "Añil", "bota", suela="Carbón")], lambda l: manga(l, "Violeta", 1.0, 1.16, "Lila"), [
            F([(-3.6, 93), (-8, 91), (-10.8, 87), (-9.4, 78), (-8.0, 70), (-10.8, 56), (-13.6, 40), (-6, 37.8), (2, 37.4), (11.6, 39.6), (8.8, 56), (6.2, 70), (7.8, 80), (8.6, 87), (5.8, 91), (2.6, 93), (-.6, 91.2)], "Violeta"), T([(-.2, 90), (.8, 70), (2.0, 38)], "Violeta", .5, 0), *[O(3.0, y, .95, .95, "Flor de guayacán", 2) for y in (82, 74, 66)], *bolsillo(-6.0, 58, 5.6, 1.6, "Lila"), T([(-8.2, 66), (-8.6, 54), (-10.4, 42)], "Violeta", .38, 0), T([(-4.4, 62), (-5.2, 50), (-6.4, 40)], "Violeta", .34, 0), T([(6.0, 62), (7.0, 50), (8.6, 41)], "Violeta", .36, 0)], [
            tubo([(-6.4, 92.4), (-2.6, 89.4), (2.0, 89.4), (5.4, 92.4)], [4.6, 5.2, 5.0, 4.2], "Flor de hibisco"), tubo([(-4.6, 89.6), (-5.6, 82), (-4.8, 74.6)], [4.2, 4.6, 4.8], "Flor de hibisco"), *[T([(-6.6 + .8 * i, 74.4), (-6.8 + .9 * i, 71.6)], "Flor de hibisco", .6, 1, 1, .4) for i in range(5)], T([(-5.4, 92), (-1, 90.2), (4, 91.6)], "Flor de hibisco", .36, 0), T([(-5.2, 87), (-5.6, 81), (-5.0, 76)], "Flor de hibisco", .3, 0)])),
    },
}

# ---------- Poses ----------
# giros en grados, antihorarios: en brazos y piernas, positivo es hacia delante (a la derecha). r fijo, ra vaivén, n vueltas por bucle, d fase.
B = 2.0
POSES = {
    "quieto": ("De pie", "normal", {"cuerpo": {"sya": .006}, "cabeza": {"ra": 1.1, "d": .25}, "brazoI": {"r": -10, "ra": 1.4}, "codoI": {"r": 20}, "brazoD": {"r": 5, "ra": -1.4}, "codoD": {"r": 18}, "piernaD": {"r": 4}, "piernaI": {"r": -3}, "coleta": {"ra": 1.2}}),
    "feliz": ("Celebra", "feliz", {"raiz": {"y": 2.6, "ya": 2.6, "n": 2, "d": -.25}, "cuerpo": {"r": 2, "ra": 1}, "cabeza": {"r": 3, "ra": 1.6}, "brazoI": {"r": -142, "ra": 6, "n": 2}, "codoI": {"r": 24}, "brazoD": {"r": 138, "ra": -6, "n": 2}, "codoD": {"r": 26}, "piernaI": {"r": -9, "ra": 3, "n": 2}, "rodillaI": {"r": -14}, "piernaD": {"r": 9, "ra": -3, "n": 2}, "rodillaD": {"r": -8}, "coleta": {"r": -6, "ra": 5, "n": 2}}),
    "triste": ("Triste", "triste", {"cuerpo": {"r": -3, "sya": .006, "sy": .99}, "cabeza": {"r": -12, "ra": 1.2, "x": .8, "y": -.8}, "brazoI": {"r": 4, "ra": .8}, "codoI": {"r": 14}, "brazoD": {"r": 4, "ra": .8}, "codoD": {"r": 10}, "piernaD": {"r": 2}, "coleta": {"r": 5}}),
    "camina": ("Camina", "normal", {"raiz": {"y": -.6, "ya": .7, "n": 4, "d": .1}, "cuerpo": {"r": -3, "ra": .8, "n": 2}, "cabeza": {"r": 2, "ra": -.8, "n": 2}, "piernaI": {"r": 2, "ra": 23, "n": 2}, "rodillaI": {"r": -20, "ra": 17, "n": 2, "d": -.25}, "piernaD": {"r": 2, "ra": -23, "n": 2}, "rodillaD": {"r": -20, "ra": -17, "n": 2, "d": -.25}, "brazoI": {"ra": -22, "n": 2}, "codoI": {"r": 30}, "brazoD": {"ra": 22, "n": 2}, "codoD": {"r": 30}, "coleta": {"r": -7, "ra": 3, "n": 2}}),
    "habla": ("Habla", "habla", {"cuerpo": {"ra": .8}, "cabeza": {"r": -1, "ra": 1.8}, "brazoI": {"r": -8, "ra": 1.2}, "codoI": {"r": 26}, "brazoD": {"r": 34, "ra": 5, "n": 1}, "codoD": {"r": 72}, "piernaD": {"r": 4}, "boca": {"sy": .74, "sya": .34, "n": 6}, "coleta": {"ra": 1.5}}),
    "ofrece": ("Ofrece algo", "tierna", {"cuerpo": {"r": -4, "ra": .6}, "cabeza": {"r": -3, "ra": 1.2}, "brazoI": {"r": 34, "ra": 1.5}, "codoI": {"r": 44}, "brazoD": {"r": 38, "ra": 1.5}, "codoD": {"r": 42}, "piernaD": {"r": 6}, "piernaI": {"r": -4}, "coleta": {"r": 3}}),
    "piensa": ("Piensa", "sorpresa", {"cuerpo": {"ra": .5}, "cabeza": {"r": 4, "ra": 1.4}, "brazoI": {"r": 27, "ra": .6}, "codoI": {"r": 124}, "brazoD": {"r": 8}, "codoD": {"r": 60}, "piernaD": {"r": 4}, "coleta": {"r": -3}}),
    "enojo": ("Se enoja", "firme", {"cuerpo": {"r": -1, "ra": .5}, "cabeza": {"r": -3, "ra": 1}, "brazoI": {"r": -36, "ra": .8}, "codoI": {"r": 84}, "brazoD": {"r": 36, "ra": -.8}, "codoD": {"r": -84}, "piernaD": {"r": 7}, "piernaI": {"r": -6}}),
    "calma": ("Respira en calma", "tierna", {"cuerpo": {"sya": .012, "sy": 1.0}, "cabeza": {"r": 3, "ra": 1.2, "d": .25}, "brazoI": {"r": 10, "ra": .8}, "codoI": {"r": 112}, "brazoD": {"r": 6}, "codoD": {"r": 14}, "piernaD": {"r": 3}, "coleta": {"r": -2, "ra": 1}}),
}

MANOS = {"feliz": ("abierta", "abierta"), "camina": ("puno", "puno"), "habla": ("suelta", "abierta"), "ofrece": ("abierta", "abierta"), "piensa": ("puno", "suelta"), "enojo": ("puno", "puno"), "calma": ("abierta", "suelta")}
PIELES = {"clara": ("Clara", "Flor melocotón~"), "trigueña": ("Trigueña", "Durazno~"), "morena": ("Morena", "Barro viejo~"), "oscura": ("Oscura", "Caoba~")}
SECUNDARIOS, OBJETOS = {}, {}


# ---------- Exportar ----------
def tonos(c, P):
    if c == "tinta": return ["#2A2433", "#3B3344", "#4A4153", "#5B5264"]
    if c == "piel-": return P["Barro viejo"]
    if c.endswith("~"):
        s, m, o, l = [[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in P[c[:-1]]]; mz = lambda a, b, k: "#" + "".join(f"{round(x + (y - x) * k):02X}" for x, y in zip(a, b)); return [mz(s, m, .8), mz(m, o, .45), mz(o, o, 0), mz(o, l, .6)]
    if c.endswith("-"): s, m, o, _ = P[c[:-1]]; return ["#" + "".join(f"{int(int(s[i:i + 2], 16) * .72):02X}" for i in (1, 3, 5)), s, m, o]
    return P[c]


def main():
    P = {n: d["tonos"] for n, d in json.load(open(os.path.join(AQUI, "paleta.json"))).items()}; usados = {"tinta"}
    def anota(d):
        for v in d.values():
            for q in v: usados.add(q["c"])
        return {k: v for k, v in d.items() if v}
    M = TALLAS["nino"]; pro = {g: {"huesos": huesos_de(M), "capas": capas_de(M), "base": anota(talla(base(), M)), "caras": {e: anota(talla(cara(e, g == "nina"), M)) for e in EXPRESIONES}, "ropas": {k: {"nombre": n, "piezas": anota(talla(p, M))} for k, (n, p) in ROPAS[g].items()},
               "peinados": {k: {"nombre": n, "colores": dict(zip(PIELES, c)), "piezas": anota(talla(p, M))} for k, (n, c, p) in PEINADOS[g].items()}} for g in ("nino", "nina")}
    D = {"bucle": B, "padres": PADRES, "pieles": {k: {"nombre": n, "color": c} for k, (n, c) in PIELES.items()}, "protagonista": pro, "secundarios": {k: {**d, **({"base": anota(d["base"]), "extra": {x: anota(q) for x, q in d["extra"].items()}} if "base" in d else {}), "piezas": anota(d["piezas"]), "caras": {e: anota(q) for e, q in d["caras"].items()}} for k, d in SECUNDARIOS.items()},
         "objetos": {k: {"nombre": n, "formas": anota({"x": q})["x"]} for k, (n, q) in OBJETOS.items()}, "poses": {k: {"nombre": n, "cara": e, "huesos": h, "extra": anota(manos(k, M))} for k, (n, e, h) in POSES.items()},
         "zonas": {k: v for k, v in json.load(open(os.path.join(AQUI, "zonas.json"))).items() if "tinta" in v}}   # el color de la zona del texto, de la letra y del acento
    import cuentos_movimientos
    cuentos_movimientos.preparar(D)
    for g in PEINADOS.values():
        for _, c, _ in g.values(): usados |= set(c)
    usados |= {c for _, c in PIELES.values()} | {d[k] for d in SECUNDARIOS.values() for k in ("piel", "pelo")}; faltan = {"Violeta noche"} - set(P)
    if faltan: P["Violeta noche"] = ["#2F2560", "#483C85", "#645097", "#8E7FBE"]
    D["colores"] = {c: tonos(c, P) for c in sorted(usados - {"piel", "pelo"})}; ruta = os.path.join(AQUI, "mayores.json"); json.dump(D, open(ruta, "w"), ensure_ascii=False, separators=(",", ":"))
    n = len(PIELES) * sum(len(PEINADOS[g]) * len(ROPAS[g]) for g in PEINADOS); assert n == 160; print("protagonistas", n, "| secundarios", len(SECUNDARIOS), "| poses", len(POSES), "| colores", len(D["colores"]), "| KB", os.path.getsize(ruta) // 1024)


if __name__ == "__main__":
    import mayores, mayores_mas; mayores.main()   # el mismo módulo que rellena mayores_mas
