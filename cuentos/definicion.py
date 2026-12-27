"""Los objetos de los cuentos de 3 a 6 años y las formas básicas de sus decorados. Los personajes están en `pueblo.py`, que
también escribe `cuentos.json` con los dos.

Unidades: un niño mide unas 100. x crece a la derecha, y hacia arriba y el origen está en el suelo, en el centro.
Toda forma es una caja con las esquinas redondeadas como en `border-radius`: r = 4 radios horizontales y 4 verticales, en % del
ancho y del alto, en el orden arriba-izquierda, arriba-derecha, abajo-derecha, abajo-izquierda. g = giro en grados, antihorario.
"""
import json, math, os

AQUI = os.path.dirname(os.path.abspath(__file__))
PALETA = {n: d["tonos"] for n, d in json.load(open(os.path.join(AQUI, "paleta.json"))).items()}

OVALO = [50] * 8
CAPSULA = "capsula"


def f(x, y, w, h, c, r=OVALO, g=0, plano=None):
    """Una forma. plano = índice de tono (0 sombra … 3 claro) para pintarla sin volumen."""
    if r == CAPSULA:
        m = min(w, h) / 2
        r = [round(100 * m / w, 1)] * 4 + [round(100 * m / h, 1)] * 4
    elif isinstance(r, (int, float)):
        m = min(w, h) * r / 100
        r = [round(100 * m / w, 1)] * 4 + [round(100 * m / h, 1)] * 4
    elif len(r) == 4:
        r = list(r) * 2
    d = {"x": x, "y": y, "w": w, "h": h, "c": c, "r": list(r)}
    if g: d["g"] = g
    if plano is not None: d["p"] = plano
    return d


def par(x, y, w, h, c, r=OVALO, g=0, plano=None):
    """La forma y su reflejo."""
    a = f(x, y, w, h, c, r, g, plano)
    q = a["r"]
    b = {**a, "x": -x, "r": [q[1], q[0], q[3], q[2], q[5], q[4], q[7], q[6]]}
    if g: b["g"] = -g
    return b, a   # izquierda, derecha


# De atrás hacia delante. Cada capa cuelga de un hueso.


# ---------- Objetos: el origen está en su base; miden lo que ocupan junto a un niño de 100 ----------
def _flor(x, y, t, c, centro="Flor de guayacán"):
    return [f(round(x + math.cos(a) * t * .36, 2), round(y + math.sin(a) * t * .36, 2), t * .62, t * .62, c) for a in [i * 1.2566 + .3 for i in range(5)]] + [f(x, y, t * .42, t * .42, centro, plano=2)]
