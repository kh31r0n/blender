"""Plantas modeladas hoja a hoja: areca, arbustos, arbolito, planta de hoja grande, enredadera, ramas, cocotero y árbol."""
import math, random
from comun import Malla, Matrix, Vector, R

UP = Vector((0, 0, 1)); VER = Vector((.35, -.8, 0))   # VER: hacia dónde se inclinan las hojas para enseñar el haz
def pol(a, e=0.0): return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def tierra_y_tiesto(m, tipo, r, h, mt="Terracota"):
    if tipo == "jarra": pf = [(.001, 0), (.62, 0), (.66, .06), (.62, .10), (.86, .38), (1.0, .62), (.98, .82), (.88, .92), (.98, .94), (1.0, 1.0), (.90, 1.0), (.84, .93), (.001, .90)]
    else: pf = [(.001, 0), (.66, 0), (.70, .03), (.90, .80), (1.02, .81), (1.04, .84), (1.04, .97), (1.0, 1.0), (.90, 1.0), (.86, .90), (.001, .88)]
    m.torno([(a * r, b * h) for a, b in pf[:-1]], mt); m.torno([(.86 * r, pf[-1][1] * h), (.001, pf[-1][1] * h + .01)], "Tierra", seg=24)


LUZ = Vector((.45, -.55, 1.0)).normalized()


def elige(mh, d, rr, sesgo=0.0):
    """mh = un material o tres (sombra, medio, sol): el tono depende de hacia dónde mira la masa de hojas."""
    if isinstance(mh, str): return mh
    e = Vector(d).normalized().dot(LUZ) + rr.gauss(sesgo, .22); return mh[2] if e > .52 else mh[1] if e > .0 else mh[0]


def fronda(m, p, az, el, largo, mh, r, curva=1.5, pares=30, hoja=.30, ancho=.022, tallo=.25, caida=.7, n=3, grosor=.008, mt=None):
    """Hoja pinnada: raquis en arco y folíolos a los dos lados, más cortos en la punta."""
    q = Vector(p); d = pol(az, el); lat = pol(az + math.pi / 2); pts = [q.copy()]; N = 22; ds = []
    for i in range(N): t = i / N; e = el - curva * (t ** 1.4); d = pol(az, e) + lat * .10 * t * math.sin(r * 9); q = q + d.normalized() * (largo / N); pts.append(q.copy()); ds.append(d.normalized())
    m.tubo(pts, [grosor * (1 - .8 * i / N) for i in range(N + 1)], mt or mh, seg=5, tono=.75); rr = random.Random(r)
    for k in range(pares):
        t = tallo + (1 - tallo) * (k + .5) / pares; i = min(N - 1, int(t * N)); f = t * N - i; b = pts[i].lerp(pts[i + 1], f); d = ds[i]; up = lat.cross(d); up = up if up.z > 0 else -up; u = (t - tallo) / (1 - tallo); L = hoja * (.55 + 1.0 * u ** .5) * (1.02 - u ** 3 * .72)
        for s in (-1, 1): a = R(62 - 34 * u + rr.uniform(-5, 5)); dr = d * math.cos(a) + lat * s * math.sin(a) + up * rr.uniform(.12, .35); m.hoja(b, dr, up, L * rr.uniform(.9, 1.08), ancho * (1.15 - .4 * u), mh, "cinta", caida * rr.uniform(.7, 1.3), .5, rr.uniform(.25, .8), n, 1)
    m.hoja(pts[-1], ds[-1], UP, hoja * .4, ancho, mh, "cinta", .3, .3, .6, n, 1)


def areca(nombre="Areca en maceta", alto=1.15, r=1, frondas=15, tiesto=(.36, .52)):
    rr = random.Random(r); m = Malla(nombre); tierra_y_tiesto(m, "cono", *tiesto); z = tiesto[1] * .88
    for i in range(frondas):
        a = i * 2.4 + rr.uniform(-.3, .3); k = i / frondas; el = R(86 - 48 * k + rr.uniform(-5, 5)); p = pol(a) * .10 * rr.uniform(.3, 1) + UP * z
        fronda(m, p, a, el, alto * rr.uniform(.85, 1.08) * (1.05 - .25 * k), "Hoja areca", r * 31 + i, 1.15 + .5 * k, 25, .29, .034, .32, .75, 3, .009)
    return m


