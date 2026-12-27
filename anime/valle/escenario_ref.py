"""Decorado propio del plano 30: cada pieza va donde cae en la captura (1923x1081), con cámara de frente."""
from math import sin, cos, pi, tau
from random import Random
import bpy, bmesh
from mathutils import Vector as V, Matrix
import carpinteria_taller as C
import relieve as R
import olivar as O
import tema_anime as T
from canteria import Obra, M

H, F, HOR, CX = 1.75, 1500.0, 430.0, 961.5
r = Random(7)
OJO = V((-3.0, -7.0, H))


def p(px, py, d):
    """Punto local que se ve en el píxel (px, py) a la profundidad d."""
    return V((OJO.x + (px - CX) * d / F, OJO.y + d, H + (HOR - py) * d / F))


def suelo(px, py):
    return p(px, py, F * H / (py - HOR))


def viga(a, p0, p1, ancho, alto, mat, jitter=0.0):
    """Madero escuadrado entre dos puntos, con las testas algo irregulares."""
    d = p1 - p0
    lado = d.cross(V((0, 0, 1)))
    lado = lado.normalized() if lado.length > 1e-4 else V((1, 0, 0))
    alza = lado.cross(d).normalized()
    v = []
    for q in (p0, p1):
        for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(q + lado * s * ancho / 2 + alza * t * alto / 2 + V([r.uniform(-jitter, jitter) for _ in range(3)]))
    a.caras(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)


def piedras(nombre, col, x0, x1, y, z0, alto, fondo, clave="cal", hilada=.22, largo=(.24, .55), cuadrada=False, linea=.008):
    bm = bmesh.new()
    z = 0.0
    while z < max(alto(x0), alto((x0 + x1) / 2), alto(x1)):
        x = x0 + r.uniform(0, .15)
        while x < x1:
            w = r.uniform(*largo)
            if z + hilada * .5 < alto(x):
                c = V((x + w / 2, y + r.uniform(-.02, .02), z0 + z + hilada / 2))
                if cuadrada:
                    res = bmesh.ops.create_cube(bm, size=1)
                    for v in res["verts"]:
                        v.co = c + V((v.co.x * (w - .015), v.co.y * fondo, v.co.z * (hilada - .015))) + V([r.uniform(-.012, .012) for _ in range(3)])
                else:
                    C.piedra_suelta(bm, c, w, hilada * r.uniform(1.0, 1.3), fondo)
            x += w * (1 if cuadrada else .93)
        z += hilada
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[clave])
    o = R.objeto(nombre, me, col, C.BASE)
    T.linea(o, "Castaño", linea)