_ramo = lambda y: [f(x, y - 8, 1.6, 20, "Follaje bosque", CAPSULA, g) for x, g in ((-4, 14), (0, 0), (4, -14))] + _flor(-8, y + 1, 11, "Flor de hibisco") + _flor(8, y + 1, 11, "Flor de hortensia") + _flor(0, y + 6, 12, "Flor de cerezo")
OBJETOS = {
    "pelota": ("una pelota", [f(0, 12, 24, 24, "Rojo colonial"), f(0, 12, 24, 7, "Flor crema", [50] * 8, 18), f(0, 12, 6, 6, "Flor de guayacán", plano=2)]),
    "cometa": ("una cometa", [f(0, 30, 28, 28, "Turquesa", 6, 45), f(6.9, 36.9, 13, 13, "Flor de guayacán", 8, 45), f(-6.9, 23.1, 13, 13, "Coral", 8, 45), f(0, 30, 1.4, 38, "Caoba", CAPSULA, plano=1), f(0, 30, 36, 1.4, "Caoba", CAPSULA, plano=1), *[f(x, y, 7, 4, c, [30, 80, 30, 80], g) for x, y, c, g in ((2, 6, "Coral", 20), (-2, 1, "Lila", -20), (2, -4, "Flor de guayacán", 20))]]),
    "florero": ("un florero con flores", [*_ramo(38), f(0, 13, 20, 26, "Azul cobalto", [36, 36, 46, 46, 24, 24, 60, 60]), f(0, 25.5, 14, 4, "Azul cobalto", 45), f(0, 13, 20, 4, "Flor crema", 30, plano=2)]),
    "pedazos": ("un florero roto", [f(-9, 5, 14, 11, "Azul cobalto", [20, 80, 10, 60], 24), f(7, 4, 13, 9, "Azul cobalto", [80, 10, 60, 20], -18), f(1, 10, 9, 8, "Azul cobalto", [10, 70, 30, 60], 50), f(-17, 2.6, 6, 5, "Azul cobalto", [60, 10, 60, 10]), f(17, 2.6, 7, 5, "Azul cobalto", [10, 60, 10, 60]), *_flor(-3, 3, 10, "Flor de hibisco"), *_flor(12, 9, 9, "Flor de cerezo")]),
    "flores": ("un ramo de flores", [*_ramo(24), f(0, 7, 15, 14, "Flor crema", [20, 20, 60, 60, 10, 10, 90, 90]), f(0, 10, 11, 4, "Coral", [30, 80, 30, 80])]),
    "planta": ("una plantita que brota", [f(0, 19, 2.4, 18, "Follaje bosque", CAPSULA), f(-6.5, 24, 13, 8, "Follaje banano", [70, 30, 70, 30], -14), f(6.5, 27, 13, 8, "Follaje lima", [30, 70, 30, 70], 14), f(0, 6.5, 19, 13, "Barro", [10, 10, 34, 34]), f(0, 13, 21, 4, "Teja roja", 40)]),
    "pan": ("un pan recién horneado", [f(0, 8, 32, 17, "Mostaza", [50, 50, 30, 30, 80, 80, 20, 20]), *[f(x, 11, 2.4, 9, "Flor crema", CAPSULA, -24, plano=2) for x in (-8, 0, 8)]]),
    "canasta": ("una canasta con frutas", [{**f(0, 16, 30, 34, "Madera de portón", plano=0), "a": 1}, f(-7, 17, 13, 13, "Flor de hibisco"), f(6, 17.5, 13, 13, "Flor de guayacán"), f(0, 21, 12, 12, "Follaje banano"), f(0, 7.5, 34, 16, "Barro", [12, 12, 40, 40, 14, 14, 60, 60]), f(0, 14, 36, 4, "Teja miel", 45), *[f(x, 7, 3, 10, "Barro", CAPSULA, plano=1) for x in (-10, 0, 10)]]),
    "manzana": ("una manzana", [f(0, 9, 19, 18, "Flor de hibisco", [50, 50, 50, 50, 46, 46, 54, 54]), f(0, 19.5, 1.8, 6, "Caoba", CAPSULA, -10, plano=1), f(5, 20.5, 9, 5, "Follaje banano", [70, 30, 70, 30], 20)]),
    "libro": ("un libro", [f(0, 11, 34, 22, "Violeta", 8), f(-8, 12.4, 15, 19, "Flor crema", [10, 4, 4, 10]), f(8, 12.4, 15, 19, "Flor crema", [4, 10, 10, 4]), *[f(x, y, 9, 1.2, "Madera de portón", CAPSULA, plano=2) for x in (-8, 8) for y in (17, 13, 9)]]),
    "dibujo": ("un dibujo hecho a mano", [f(0, 14, 34, 27, "Flor blanca", 4, 4), f(-7, 18, 9, 9, "Flor de guayacán", plano=2), f(2, 7, 28, 7, "Follaje banano", [50, 50, 10, 10, 90, 90, 10, 10], 4, plano=2), f(8, 14, 9, 9, "Coral", 5, 4, plano=2), f(8, 19.5, 9, 6, "Violeta", [50, 50, 5, 5, 90, 90, 5, 5], 4, plano=2)]),
    "regalo": ("un regalo", [f(0, 11, 27, 22, "Flor de buganvilla", 8), f(0, 11, 5, 22, "Flor de guayacán", 4), f(0, 22, 30, 6, "Flor de buganvilla", 25), f(-5, 28, 11, 7, "Flor de guayacán", [60, 60, 20, 80], -20), f(5, 28, 11, 7, "Flor de guayacán", [60, 60, 80, 20], 20), f(0, 26, 5, 5, "Mostaza")]),
    "juguete": ("un carrito de juguete", [f(0, 12, 36, 13, "Azul cobalto", 30), f(-2, 21, 21, 13, "Azul cobalto", [50, 50, 10, 10, 80, 80, 10, 10]), f(-6.5, 20.5, 7, 7, "Flor crema", 20, plano=3), f(2.5, 20.5, 7, 7, "Flor crema", 20, plano=3), *[f(x, 5.5, 11, 11, "Carbón") for x in (-10, 10)], *[f(x, 5.5, 4.6, 4.6, "Flor de guayacán", plano=2) for x in (-10, 10)]]),
    "osito": ("un osito de peluche", [f(0, 9, 19, 18, "Barro viejo"), f(0, 8, 10, 11, "Crema casa"), *par(9, 14, 7, 11, "Barro viejo", CAPSULA, 40), *par(6, 3, 9, 7, "Barro viejo"), *par(8, 32, 8, 8, "Barro viejo"), f(0, 25, 21, 18, "Barro viejo"), f(0, 22, 9, 7, "Crema casa"), f(0, 24, 3.4, 2.6, "Carbón", plano=0), *par(4.4, 27, 2.2, 2.8, "Carbón", plano=0)]),
    "corazon": ("un corazón de papel", [f(-5.2, 17, 15, 24, "Coral", [50, 50, 40, 0, 32, 32, 60, 0], 45), f(5.2, 17, 15, 24, "Coral", [50, 50, 0, 40, 32, 32, 0, 60], -45)]),
    "estrella": ("una estrella", [f(round(8.2 * math.cos(math.radians(a)), 2), round(18 + 8.2 * math.sin(math.radians(a)), 2), 14, 14, "Flor de guayacán", [0, 74, 0, 74], a - 135) for a in (18, 90, 162, 234, 306)] + [f(0, 18, 15, 15, "Flor de guayacán", plano=2)]),
}