def arbusto(nombre, alto=.75, radio=.42, tallos=14, hojas=7, L=.19, A=.085, forma="lanza", mh="Hoja arbusto", tiesto=("jarra", .20, .46), r=1, caida=.8, desnudo=.35, ramas=0, mt="Terracota", tronco=.006):
    """Mata en maceta. ramas > 0 la vuelve arbolito: tallos leñosos con ramillas laterales."""
    rr = random.Random(r); m = Malla(nombre); tierra_y_tiesto(m, *tiesto, mt); z = tiesto[2] * .9
    def ramo(p, a, el, largo, nh, gr, curva):
        q = Vector(p); pts = [q.copy()]; ds = []
        for i in range(10): d = (pol(a, el - curva * (i / 10) ** 1.5) + Vector((rr.gauss(0, .05), rr.gauss(0, .05), 0))).normalized(); q = q + d * largo / 10; pts.append(q.copy()); ds.append(d)
        m.tubo(pts, [gr * (1 - .7 * i / 10) for i in range(11)], "Tronco" if ramas else mh if isinstance(mh, str) else mh[0], seg=6, tono=.4); return pts, ds
    def viste(pts, ds, nh, ini):
        for k in range(nh):
            t = ini + (1 - ini) * (k + .5) / nh; i = min(9, int(t * 10)); b = pts[i].lerp(pts[i + 1], t * 10 - i); az = k * 2.399 + rr.uniform(-.4, .4); s = ds[i]; o = s.orthogonal().normalized(); o = (o * math.cos(az) + s.cross(o) * math.sin(az)); dr = o + s * rr.uniform(.2, .7) + UP * rr.uniform(-.15, .35); q = rr.uniform(.75, 1.12) * (1.05 - .25 * t)
            m.hoja(b, dr, UP + VER * rr.uniform(.3, 1.3) + o * .15, L * q, A * q, elige(mh, (b.x, b.y, b.z - z - alto * .45), rr), forma, caida * rr.uniform(.7, 1.7), rr.uniform(.15, .4), rr.uniform(.1, .9), 6, 2)
        m.hoja(pts[-1], ds[-1] + UP * .3, pol(rr.uniform(0, 6.3)), L * .85, A * .8, mh if isinstance(mh, str) else mh[2], forma, caida * .6, .35, .85, 6, 2)
    for i in range(tallos):
        a = i * 2.399 + rr.uniform(-.2, .2); k = (i + .5) / tallos; el = R(88) - math.atan2(radio * k ** .6, alto) * 1.05; largo = math.hypot(alto, radio * k) * (1.0 - .32 * k) * rr.uniform(.9, 1.06); pts, ds = ramo(pol(a) * tiesto[1] * .35 * k + UP * z, a, el, largo, hojas, tronco * (1.6 if ramas else 1), .55 * k + .1); viste(pts, ds, hojas, desnudo)
        for j in range(ramas): t = .32 + .6 * (j + .5) / ramas; q = min(9, int(t * 10)); p2, d2 = ramo(pts[q], a + 2.4 * j + rr.uniform(-.5, .5), R(rr.uniform(15, 50)), largo * rr.uniform(.28, .45), hojas, tronco * .7, .4); viste(p2, d2, max(4, hojas - 2), .15)
    return m