def arquitectura(col):
    a = Obra()     # tierra apisonada
    a.bloque(OJO.x, OJO.y + 9, -.12, 22, 16, .115, "suelo")
    C.montar(a, "30 · Suelo de tierra", col, 0)
    # muro del fondo, de sillería desigual, y el mampuesto de la derecha
    y = OJO.y + 7.5
    piedras("30 · Muro del taller", col, p(250, 0, 7.5).x, p(965, 0, 7.5).x, y, 0, lambda x: 3.05, .3, "muro", .26, (.3, .7), True, .006)
    a = Obra()     # trasdós: sin él, el sol de atrás se cuela por las juntas
    a.bloque(p(607, 0, 7.5).x, y + .17, 0, p(955, 0, 7.5).x - p(262, 0, 7.5).x, .04, 2.9, "muro")
    C.montar(a, "30 · Trasdós", col, 0)
    piedras("30 · Poyo", col, p(330, 0, 7.25).x, p(680, 0, 7.25).x, OJO.y + 7.25, 0, lambda x: .72, .35, "cal", .24, (.3, .6), True)
    x0, x1 = p(955, 0, 8.6).x, p(1340, 0, 8.6).x
    piedras("30 · Mampostería", col, x0, x1, OJO.y + 8.6, 0, lambda x: 2.05 - 1.0 * max(0, (x - x0) / (x1 - x0) - .45), .34)
    a = Obra()     # hueco oscuro a la izquierda del muro
    a.bloque(p(215, 0, 7.6).x, OJO.y + 7.65, 0, .75, .1, 3.0, "pano")
    C.montar(a, "30 · Hueco", col, 0)
    a = Obra()     # postes, con sus basas
    iz, de = p(222, 0, 4.9), p(1566, 0, 7.8)
    viga(a, V((iz.x, iz.y, .25)), V((iz.x + .03, iz.y, 3.35)), .40, .40, "cedro", .012)
    viga(a, V((de.x, de.y, .28)), V((de.x, de.y, 3.12)), .22, .22, "cedro", .006)
    viga(a, V((iz.x - .55, iz.y + .15, 0)), V((iz.x - .5, iz.y + .15, 3.4)), .2, .2, "viga", .008)
    viga(a, V((de.x, de.y, 2.55)), V((de.x - .55, de.y, 3.06)), .09, .12, "cedro")
    viga(a, V((iz.x, iz.y, 2.45)), V((iz.x + .6, iz.y, 2.95)), .1, .14, "cedro")
    viga(a, p(455, 185, 7.3), p(520, 115, 7.3), .09, .12, "cedro")
    C.montar(a, "30 · Postes", col, .009)
    for q, w in ((iz, .56), (de, .34)):
        piedras("30 · Basa", col, q.x - w / 2, q.x + w / 2, q.y, 0, lambda x: .26, w, "cal", .26, (w, w), True)
    a = Obra()     # techo: carrera delantera, pares hacia el muro y cañizo abierto
    x_iz, x_de = iz.x - 2.6, de.x + .35
    z_del = lambda x: 2.98 + .14 * (x - iz.x) / (de.x - iz.x)
    y_del = lambda x: iz.y + (de.y - iz.y) * max(0, min(1, (x - iz.x) / (de.x - iz.x)))
    viga(a, V((x_iz, y_del(x_iz), z_del(x_iz))), V((iz.x, iz.y, z_del(iz.x))), .2, .2, "viga", .006)
    viga(a, V((iz.x, iz.y, z_del(iz.x))), V((x_de, de.y, z_del(x_de))), .18, .2, "cedro", .006)
    muro_y = OJO.y + 7.7
    viga(a, V((x_iz, muro_y, 3.12)), V((x_de, muro_y + .2, 3.2)), .2, .18, "viga", .006)
    x = x_iz + .1
    while x < x_de:
        viga(a, V((x, y_del(x) - 1.3, z_del(x) + .14)), V((x + r.uniform(-.04, .04), muro_y + .35, 3.29)), .10, .11, "viga", .008)
        x += .56
    x = x_iz
    while x < x_de:
        viga(a, V((x, y_del(x) - r.uniform(1.35, 1.8), z_del(x) + .235)), V((x + r.uniform(-.06, .06), muro_y + r.uniform(.3, .6), 3.38)),
             r.uniform(.055, .085), .035, "canna", .006)
        x += r.uniform(.09, .135)
    for k in (.12, .38, .64, .9):
        viga(a, V((x_iz, iz.y + (muro_y - iz.y) * k, 3.2 + .1 * k)), V((x_de, de.y + (muro_y - de.y) * k, 3.3)), .07, .07, "viga", .006)
    C.montar(a, "30 · Techo", col, .006)


def banco(a, izq, der, z, fondo, grueso):
    """Tablero de borde delantero izq→der con dos caballetes abiertos."""
    d = (der - izq).normalized()
    n = V((-d.y, d.x, 0))
    for i in range(3):
        k = n * (i + .5) * fondo / 3
        viga(a, V((izq.x, izq.y, z - grueso / 2)) + k - d * r.uniform(0, .06), V((der.x, der.y, z - grueso / 2)) + k + d * r.uniform(0, .08),
             fondo / 3 - .006, grueso, "tabla", .006)
    largo = (V((der.x, der.y, 0)) - V((izq.x, izq.y, 0))).length
    for t in (.14, .80):
        c = V((izq.x, izq.y, 0)) + d * largo * t
        for lado in (.06, fondo - .06):
            for s in (-1, 1):
                viga(a, c + n * lado + d * s * .24, c + n * lado + d * s * .06 + V((0, 0, z - grueso)), .085, .085, "cedro", .004)
            viga(a, c + n * lado - d * .17 + V((0, 0, .27)), c + n * lado + d * .17 + V((0, 0, .27)), .05, .07, "cedro")
        viga(a, c + n * .02 + V((0, 0, z - grueso - .05)), c + n * (fondo - .02) + V((0, 0, z - grueso - .05)), .1, .1, "cedro")


