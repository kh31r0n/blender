"""Los ocho escenarios de los cuentos. Miden 320×240 (un niño mide 100) y el suelo donde se pisa está en y = 0.

    d = Decorado("jardin", "papel"); d.pose(t)     # t de 0 a 1 en el bucle
"""
from construir import *
from definicion import f, par, CAPSULA, OVALO

ANCHO, ALTO, PISO = 320, 240, 34   # PISO: altura del suelo sobre el borde de abajo
VERDES = ["Follaje fresco", "Follaje bosque", "Follaje banano", "Follaje lejano", "Follaje cocotero"]


class Decorado:
    def __init__(s, nombre, estilo, col=None):
        s.e, s.col, s.k, s.partes, s.caen, s.aire = estilo, col or bpy.context.scene.collection, 0, [], [], None; s.r = random.Random(nombre); ESCENARIOS[nombre][1](s)

    def capa(s, formas, fondo, pivote=(0, 0), **mov):
        """Una capa a la profundidad «fondo» (mayor = más lejos) que se mueve alrededor de su pivote."""
        c = Capa(s.e)
        for i, q in enumerate(formas): c.forma({**q, "x": q["x"] - pivote[0], "y": q["y"] - pivote[1]}, q["c"], semilla=s.k * 1000 + i, paso=.05 if len(formas) > 60 else None)
        o = c.hecho(f"Fondo {s.k}", s.col); s.k += 1; s.partes.append((o, fondo, pivote, mov)); u = min(1, max(0, (fondo - 60) / 160))
        if s.aire and fondo < 230: o["bruma"] = (*lin(tonos(s.aire)[3])[:3], .36 * u * u * (3 - 2 * u))
        return o

    def pose(s, t):
        s.caida(t)
        for o, z, p, m in s.partes:
            w = math.sin(2 * math.pi * (m.get("n", 1) * t + m.get("d", 0))); x, y = m.get("xa", 0) * w, m.get("ya", 0) * w
            o.matrix_world = Matrix.Translation((p[0] + x, z, p[1] + y)) @ Matrix.Rotation(-math.radians(m.get("r", 0) + m.get("ra", 0) * w), 4, "Y") @ Matrix.Diagonal((1 + m.get("sxa", 0) * w, 1, 1 + m.get("sya", 0) * w, 1))

    def penumbra(s, caja, z, k=1.0):
        """Mancha de sombra suave, para rincones y para lo que se apoya en el suelo."""
        c = Capa(s.e); c.forma(f(*caja, "Añil", OVALO, plano="sombra"), "Añil"); o = c.hecho(f"Sombra {s.k}", s.col); s.k += 1; o.visible_shadow = False; o.location = (0, z, 0); return o

    # ---------- piezas ----------
    def cielo(s, c, c2=None, astro=None):
        s.aire = c
        s.capa([f(0, 100, 420, 320, c, 0, plano=2), f(0, 40, 460, 150, c2 or c, OVALO, plano=3)], 260)
        if astro: s.capa([f(0, 0, 52, 52, astro, plano=3), f(0, 0, 38, 38, astro, plano=2)], 250, (0, 0), sxa=.03, sya=.03); s.partes[-1] = (s.partes[-1][0], 250, (108, 168), s.partes[-1][3]); s.partes[-1][0].visible_shadow = False
    def nube(s, x, y, k=1.0, d=0.0, c="Flor blanca"): s.capa([f(x - 17 * k, y, 28 * k, 20 * k, c), f(x + 17 * k, y - 1, 30 * k, 19 * k, c), f(x, y + 6 * k, 34 * k, 29 * k, c), f(x, y - 6 * k, 66 * k, 12 * k, c, CAPSULA)], 235, xa=5, d=d).visible_shadow = False
    def loma(s, x, y, w, h, c, z): s.capa([f(x, y - h / 2, w, h, c)], z)
    def suelo(s, c, c2, matas=46):
        s.capa([f(0, -60, 520, 130, c, [50, 50, 0, 0, 14, 14, 0, 0])], 30); g = []
        for _ in range(matas): x, y = s.r.uniform(-165, 165), s.r.uniform(-32, 1); [g.append(f(x + k * 2.2 * (e := .62 - y * .03), y + 3.4 * e, 2.2 * e, 8 * e, c2, [90, 90, 50, 50], -k * 16)) for k in (-1, 0, 1)]
        s.capa(g, 27, (0, -20), xa=.5)
    def hojas(s, bolas, colores, n, L=11):
        """Copa hecha hoja a hoja: las de abajo a la izquierda, en sombra; las de arriba a la derecha, al sol."""
        q = [f(x, y, 2 * r * .93, 2 * r * .93, colores[0]) for x, y, r in bolas]; h = []
        area = sum(r * r for *_, r in bolas)
        for x, y, r in bolas:
            for _ in range(int(n * r * r / area)):
                a, u = s.r.uniform(0, 6.283), math.sqrt(s.r.random()) * r; px, py = x + math.cos(a) * u, y + math.sin(a) * u; l = (px - x) / r * .5 + (py - y) / r * .8 + s.r.uniform(-.45, .45)
                h.append((l, f(px, py, L * s.r.uniform(.42, .6), L * s.r.uniform(.8, 1.15), colores[min(len(colores) - 1, max(0, int((l + 1) / 2 * len(colores))))], [90, 90, 50, 50, 70, 70, 40, 40], s.r.uniform(-70, 70))))
        return q + [x for _, x in sorted(h, key=lambda t: t[0])]
    def arbol(s, x, y, k=1.0, colores=("Follaje bosque", "Follaje fresco", "Follaje banano"), z=80, tronco="Corteza cálida", d=0.0, n=190):
        s.capa([f(x, y + 27 * k, 13 * k, 62 * k, tronco, [30, 30, 50, 50, 10, 10, 6, 6]), f(x + 9 * k, y + 50 * k, 6 * k, 30 * k, tronco, CAPSULA, -36), f(x - 9 * k, y + 48 * k, 6 * k, 28 * k, tronco, CAPSULA, 36)], z)
        s.capa(s.hojas([(x, y + 92 * k, 33 * k), (x - 28 * k, y + 74 * k, 25 * k), (x + 28 * k, y + 76 * k, 26 * k), (x, y + 68 * k, 26 * k)], colores, int(n * k), 11 * max(.7, k)), z - 6, (x, y + 40 * k), ra=1.1, d=d)
    def mata(s, x, y, k, colores, z, d=0.0, flor=None):
        q = s.hojas([(x, y + 11 * k, 14 * k), (x - 14 * k, y + 7 * k, 10 * k), (x + 14 * k, y + 8 * k, 11 * k)], colores, int(80 * k), 8)
        if flor: q += [w for _ in range(int(9 * k)) for w in s.florecita(x + s.r.uniform(-20, 20) * k, y + s.r.uniform(6, 22) * k, 5.4, flor)]
        s.capa(q, z, (x, y), ra=1.3, d=d)
    def florecita(s, x, y, t, c, centro="Flor de guayacán"): return [f(x + math.cos(a) * t * .36, y + math.sin(a) * t * .36, t * .62, t * .62, c) for a in [i * 1.2566 + .3 for i in range(5)]] + [f(x, y, t * .42, t * .42, centro, plano=2)]
    def flores(s, xs, z, colores, y0=-6):
        for i, x in enumerate(xs):
            h = s.r.uniform(12, 22); y = y0 + s.r.uniform(-6, 4); c = colores[i % len(colores)]
            s.capa([f(x, y + h / 2, 1.5, h, "Follaje bosque", CAPSULA), f(x + 3, y + h * .4, 7, 3.4, "Follaje fresco", [70, 40, 70, 40], 28), *s.florecita(x, y + h, 11, c)], z, (x, y), ra=4, d=s.r.random())
    def casa(s, x, y, w, h, muro, techo, z, puerta="Verde puerta", ventanas=2, letrero=None):
        q = [f(x, y + h / 2, w, h, muro, 2), f(x, y + 4, w, 8, "Rojo zócalo", 0)]; T = h * .42; n = int(w / 9)
        for fila in range(4):   # tejas en hileras
            an = w * (1.16 - fila * .11); m = max(3, int(an / 9)); q += [f(x - an / 2 + an / m * (i + .5), y + h + fila * T / 4.4 + 2, an / m * 1.06, T / 3.1, techo, [40, 40, 50, 50, 30, 30, 70, 70]) for i in range(m)]
        px = x if ventanas == 2 else x - w * .22
        q += [f(px, y + h * .27, w * .2, h * .54, puerta, [40, 40, 0, 0, 18, 18, 0, 0]), f(px + w * .06, y + h * .26, 2.4, 2.4, "Flor de guayacán", plano=2)]
        for vx in ((-.32, .32) if ventanas == 2 else (.2,)):
            vw = w * (.19 if ventanas == 2 else .42); q += [f(x + vx * w, y + h * .55, vw * 1.2, h * .36, "Madera de portón", 8), f(x + vx * w, y + h * .55, vw, h * .3, "Flor de guayacán", 5, plano=3), f(x + vx * w, y + h * .55, 1.6, h * .3, "Madera de portón", 0, plano=1), f(x + vx * w, y + h * .55, vw, 1.6, "Madera de portón", 0, plano=1)]
        s.capa(q, z)
    def delante(s, colores, flor=None):
        """Hojas grandes en las esquinas de abajo, tan cerca de la cámara que salen desenfocadas."""
        for q, x, y, k in ((-1, -166, -46, 1.0), (1, 168, -48, .9)):
            h = [f(x + math.sin(a) * L * .46, y + math.cos(a) * L * .46, 13 * k, L, colores[i % len(colores)], [90, 90, 50, 50, 80, 80, 20, 20], -math.degrees(a)) for i, (a, L) in enumerate((q * -b, l * k) for b, l in ((-1.0, 40), (-.6, 56), (-.15, 66), (.3, 60), (.75, 48)))]
            s.capa(h + (s.florecita(x - q * 13, y + 30 * k, 17 * k, flor) if flor else []), -150, (x, y - 20), ra=.8, d=.2 + q * .2)
    def hojarasca(s, desde, hasta, c, nervio, z, d=0.0, n=5, t=11, vaiven=11):
        """Hojas que se sueltan de un árbol, bajan despacio meciéndose y se posan. Son `n` copias de la misma hoja repartidas en un
        solo camino: en cada bucle, cada una acaba donde empezó la siguiente, así que la caída dura `n` bucles y no hay saltos."""
        c1 = Capa(s.e); c1.forma(f(0, 0, t, t, c, [4, 92, 4, 92, 4, 92, 4, 92], -45), c, semilla=s.k * 1000); c1.forma(f(0, -t * .16, .9, t * 1.25, nervio, CAPSULA), nervio, semilla=s.k * 1000 + 1)
        o = c1.hecho(f"Hoja {s.k}", s.col); s.k += 1
        for i in range(n):
            if i: o = bpy.data.objects.new(o.name, o.data); s.col.objects.link(o)
            s.caen.append((o, desde, hasta, z, (i + d) / n, n, vaiven))
    def caida(s, t):
        for o, (x0, y0), (x1, y1), z, d, n, A in s.caen:
            p = (d + t / n) % 1; posa = 1 - 1 / n; u = min(1, p / posa); m = 2 * math.pi * 1.75 * u; amor = min(1, (1 - u) * 4)   # el último bucle lo pasa en el suelo
            k = min(1, p * n / .8) if p < .5 else min(1, (1 - p) * n / .8); k = max(.001, k * k * (3 - 2 * k))
            x, y = x0 + (x1 - x0) * u + A * math.sin(m) * amor, y0 + (y1 - y0) * u + 3 * math.cos(2 * m) * amor * min(1, u * 6)
            o.matrix_world = Matrix.Translation((x, z, y)) @ Matrix.Rotation(-math.radians(62 + 34 * math.cos(m) * amor), 4, "Y") @ Matrix.Diagonal((k * .8, 1, k, 1))