def camino(pts, n=14):
    """Curva suave (Catmull-Rom) por los puntos dados."""
    p = [Vector(q) for q in pts]; p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; o = []
    for i in range(1, len(p) - 2):
        for k in range(n): t = k / n; a, b, c, d = p[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [p[-2]]


def rama(m, pts, grosor, ramillas, largo, L, A, mh, r=1, frente=Vector((0, -1, 0)), forma="oval", hojas=6, caida=.6, ini=.1, cuelga=.6):
    """Rama con ramillas alternas; las hojas cuelgan y enseñan el haz hacia «frente»."""
    rr = random.Random(r); c = camino(pts); N = len(c); m.tubo(c, [grosor * (1 - .75 * i / N) for i in range(N)], "Tronco", seg=8, tono=.3)
    for k in range(ramillas + 1):
        t = ini + (1 - ini) * k / max(1, ramillas); i = min(N - 2, int(t * (N - 1))); d = (c[i + 1] - c[i]).normalized(); lat = d.cross(frente).normalized() * (1 if k % 2 else -1); q = c[i].copy(); dr = (d * .9 + lat * rr.uniform(.5, 1) + frente * rr.uniform(-.3, .4)) if k < ramillas else d; pl = largo * rr.uniform(.7, 1.15); tp = [q.copy()]
        for j in range(8): dr = (dr.normalized() - UP * cuelga * .16); q = q + dr.normalized() * pl / 8; tp.append(q.copy())
        m.tubo(tp, [grosor * .28 * (1 - .7 * j / 8) for j in range(9)], "Tronco", seg=5, tono=.4)
        for h in range(hojas):
            u = .15 + .85 * (h + .3) / hojas; j = min(7, int(u * 8)); b = tp[j].lerp(tp[j + 1], u * 8 - j); e = (tp[j + 1] - tp[j]).normalized(); s = 1 if h % 2 else -1; la = e.cross(frente); la = la.normalized() if la.length > .05 else lat; z = rr.uniform(.72, 1.15)
            v = e * rr.uniform(.35, .9) + la * s * rr.uniform(.5, 1) - UP * rr.uniform(.1, .7) * cuelga; m.hoja(b, v, frente + UP * rr.uniform(.2, 1.1) + la * rr.uniform(-.6, .6), L * z, A * z, mh if isinstance(mh, str) else rr.choices(mh, (4, 4, 5))[0], forma, caida * rr.uniform(.4, 1.3), rr.uniform(.1, .4), rr.random(), 7, 2)
        m.hoja(tp[-1], tp[-1] - tp[-2] - UP * .3, frente + UP * .6, L, A, mh if isinstance(mh, str) else mh[2], forma, caida, .25, rr.uniform(.5, 1), 7, 2)
    return m


def cocotero(nombre="Cocotero", alto=9.0, radio=3.0, frondas=19, r=1, inclina=.5):
    rr = random.Random(r); m = Malla(nombre); c = camino([(0, 0, 0), (inclina * .3, 0, alto * .4), (inclina, 0, alto)]); N = len(c); m.tubo(c, [.17 * (1 - .4 * i / N) + (.12 * max(0, 1 - i / 4)) for i in range(N)], "Tronco palmera", seg=10); t = c[-1]
    for i in range(7): m.torno([(.001, -.15), (.11, -.09), (.13, 0), (.09, .1), (.001, .14)], "Hoja palmera", t + pol(i * .9) * .22 - UP * .18, 10, .9)
    for i in range(frondas): k = i / (frondas - 1); fronda(m, t + UP * .05, i * 2.399 + rr.uniform(-.2, .2), R(78 - 100 * k + rr.uniform(-6, 6)), radio * rr.uniform(.95, 1.12), "Hoja palmera", r * 77 + i, 1.5 - .45 * k, 44, .92, .13, .08, 1.15, 2, .035)
    return m


def arbol(nombre="Árbol de copa", bolas=((0, 0, 0, 1.6), (1.4, .3, -.4, 1.1), (-1.4, 0, -.3, 1.2), (.3, 0, .9, 1.1)), hojas=420, L=.42, A=.26, mh="Hoja árbol", tronco=2.4, r=1, grumos=22):
    """Copa de bolas forradas de ramilletes de hojas, con un núcleo oscuro que tapa los huecos."""
    rr = random.Random(r); m = Malla(nombre); zc = tronco + max(b[3] for b in bolas)
    if tronco: m.tubo([(0, 0, 0), (.08, 0, tronco * .6), (0, .05, zc)], [.22, .16, .10], "Tronco", 10)
    for x, y, z, b in bolas:
        c = Vector((x, y, z + zc)); m.torno([(b * .74 * math.sin(math.pi * i / 10) + .001, -b * .74 * math.cos(math.pi * i / 10)) for i in range(11)], mh if isinstance(mh, str) else mh[0], c, 18, .0)
        gm = []
        for _ in range(grumos): d = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(.2, 1))).normalized(); gm.append((c + d * b * rr.uniform(.70, .95), b * rr.uniform(.22, .42)))
        for _ in range(int(hojas * b * b / 1.6)):
            q, e = rr.choice(gm); d = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(.35, 1))).normalized(); p = q + d * e * rr.uniform(.75, 1.08); t = rr.random(); mj = elige(mh, d * .6 + (q - c).normalized() * .6, rr)
            for h in range(3): v = d * .5 + pol(rr.uniform(0, 6.3), rr.uniform(-.6, .4)); m.hoja(p, v, d + UP * .8, L * rr.uniform(.7, 1.15), A, mj, "oval", .6, .2, min(1, max(0, t + rr.uniform(-.2, .2))), 3, 1)
    return m


def enredadera(m, pts, r=1, paso=.045, L=.085, A=.075, mh="Hoja enredadera", frente=Vector((1, -.6, .2))):
    """Tira de enredadera por los puntos dados, con hojas alternas."""
    rr = random.Random(r); c = camino(pts, 10); m.tubo(c, .004, mh, 4, .2); ac = 0
    for a, b in zip(c, c[1:]):
        ac += (b - a).length
        while ac > paso: ac -= paso; d = (b - a).normalized(); la = d.cross(frente).normalized() * rr.choice((-1, 1)); z = rr.uniform(.6, 1.2); m.hoja(b, la * rr.uniform(.5, 1) + frente.normalized() * rr.uniform(.1, .7) - UP * rr.uniform(0, .5), frente + UP * rr.uniform(.3, 1.2), L * z, A * z, mh, "corazon", .5, .25, rr.random(), 5, 2)
    return m


def mata(m, centros, n, r=1, L=.085, A=.075, mh="Hoja enredadera"):
    """Masa de hojas pequeñas alrededor de varios centros (x, y, z, radio)."""
    rr = random.Random(r)
    for x, y, z, b in centros:
        for _ in range(n): d = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized(); p = Vector((x, y, z)) + d * b * rr.uniform(.35, 1.05); q = rr.uniform(.7, 1.25); m.hoja(p, d * .6 + pol(rr.uniform(0, 6.3), rr.uniform(-.7, .3)), d + UP * .9, L * q, A * q, elige(mh, d, rr), "corazon", .5, .25, rr.random(), 5, 2)
    return m