def muebles(col):
    a = Obra()
    iz, de = p(350, 678, 5.55), p(1180, 631, 6.85)
    banco(a, iz, de, .83, .68, .17)
    banco(a, p(975, 590, 7.0), p(1545, 598, 6.9), .96, .6, .17)
    for y_ in (0, 1):     # tablón claro y madero sobre el banco largo
        viga(a, p(820, 652 - y_, 6.45) + V((0, y_ * .02, 0)), p(1125, 628 - y_, 6.95), .1 - y_ * .05, .075, "viruta" if not y_ else "tabla")
    a.bloque(p(1020, 0, 6.75).x, OJO.y + 6.75, .83, .34, .16, .10, "cedro")
    # cepillos, mazo y sierras de arco
    for px, py, d, w in [(400, 660, 5.75, .3), (500, 655, 5.95, .2), (1330, 596, 7.1, .26), (1460, 590, 7.15, .2)]:
        q = p(px, py, d)
        z = .83 if px < 900 else .96
        a.bloque(q.x, q.y, z, w, .11, .075, "cedro")
        viga(a, V((q.x - .02, q.y, z + .07)), V((q.x + .06, q.y, z + .2)), .04, .04, "nogal")
    for px, d, z in [(930, 7.3, .96), (1130, 7.25, .96), (1420, 7.2, .96)]:
        x, y = p(px, 0, d).x, OJO.y + d
        viga(a, V((x, y, z + .02)), V((x + .55, y, z + .06)), .05, .04, "nogal")
        viga(a, V((x, y, z)), V((x - .06, y, z + .42)), .045, .045, "tabla")
        viga(a, V((x + .55, y, z)), V((x + .6, y, z + .3)), .045, .045, "tabla")
        viga(a, V((x - .02, y, z + .22)), V((x + .58, y, z + .2)), .025, .02, "cedro")
    # tablón en cuña delante del banco y recortes debajo
    viga(a, suelo(440, 990), p(300, 610, 5.5), .2, .09, "tabla", .008)
    viga(a, suelo(520, 940), p(400, 690, 5.6), .12, .09, "cedro", .008)
    for i in range(5):     # vigas amontonadas junto al poste
        a_ = [(-40, 690, 250, 790, 4.25, .16), (-60, 800, 200, 850, 4.0, .19), (20, 752, 215, 850, 4.45, .13), (-40, 900, 320, 990, 4.05, .17), (60, 935, 420, 960, 4.4, .11)][i]
        viga(a, p(a_[0], a_[1], a_[4]), p(a_[2], a_[3], a_[4] + .2), a_[5], a_[5], "tabla" if i % 2 else "cedro", .008)
    for i in range(22):    # pila de tablas bajo el segundo banco
        x = p(1340, 0, 7.15).x + r.uniform(-.2, .2)
        y, z = OJO.y + 7.0 + (i % 3) * .17, (i // 3) * .075
        viga(a, V((x - .35, y, z + .04)), V((x + r.uniform(.25, .5), y + r.uniform(-.06, .06), z + .04)), .14, .065, r.choice(["tabla", "nogal", "cedro"]), .006)
    for px, py, d, lx in [(300, 930, 7.0, -.15), (345, 930, 7.15, .1), (420, 920, 7.25, .22), (1010, 830, 7.35, -.2), (1080, 830, 7.4, -.3), (1120, 820, 7.45, -.1),
                          (80, 900, 5.6, .35), (130, 880, 5.8, .2), (30, 870, 5.4, .5)]:
        x, y = p(px, 0, d).x, OJO.y + d - .12
        viga(a, V((x, y - .25, 0)), V((x + lx, y + .2, r.uniform(1.7, 2.6))), r.uniform(.07, .13), .055, r.choice(["tabla", "cedro", "nogal"]), .006)
    C.montar(a, "30 · Bancos y madera", col, .008)


def colgados(col):
    d = 7.3
    a = Obra()
    viga(a, p(575, 282, d), p(1012, 297, d), .06, .11, "cedro")
    for px in (600, 648, 706, 780, 860, 940, 995):
        viga(a, p(px, 285, d - .1), p(px, 287, d), .045, .045, "viga")
    for px, largo in [(596, 150), (612, 118), (628, 165), (643, 96)]:
        viga(a, p(px, 292, d - .08), p(px + r.randint(-8, 8), 292 + largo, d - .08), .025, .02, "nogal")
        viga(a, p(px, 285 + largo, d - .09), p(px + 4, 320 + largo, d - .09), .055, .03, "viga")
    viga(a, p(432, 462, d - .14), p(620, 468, d - .14), .24, .05, "tabla")
    C.montar(a, "30 · Listón y correas", col, .004)
    q = p(470, 452, d - .2)
    a = Obra()
    a.torno(q.x, q.y, q.z, [(0, .07), (.05, .12), (.1, .14), (.11, .12)], "canna", 12)
    C.montar(a, "30 · Cuenco", col, .004)
    n, m, v, f = 12, 14, [], []
    for j in range(m + 1):
        h = j / m
        for i in range(n + 1):
            u = i / n - .5
            px = 682 + u * (34 + 40 * h ** .5) - 8 * h + 6 * sin(h * 5)
            v.append(p(px, 290 + 165 * h - 14 * h * cos(u * 9), d - .12 - .04 * sin(u * 18 + h * 2) * h))
            if i and j:
                k = j * (n + 1) + i
                f.append((k - n - 2, k - n - 1, k, k - 1))
    a = Obra()
    a.caras(v, f, "azul")
    C.montar(a, "30 · Tela", col, .004)
    for px, py, dd, radio in [(890, 225, 6.9, .14), (868, 205, 7.0, .11), (735, 195, 7.2, .09)]:
        q = p(px, py, dd)
        C.rollo(f"30 · Soga {px}", q.x, q.y, q.z, radio, 6, col, "tabla")
        C.cuerda(f"30 · Atadura {px}", [q, q + V((0, 0, .5))], .012, "tabla", col)


def virutas(col):
    a = Obra()
    def una(c, e=1.0):
        ancho, radio, g0 = r.uniform(.014, .032) * e, r.uniform(.009, .022) * e, r.uniform(0, tau)
        d, l = V((cos(g0), sin(g0), 0)), V((-sin(g0), cos(g0), 0))
        v = []
        for k in range(7):
            t = k / 6 * r.uniform(3.4, 5.0)
            q = c + V((0, 0, radio)) + d * radio * sin(t) - V((0, 0, radio * cos(t))) + d * k * .005
            v += [q - l * ancho / 2, q + l * ancho / 2]
        a.caras(v, [(k, k + 1, k + 3, k + 2) for k in range(0, 12, 2)], "viruta")
    for px, py, sx, sy, n in [(330, 1040, 150, 40, 420), (700, 900, 180, 45, 90), (1050, 830, 180, 40, 160), (1500, 800, 130, 35, 130), (1300, 900, 250, 60, 70)]:
        for _ in range(n * 2 // 3):
            q = suelo(r.gauss(px, sx * .6), max(720, r.gauss(py, sy * .6)))
            una(V((q.x, q.y, .004)))
    for px, d, z, n in [(520, 5.95, .835, 45), (800, 6.4, .835, 25), (1070, 7.2, .965, 90)]:
        for _ in range(n):
            q = p(r.gauss(px, 40), 0, d + r.gauss(0, .08))
            una(V((q.x, q.y, z)), .8)
    C.montar(a, "30 · Virutas", col, 0)


def exterior(col):
    C.CAM = dict(pos=V(OJO), giro=0.0, f=F, horizonte=HOR, ancho=1923, alto=1081)
    C.fondo(col, patio=False)
    q = p(1270, 0, 12.0)
    O.plantar(col, bpy.data.collections["Olivo viejo · Raíz, cruz y copa"], "30 · Olivo", C.BASE.x + q.x, C.BASE.y + q.y, .74, .6, C.BASE.z - .1)
    a = Obra()     # casa de azotea y cerca de palos
    base = p(1690, 0, 15.0)
    a.bloque(base.x, base.y, -.6, 1.9, 2.0, 1.75, "cal")
    a.bloque(base.x, base.y, 1.15, 2.02, 2.12, .13, "cal")
    a.bloque(base.x - .35, base.y - 1.02, -.3, .38, .05, .95, "viga")
    for i in range(7):
        x, y = p(1790 + i * 27, 0, 10.0 - i * .25).x, OJO.y + 10 - i * .25
        viga(a, V((x, y, -.1)), V((x + r.uniform(-.08, .08), y, r.uniform(.65, 1.0))), .06, .05, "nogal", .008)
    viga(a, p(1785, 660, 10.0), p(1960, 690, 8.6), .03, .04, "nogal")
    C.montar(a, "30 · Casa y cerca", col, .008)
    piedras("30 · Cerca de piedra", col, p(1585, 0, 9.2).x, p(2000, 0, 9.2).x, OJO.y + 9.2, -.05, lambda x: .5, .3)


def construir(escena):
    col = bpy.data.collections.new("30 · Taller de la referencia")
    escena.collection.children.link(col)
    for paso in (arquitectura, muebles, colgados, virutas, exterior):
        paso(col)
    d = bpy.data.cameras.new(escena.name)
    d.sensor_width, d.sensor_fit = 36, "HORIZONTAL"
    d.lens = F * 36 / 1923
    d.shift_y = (HOR - 1081 / 2) / 1923
    d.clip_start, d.clip_end = .05, 1600
    cam = R.objeto("Cámara " + escena.name, d, col, C.BASE + OJO)
    cam.rotation_euler = (pi / 2, 0, 0)
    escena.camera = cam
    # sol de tarde desde la derecha, algo de frente
    viejo = next(o for o in escena.objects if o.type == "LIGHT" and o.data.type == "SUN")
    sol = viejo.data.copy()
    nuevo = R.objeto("30 · Sol", sol, col, C.BASE)
    nuevo.rotation_euler = V((.42, .40, .81)).to_track_quat("Z", "Y").to_euler()
    relleno = bpy.data.lights.new("30 · Relleno", "SUN")     # rebote del suelo: de frente, bajo y sin sombra
    relleno.energy, relleno.color, relleno.use_shadow = .95, (1.0, .80, .56), False
    luz = R.objeto("30 · Relleno", relleno, col, C.BASE)
    luz.rotation_euler = V((.25, -.95, .2)).to_track_quat("Z", "Y").to_euler()
    return col, [o for o in escena.objects if o.type == "LIGHT" and o not in (nuevo, luz)]