def jardin(s):
    s.cielo("Azul cielo", "Flor crema", "Flor de guayacán"); s.nube(-95, 172); s.nube(20, 186, .7, .4); s.loma(-90, 62, 300, 120, "Follaje lejano", 200); s.loma(110, 50, 300, 110, "Follaje olivo", 190)
    s.casa(-98, 0, 84, 66, "Crema tapia", "Teja roja", 120); s.arbol(118, -2, 1.12, z=95, d=.3)
    s.capa([f(x, 13, 7, 30, "Blanco cal", [50, 50, 6, 6, 18, 18, 2, 2]) for x in range(-170, 176, 12)] + [f(0, y, 350, 4, "Blanco cal", 10) for y in (8, 19)], 70)
    s.suelo("Follaje banano", "Follaje fresco"); s.mata(-140, -6, 1.1, ("Follaje bosque", "Follaje fresco"), 24, .2, "Flor de buganvilla"); s.mata(146, -10, 1.0, ("Follaje bosque", "Follaje banano"), 24, .6, "Flor de hortensia")
    s.flores((-104, -84, 96, 112, 130), 20, ["Flor de flamboyán", "Flor blanca", "Flor de jacaranda"], -14); s.hojarasca((96, 96), (62, -16), "Follaje fresco", "Follaje bosque", 12); s.delante(("Follaje bosque", "Follaje cocotero"), "Flor de hibisco")


def bosque(s):
    s.cielo("Verde menta", "Flor crema"); s.loma(0, 70, 460, 130, "Follaje lejano", 215)
    for i, x in enumerate((-150, -112, -66, 58, 104, 150)): s.arbol(x, 8 + (i % 2) * 6, .95 + (i % 3) * .1, ("Follaje cocotero", "Follaje lejano", "Follaje eucalipto"), 170 - i, "Corteza gris", i * .17, 130)
    s.arbol(-138, -4, 1.65, ("Follaje bosque", "Follaje fresco", "Follaje banano"), 90, "Corteza cálida", .1, 210); s.arbol(146, -6, 1.7, ("Follaje bosque", "Follaje fresco", "Follaje lima"), 84, "Corteza cálida", .55, 210)
    s.suelo("Follaje fresco", "Follaje bosque", 60); s.capa([q for x, y, k in ((-92, -14, 1), (-82, -18, .65), (104, -16, .9)) for q in (f(x, y + 5 * k, 6 * k, 13 * k, "Flor crema", 45), f(x, y + 13 * k, 19 * k, 12 * k, "Rojo colonial", [50, 50, 30, 30, 85, 85, 15, 15]), f(x - 4 * k, y + 14 * k, 3.4 * k, 3 * k, "Flor blanca", plano=3), f(x + 4 * k, y + 15 * k, 3 * k, 2.6 * k, "Flor blanca", plano=3))], 22)
    s.mata(-150, -20, 1.2, ("Follaje bosque", "Follaje cocotero"), 18, .3); s.mata(152, -22, 1.2, ("Follaje bosque", "Follaje banano"), 18, .8); s.hojarasca((-112, 124), (-66, -18), "Follaje lima", "Follaje fresco", 12); s.delante(("Follaje cocotero", "Follaje bosque"))


def rio(s):
    s.cielo("Azul cielo", "Flor rosa pálido", "Flor de guayacán"); s.nube(-60, 178, .9); s.nube(48, 164, .6, .5); s.loma(-120, 78, 280, 140, "Follaje eucalipto", 215); s.loma(110, 92, 300, 160, "Follaje lejano", 210); s.loma(0, 44, 480, 80, "Follaje banano", 190)
    s.arbol(-134, 26, .95, z=160, d=.2); s.arbol(136, 26, .85, ("Arce rojo", "Arce naranja", "Otoño amarillo"), 160, d=.7)
    s.capa([f(0, 16, 460, 46, "Turquesa", 0)], 130); s.capa([f(s.r.uniform(-165, 165), y, s.r.uniform(16, 44), 2.6, "Flor blanca", CAPSULA, plano=3) for y in (32, 27, 22, 17, 12, 8) for _ in range(5)], 126, xa=9); s.capa([f(s.r.uniform(-165, 165), y, s.r.uniform(20, 50), 2.8, "Verde mar", CAPSULA, plano=2) for y in (30, 24, 19, 14, 9) for _ in range(4)], 128, xa=-7, d=.25)
    s.suelo("Follaje fresco", "Follaje bosque"); s.capa([f(x, y, w, w * .62, "Gris piedra", [50, 50, 40, 40, 62, 62, 38, 38]) for x, y, w in ((-128, 2, 34), (-104, -4, 20), (120, 0, 30), (142, -8, 24), (98, -6, 14))], 26)
    for i, x in enumerate((-152, -145, -139, 154, 148)): s.capa([f(x, 18, 1.8, 42, "Follaje bosque", CAPSULA), f(x, 40, 5.4, 15, "Caoba", CAPSULA)], 24, (x, -4), ra=3, d=i * .2)
    s.flores((-92, 88, 110), 20, ["Flor de lavanda", "Flor blanca", "Flor coral"], -16); s.delante(("Follaje bosque", "Follaje eucalipto"))


def colina(s):
    s.cielo("Flor melocotón", "Flor de guayacán", "Flor de flamboyán"); s.nube(-90, 176, 1, 0, "Flor de cerezo"); s.nube(10, 190, .7, .4, "Flor de cerezo"); s.loma(-120, 84, 320, 150, "Lila", 220); s.loma(130, 74, 320, 140, "Flor de jacaranda", 215); s.loma(-20, 54, 480, 100, "Follaje ciruelo", 200)
    s.loma(110, 34, 380, 80, "Follaje olivo", 150); s.arbol(112, 12, 1.25, ("Arce rojo", "Arce naranja", "Otoño amarillo"), 100, d=.2, n=230); s.casa(-128, 12, 44, 34, "Blanco cal", "Teja miel", 140)
    s.suelo("Follaje olivo", "Follaje fresco", 60); s.flores((-150, -132, -112, -96, 94, 116, 136, 152), 20, ["Flor de guayacán", "Flor de hibisco", "Flor blanca"], -14); s.hojarasca((92, 112), (48, -16), "Arce naranja", "Arce rojo", 12); s.delante(("Follaje bosque", "Follaje olivo"), "Flor de guayacán")


def pueblo(s):
    s.cielo("Azul cielo", "Flor crema", "Flor de guayacán"); s.nube(-70, 186, .8); s.loma(0, 84, 460, 130, "Follaje lejano", 215)
    s.casa(-122, 4, 84, 92, "Rosa palo", "Teja roja", 130, "Azul cobalto"); s.casa(-32, 4, 78, 76, "Amarillo sol", "Teja vieja", 135, "Verde puerta"); s.casa(126, 4, 86, 88, "Verde salvia", "Teja miel", 130, "Rojo colonial"); s.casa(50, 4, 66, 104, "Blanco cal", "Teja pizarra", 138, "Violeta", 1)
    s.capa([f(0, -60, 520, 130, "Piedra rosada", 0)], 30); q = [f(x + (i % 2) * 9, y, 17, 6.4, ["Crema casa", "Piedra rosada", "Rosa palo"][(i + j) % 3], 45) for i, y in enumerate((0, -7, -14, -21, -28, -35)) for j, x in enumerate(range(-172, 180, 18))]; s.capa(q, 27)
    c = ["Coral", "Flor de guayacán", "Turquesa", "Flor de buganvilla", "Azul cielo", "Verde menta"]; b = [f(x, 134 - 20 * math.cos(x / 178 * 1.57) + 10, 10, 13, c[i % 6], [0, 0, 100, 100, 0, 0, 100, 100]) for i, x in enumerate(range(-168, 176, 16))]; s.capa(b, 60, (0, 150), ya=1, xa=.8)
    for x, d in ((-146, .1), (148, .5)): s.capa([f(x, 4, 24, 18, "Barro", [10, 10, 30, 30, 10, 10, 30, 30]), f(x, 13, 27, 5, "Teja roja", 40)], 24); s.mata(x, 12, .9, ("Follaje bosque", "Follaje fresco"), 22, d, "Flor de hibisco")


def _cuarto(s, muro, piso, friso):
    s.capa([f(0, 110, 420, 260, muro, 0, plano=2)] + [f(x, 120, 9, 250, muro, 0, plano=3) for x in range(-170, 176, 28)], 182); s.capa([f(0, 6, 420, 12, friso, 0)], 180); s.capa([f(0, -44, 420, 92, piso, 0, plano=2)], 178); s.capa([f(x, y, 60, 1.4, piso, 0, plano=1) for i, y in enumerate((-8, -18, -29)) for x in range(-190 + i * 22, 200, 66)], 177)
    s.penumbra((0, 1, 470, 34), 176); s.penumbra((-190, 110, 130, 330), 181, .8); s.penumbra((190, 110, 130, 330), 181, .8)   # el rincón y las esquinas, más oscuros
def _ventana(s, x, y, w, h, noche=False):
    s.capa([f(x, y, w + 12, h + 12, "Madera de portón", 6), f(x, y, w, h, "Añil" if noche else "Azul cielo", 3, plano=0 if noche else 2)], 170)
    if noche: s.capa([f(x + w * .2, y + h * .2, 17, 17, "Flor crema", plano=2), f(x + w * .2 - 6, y + h * .2 + 3, 15, 15, "Añil", plano=0)], 168); s.capa([f(x + a * w, y + b * h, 2.4, 2.4, "Flor crema", plano=3) for a, b in ((-.35, .3), (-.2, -.05), (-.38, -.25), (.05, .38), (.0, -.3), (.36, -.12))], 167, (x, y), sxa=.04, sya=.04)
    else: s.capa([f(x, y - h * .38, w, h * .3, "Follaje lejano", [50, 50, 0, 0, 90, 90, 0, 0], plano=2), f(x + w * .2, y + h * .15, 15, 15, "Flor de guayacán", plano=2)], 168)
    s.capa([f(x, y, 3, h, "Madera de portón", 0), f(x, y, w, 3, "Madera de portón", 0), f(x, y - h / 2 - 7, w + 20, 5, "Madera de portón", 25)], 165)


def cuarto(s):
    _cuarto(s, "Flor de jacaranda", "Barro", "Lila"); _ventana(s, -34, 128, 74, 74, True)
    for q, d in ((-1, 0), (1, .5)): x = -34 + q * 48; s.capa([f(x, 124, 21, 100, "Rosa palo", [20, 20, 40, 40, 6, 6, 8, 8]), f(x - 4, 124, 3, 94, "Rosa palo", 30, plano=1), f(x + 5, 124, 3, 94, "Rosa palo", 30, plano=1)], 160, (x, 174), ra=.9, d=d)
    s.capa([f(-34, 177, 132, 4, "Caoba", CAPSULA)], 158); s.capa([f(120, 34, 104, 40, "Madera de portón", 8), f(170, 50, 14, 90, "Madera de portón", [40, 40, 6, 6, 8, 8, 2, 2]), f(112, 48, 104, 26, "Turquesa", [30, 30, 20, 20, 50, 50, 20, 20]), f(148, 64, 42, 20, "Flor crema", 45), *[f(x, y, 7, 7, "Flor de guayacán", plano=2) for x, y in ((78, 48), (98, 52), (116, 46), (92, 41))]], 120)
    s.capa([f(-132, 24, 40, 52, "Barro viejo", 5), f(-132, 33, 32, 15, "Barro", 8), f(-132, 14, 32, 15, "Barro", 8), f(-132, 33, 4, 4, "Flor de guayacán", plano=2), f(-132, 14, 4, 4, "Flor de guayacán", plano=2), f(-132, 58, 6, 18, "Mostaza", 20), f(-132, 73, 34, 24, "Flor de guayacán", [60, 60, 20, 20, 90, 90, 12, 12])], 120)
    s.capa([f(0, -20, 230, 34, "Flor de cerezo"), f(0, -20, 196, 26, "Rosa palo"), f(0, -20, 158, 18, "Flor crema")], 60); s.capa([f(x, 196, 8, 8, "Flor crema", [50] * 8, plano=3) for x in range(-160, 170, 22)], 179, (0, 200), ya=1.4)


def cocina(s):
    _cuarto(s, "Flor crema", "Teja miel", "Verde menta"); _ventana(s, 0, 134, 76, 62)
    s.capa([f(-122, 26, 96, 60, "Turquesa", 3), f(-122, 58, 104, 7, "Madera de portón", 20), f(-145, 26, 38, 44, "Verde menta", 6), f(-100, 26, 38, 44, "Verde menta", 6), f(-129, 30, 3.6, 3.6, "Flor de guayacán", plano=2), f(-116, 30, 3.6, 3.6, "Flor de guayacán", plano=2)], 130)
    s.capa([f(124, 30, 78, 68, "Blanco cal", 6), f(124, 24, 56, 34, "Carbón", 8), f(124, 24, 46, 24, "Flor coral", 8, plano=2), f(124, 66, 84, 7, "Gris piedra", 25), *[f(x, 52, 6, 6, "Rojo colonial", plano=2) for x in (102, 116, 131, 146)]], 130); s.capa([f(110, 78, 32, 20, "Rojo colonial", [12, 12, 30, 30]), f(110, 89.5, 34, 4, "Granate", 45), f(110, 93, 5, 5, "Granate")], 125)
    for i in range(3): s.capa([f(110 + i * 4 - 4, 104 + i * 13, 7, 12, "Flor blanca", plano=3)], 124, (110, 100), xa=2.6, ya=2.5, d=i * .33)
    s.capa([f(-122, 130, 84, 5, "Madera de portón", 25), f(124, 134, 78, 5, "Madera de portón", 25), *[f(x, 141, 15, 17, c, [14, 14, 24, 24]) for x, c in ((-150, "Coral"), (-130, "Mostaza"), (-110, "Verde menta"))], f(-92, 140, 14, 15, "Lila", [6, 6, 50, 50]), *[f(x, 145, 19, 17, c) for x, c in ((104, "Azul cielo"), (124, "Rosa palo"), (144, "Azul cielo"))]], 175)
    s.capa([f(-136, 68, 20, 15, "Barro", [8, 8, 34, 34])], 122); s.mata(-136, 72, .75, ("Follaje bosque", "Follaje banano"), 120, .3); s.capa([f(-104, 65, 26, 6, "Flor blanca", CAPSULA), f(-110, 71, 11, 11, "Flor de hibisco"), f(-99, 71, 11, 11, "Flor de guayacán"), f(-104, 78, 10, 10, "Follaje banano")], 121)
    s.capa([f(0, -22, 210, 30, "Coral"), f(0, -22, 176, 22, "Flor crema"), f(0, -22, 140, 15, "Coral")], 60)


def panaderia(s):
    _cuarto(s, "Rosa palo", "Barro viejo", "Barro")
    s.capa([f(0, 172, 176, 30, "Barro viejo", 14), f(0, 172, 164, 21, "Barro", 14)] + [f(x, 172, 17, 10, "Mostaza", [50, 50, 40, 40, 70, 70, 30, 30]) for x in (-50, 50)] + [f(x, 172, 12, 12, "Flor de guayacán", plano=2) for x in (-20, 0, 20)], 174)
    pan = lambda x, y, k=1: [f(x, y, 25 * k, 13 * k, "Mostaza", [50, 50, 30, 30, 80, 80, 20, 20]), *[f(x + a * k, y + 2 * k, 2 * k, 7 * k, "Flor crema", CAPSULA, -24, plano=2) for a in (-6, 0, 6)]]
    q = []
    for y in (84, 118): q += [f(0, y - 9, 236, 6, "Madera de portón", 25)] + [w for i, x in enumerate(range(-98, 110, 33)) for w in (pan(x, y) if (i + y) % 3 else [f(x, y, 20, 15, "Barro", [50, 50, 30, 30, 90, 90, 10, 10]), f(x, y + 5, 21, 8, "Flor de cerezo", [50, 50, 40, 40]), f(x, y + 10, 5, 5, "Flor de hibisco")])]
    s.capa(q, 175); s.capa([f(134, 60, 66, 128, "Rojo zócalo", [50, 50, 0, 0, 30, 30, 0, 0]), f(134, 44, 42, 46, "Caoba", [50, 50, 4, 4, 70, 70, 4, 4]), f(134, 34, 36, 22, "Flor de flamboyán", [50, 50, 10, 10, 60, 60, 10, 10], plano=2)], 140)
    for i, x in enumerate((124, 134, 144)): s.capa([f(x, 32, 9, 20 + (i % 2) * 6, "Flor de guayacán", [90, 90, 50, 50, 90, 90, 40, 40], plano=2)], 138, (x, 24), sya=.22, n=2, d=i * .33)
    s.capa([f(-112, 22, 118, 58, "Barro", 4), f(-112, 53, 128, 8, "Caoba", 25), *[f(x, 22, 26, 42, "Madera de portón", 6) for x in (-148, -112, -76)]], 110); s.capa(pan(-134, 63, 1.1) + pan(-104, 63, 1.1) + [f(-76, 66, 17, 18, "Turquesa", [10, 10, 34, 34])], 106)
    s.capa([f(142, 4, 34, 26, "Crema casa", [14, 14, 40, 40, 12, 12, 40, 40]), f(142, 17, 30, 9, "Flor blanca")], 60)


ESCENARIOS = {"jardin": ("El jardín", jardin), "bosque": ("El bosque", bosque), "rio": ("El río", rio), "colina": ("La colina al atardecer", colina), "pueblo": ("La plaza del pueblo", pueblo), "cuarto": ("El cuarto, de noche", cuarto), "cocina": ("La cocina", cocina), "panaderia": ("La panadería", panaderia)}


def encuadre(sc): return camara(sc, ANCHO, (0, ALTO / 2 - PISO))
