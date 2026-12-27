"""Recrea la calle colorida de la referencia con piezas 3D y paleta medida (EEVEE).

    blender -b --factory-startup -P calle.py -- --salida calle_colorida.jpg [--blend Calle_colorida.blend] [--ancho 1960] [--muestras 64] [--sin plantas,fondo]
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from arquitectura import *
import plantas as pl
import nodos

A = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d
SIN = (arg("sin") or "").split(",")


def cielo():
    """Telón con degradado medido y el cúmulo de cielo.jpg recoloreado, puesto en el sitio de la referencia."""
    D = 1500; e = [P(x, y, D) for x, y in ((-60, 800), (1370, 800), (1370, -60), (-60, -60))]; me = bpy.data.meshes.new("Cielo"); me.from_pydata([tuple(v) for v in e], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", [-60 / AN, 1 - 800 / AL, 1370 / AN, 1 - 800 / AL, 1370 / AN, 1 + 60 / AL, -60 / AN, 1 + 60 / AL])
    o = bpy.data.objects.new("Cielo", me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("Cielo medido"); m.use_nodes = True; g = G(arbol=m.node_tree); uv = g.n("ShaderNodeUVMap").outputs[0]; x, y, _ = g.xyz(uv)
    c = g.mezcla(g.rampa(y, .95, .72, suave=False), "#0180E9", "#0F93F3"); c = g.mezcla(g.rampa(y, .74, .52), c, "#3FB0F6"); c = g.mezcla(g.rampa(y, .54, .38), c, "#9FD4F6")
    def nube(c, cx, cy, an, al, u0, u1, v0, v1, giro, borde=.10, fuerza=1.0, base=.0):
        q = g.gira(g.vec(g.por(g.resta(x, cx), AN / AL), g.resta(y, cy)), giro); a, b, _ = g.xyz(q); a = g.suma(g.m("DIVIDE", a, an * AN / AL), .5); b = g.suma(g.m("DIVIDE", b, al), .5)
        t, _ = g.tex("cielo.jpg", g.vec(g.suma(u0, g.por(a, u1 - u0)), g.suma(v0, g.por(b, v1 - v0))), ext="EXTEND"); r, gg, bb = g.rgb(t)[:3]
        w = g.por(g.por(g.rampa(a, 0, borde), g.rampa(a, 1, 1 - borde)), g.por(g.rampa(b, base, base + .16), g.rampa(b, 1, .93))); k = g.por(g.por(g.rampa(r, .05, .30), w), fuerza)
        n = g.mezcla(g.rampa(r, .42, .84), "#98CEF8", "#CFE6F8"); n = g.mezcla(g.rampa(r, .78, .98), n, "#FDFCFA"); return g.mezcla(k, c, n, modo="LIGHTEN")
    c = nube(c, .60, .585, .24, .26, .46, .70, .10, .46, 0, .22, .9); c = nube(c, .765, .575, .32, .42, .96, .74, .10, .62, R(-6), .16)
    c = nube(c, .895, .665, .42, .70, .42, .02, .12, .76, R(-15), .10); c = nube(c, .75, .50, .30, .16, .02, .36, .08, .26, 0, .25, .75)
    e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); s = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], s.inputs[0]); me.materials.append(m); o.visible_shadow = False


def casas():
    f1 = Fachada((MURO, 0)); W1 = lambda x, y: f1.px(x, y)
    # --- casa roja
    ho = [portal(f1, 7.22, 8.88, .32, 2.60, 3.41, 6.86, 9.30, 3.62), ventana(f1, 10.43, 11.52, 1.12, 2.86, .17, .21), ventana(f1, 13.02, 14.20, 1.12, 2.82, .17, .21),
          ventana(f1, 10.80, 11.72, 3.65, 5.86, .20, .20, "puerta vidriera"), ventana(f1, 8.35, 9.55, 5.16, 6.0, 0, .20, "vidriera", clave=False)]
    placa("Muro rojo", [[(3, -.1), (15.10, -.1), (15.10, 4.75), (13.76, 4.75), (13.76, 7.0), (3, 7.0)]] + ho, -.02, 0, "Muro rojo", f1.M); m = Malla("Volumen rojo"); f1.caja(m, 3, 13.76, -6, -.5, 0, 6.9, "Muro rojo"); f1.caja(m, 13.70, 13.76, -6, -.02, 4.2, 7.0, "Muro rojo"); m.hecho()
    m = Malla("Fajas"); f1.caja(m, 3, 9.42, 0, .05, 3.80, 4.0, "Cal"); f1.caja(m, 3, 9.42, 0, .075, 3.97, 4.02, "Cal"); m.hecho(None, .008)
    pe = R(30); v = .95; tejado("Tejado rojo", faldon(f1, 3, 14.75, v, 6.08, pe), 11.75, 2.6, "Teja", (.25, .40), semilla=3); alero(f1, 3.2, 14.2, v - .05, 6.05, pe, .98, (.17, .20))
    m = Malla("Riostra"); m.tubo([f1.p(13.78, -.1, 5.55), f1.p(14.0, .1, 5.66), f1.p(14.35, .5, 5.98)], .028, "Canalón"); f1.caja(m, 13.2, 14.6, .28, .40, 5.98, 6.10, "Madera oscura"); m.hecho()
    balcon(f1, 9.36, 12.55, .92, 3.36, 3.62); farol(f1, W1(42, 345)[0], W1(42, 330)[1] + .02, .40, .80)
    # --- pilar blanco y casa amarilla
    m = Malla("Pilares"); z = 4.42
    for a, b in ((15.10, 16.12), (31.75, 32.75)):
        f1.caja(m, a, b, -.2, .14, 0, z, "Cal"); f1.caja(m, a - .03, b + .03, -.2, .18, 0, .55, "Cal")
        for z0, h, e in ((3.70, .06, .05), (4.10, .06, .05), (4.18, .10, .09), (4.30, .10, .14)): f1.caja(m, a - e, b + e, -.2, .14 + e, z0, z0 + h, "Cal")
    m.hecho(None, .012); hs = [ventana(f1, 18.52, 20.25, 1.16, 3.28, .20, .24), ventana(f1, 22.35, 24.20, 1.16, 3.32, .20, .27), ventana(f1, 27.45, 29.6, .0, 3.35, .18, .38, "puerta", mm="Madera oscura")]
    placa("Muro amarillo", [rect(16.12, 31.75, -.1, 4.7)] + hs, -.02, 0, "Muro amarillo", f1.M); m = Malla("Cornisa amarilla"); f1.caja(m, 16.12, 31.75, 0, .10, 4.02, 4.30, "Cal"); f1.caja(m, 16.12, 31.75, 0, .17, 4.22, 4.42, "Cal"); f1.caja(m, 15.1, 31.75, -7, -.45, 0, 4.4, "Muro amarillo"); m.hecho(None, .01)
    pe = R(35); v = .66; tejado("Tejado amarillo", faldon(f1, 13.85, 33.3, v, 4.27, pe), 19.45, 3.3, "Teja", (.27, .42), semilla=5); alero(f1, 14.2, 33.2, v - .04, 4.24, pe, .60, (.12, .12), canalon=True); bajante(f1, 16.12, 4.20, v + .02); bajante(f1, 31.62, 4.20, v + .02, r=.04)
    # --- la calle se abre a la derecha: casas siguientes
    f2 = Fachada(f1.p(31.75, 0, 0), 1262); q = lambda x, y: f2.px(x, y)
    def baja(Fr, x0, x1, za, color, vanos, ale, cum, mt="Teja", pilar=True, pasoy=.42, v=.55):
        a, b = Fr.px(x0, HOR)[0], Fr.px(x1, HOR)[0]; hs = []
        for u0, u1, y0, y1, tipo in vanos: s0, s1 = Fr.px(u0, HOR)[0], Fr.px(u1, HOR)[0]; sm = (u0 + u1) / 2; e = (s1 - s0) * .17; z0 = 0 if tipo == "puerta" else Fr.px(sm, y1)[1] + .2; hs.append(ventana(Fr, s0 + e, s1 - e, z0, Fr.px(sm, y0)[1] - .2, .06, e, tipo, mm="Madera oscura" if tipo != "puerta v" else "Puerta verde", hondo=.16))
        placa("Muro " + color, [rect(a, b, -.2, za + .3)] + hs, -.02, 0, color, Fr.M); m = Malla("Volumen"); Fr.caja(m, a, b, -6, -.4, 0, za, color); Fr.caja(m, a, b, 0, .09, za - .22, za + .05, "Cal")
        if pilar: w = (b - a) * .13; Fr.caja(m, b - w * .2, b + w, -.1, .13, 0, za + .05, "Cal"); Fr.caja(m, b - w * .3, b + w * 1.1, -.1, .22, za - .25, za - .1, "Cal")
        m.hecho(); s0, s1 = Fr.px(ale[0], HOR, v)[0], Fr.px(ale[1], HOR, v)[0]; pe = math.atan2(cum, 3.2); tejado("Tejado " + color, faldon(Fr, s0, s1, v, za, pe), s1 - s0, math.hypot(cum, 3.2), mt, (.27 * max(1, (s1 - s0) / 18), pasoy), semilla=int(x0)); alero(Fr, s0 + .2, s1 - .2, v - .03, za - .03, pe, .8, (.13, .12)); return a, b
    baja(f2, 880, 978, 3.55, "Muro rojo", [(882, 905, 489, 563, "persiana"), (929, 948, 498, 575, "persiana"), (963, 973, 515, 557, "persiana")], (869, 1001), 2.3)
    baja(f2, 992, 1042, 3.75, "Muro amarillo", [(997, 1005, 514, 565, "persiana"), (1012, 1023, 518, 590, "puerta"), (1028, 1036, 521, 569, "persiana")], (982, 1068), 2.6, "Teja lejana")
    f3 = Fachada(f2.p(f2.px(1045, HOR)[0], 0, 0), 1520)
    baja(f3, 1045, 1089, 3.5, "Muro verde", [(1066, 1072, 530, 566, "persiana"), (1076, 1083, 530, 586, "puerta")], (1040, 1098), 1.7, "Teja lejana"); baja(f3, 1097, 1131, 4.6, "Muro naranja", [(1101, 1107, 527, 562, "persiana"), (1112, 1118, 529, 583, "puerta"), (1122, 1127, 531, 562, "persiana")], (1089, 1143), 2.4, "Teja lejana")
    # casa blanca alta de detrás, con limatesa hacia nosotros
    o = P(893, HOR, 47); fb = Fachada((o.x, o.y), 1262); L = fb.px(1003, HOR)[0]; z = fb.px(905, 402)[1]; hs = [ventana(fb, fb.px(a, HOR)[0], fb.px(b, HOR)[0], fb.px(a, y1)[1], fb.px(a, y0)[1], 0, .12, "persiana", clave=False, hondo=.1) for a, b, y0, y1 in ((932, 948, 427, 449), (966, 973, 446, 460))]
    placa("Muro celeste", [rect(0, L, 0, z + .2)] + hs, -.02, 0, "Muro celeste", fb.M); m = Malla("Casa blanca"); fb.caja(m, .02, L, -7, -.35, 0, z, "Muro celeste"); fb.caja(m, 0, .3, -7, -.02, 0, z, "Muro celeste"); m.hecho()
    pe = R(33); an = 7.6; tejado("Tejado blanco", faldon(fb, -.7, L + 1, .7, z, pe), L + 1.7, an / 2 / math.cos(pe), "Teja lejana", (.27, .40), cortes=(math.cos(pe), 0), semilla=9); alero(fb, -.5, L + .8, .65, z - .03, pe, .8, (.13, .13))
    X, Y = -fb.n, fb.u * math.cos(pe) + Vector((0, 0, math.sin(pe))); X = -X * -1; o = fb.p(-.7, .7, z); X = -fb.n; Z = X.cross(Y)
    if Z.z < 0: X = fb.n; o = fb.p(-.7, .7 - an, z); Z = X.cross(Y)
    tejado("Faldón de la limatesa", Matrix(((X.x, Y.x, Z.x, o.x), (X.y, Y.y, Z.y, o.y), (X.z, Y.z, Z.z, o.z), (0, 0, 0, 1))), an, an / 2 / math.cos(pe), "Teja lejana", (.27, .40), cortes=(math.cos(pe),) * 2, semilla=11)
    # casa del fondo, de frente
    o = P(1080, HOR, 118); u = Vector((CA, SA, 0)); fr = Fachada((o.x, o.y)); fr.u = u; fr.n = Vector((SA, -CA, 0)); fr.lado = 1; fr.M = Matrix(((u.x, 0, fr.n.x, o.x), (u.y, 0, fr.n.y, o.y), (0, 1, 0, 0), (0, 0, 0, 1))); fr.C = Matrix(((u.x, fr.n.x, 0, o.x), (u.y, fr.n.y, 0, o.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    k = 118 / F; z = ALTO + (HOR - 486) * k; hs = [ventana(fr, a * k, b * k, ALTO + (HOR - y1) * k, ALTO + (HOR - y0) * k, 0, .15, "persiana", clave=False, hondo=.1) for a, b, y0, y1 in ((53, 60, 492, 505), (57, 65, 538, 560))]
    placa("Muro del fondo", [rect(0, 85 * k, -2, z)] + hs, -.02, 0, "Muro celeste", fr.M); tejado("Tejado del fondo", faldon(fr, -3 * k, 90 * k, .5, z, R(34)), 93 * k, 5.2, "Teja lejana", (.36, .5), cortes=(.35, .3), semilla=13); m = Malla("Placa del fondo"); fr.caja(m, 40 * k, 90 * k, 0, .4, ALTO + 40 * k, ALTO + 43 * k, "Cal"); m.hecho()
    # --- acera derecha
    o = suelo(1270, 694); d = Fachada((o.x, o.y), 1092, -1); s = lambda x, y=HOR: d.px(x, y); w0, w1 = s(1291)[0], s(1259)[0]; hv = [ventana(d, w0, w1, 1.12, 3.30, 0, .26, "persiana", "Cal en sombra", clave=False, hondo=.2)]; e0 = s(1236)[0]
    placa("Muro derecho", [rect(-9, e0, -.2, 4.6)] + hv, -.02, 0, "Muro amarillo en sombra", d.M); m = Malla("Volumen derecho"); d.caja(m, -9, e0, -6, -.4, 0, 4.4, "Muro amarillo en sombra"); d.caja(m, -9, e0, 0, .10, 4.0, 4.25, "Cal en sombra"); d.caja(m, -9, e0, 0, .2, 4.2, 4.5, "Cal en sombra"); m.hecho(None, .01)
    pe = R(30); tejado("Tejado derecho", faldon(d, -9, e0 + .6, .62, 4.34, pe), e0 + 9.6, 3.0, "Teja en sombra", (.25, .40), semilla=15); alero(d, -8.5, e0 + .4, .58, 4.31, pe, .8, (.13, .13)); e1, e2 = s(1206)[0], s(1160)[0]
    h2 = [ventana(d, s(1231)[0], s(1222)[0], 1.1, 3.0, 0, .3, "persiana", "Cal en sombra", clave=False)]; placa("Muro derecho 2", [rect(e0, e1, -.2, 3.9)] + h2, -.04, -.02, "Cal en sombra", d.M); placa("Muro derecho 3", [rect(e1, e2, -.2, 3.7)], -.02, 0, "Muro amarillo en sombra", d.M); m = Malla("Volumen derecho 2"); d.caja(m, e0, e2, -6, -.4, 0, 3.7, "Cal en sombra")
    for x in (1236, 1204): a = s(x)[0]; d.caja(m, a, a + .5, -.1, .10, 0, 3.6, "Cal en sombra")
    m.hecho(); tejado("Tejado derecho 2", faldon(d, e0 + .7, e2 + .5, .75, 3.62, R(28)), e2 - e0, 3.0, "Teja en sombra", semilla=17); alero(d, e0 + .8, e2, .7, 3.6, R(28), .9, (.12, .12)); return f1, f2, f3, d


def calle(f1, f2, f3, d):
    B = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    losas("Acera izquierda", f1.C, 32.2, 1.5, 3, .85, "Losa de acera", "Bordillo", r=2, y0=2); L2 = f2.px(1045, HOR)[0]; losas("Acera izquierda 2", f2.C, L2 + .6, 1.5, 2, 1.4, "Losa de acera", "Bordillo", r=3); losas("Acera izquierda 3", f3.C, 40, 1.5, 1, 3, "Losa de acera", "Bordillo", r=4)
    k = [suelo(x, y) for x, y in ((1088, 760), (1098, 700), (1108, 660), (1121, 628), (1136, 604), (1150, 588))]; pts = pl.camino(k, 6); lo = [(q - p).length for p, q in zip(pts, pts[1:])]; m = Malla("Acera derecha"); rr = random.Random(8); s = 0
    c = [Vector((k[0].x + (k[0].x - k[1].x) / (k[0].y - k[1].y) * (y - k[0].y), y, 0)) for y in (1.5, 4, 6)] + pts; an = lambda p: max(.6, d.px(1, 1)[0] * 0 + 1.62)
    def eje(t):
        ac = 0
        for p, q in zip(c, c[1:]):
            l = (q - p).length
            if ac + l >= t: return p.lerp(q, (t - ac) / l), (q - p).normalized()
            ac += l
        return c[-1], (c[-1] - c[-2]).normalized()
    T = sum((q - p).length for p, q in zip(c, c[1:])); m2 = Malla("Bordillo derecho")
    for f in range(4):
        t = rr.random() * .5
        while t < T - .8: l = .62 * rr.uniform(.8, 1.25) * (1 + t * .02); p, u = eje(t + l / 2); n = Vector((u.y, -u.x, 0)); M = Matrix(((u.x, n.x, 0, p.x), (u.y, n.y, 0, p.y), (0, 0, 1, 0), (0, 0, 0, 1))); m.caja((-l / 2 + .006, .20 + f * .46 + .006, -.1), (l / 2 - .006, .20 + (f + 1) * .46 - .006, rr.uniform(-.008, .003)), "Losa en sombra", M, rr.random()); t += l
    t = 0
    while t < T - .8: l = rr.uniform(.7, 1.0); p, u = eje(t + l / 2); n = Vector((u.y, -u.x, 0)); M = Matrix(((u.x, n.x, 0, p.x), (u.y, n.y, 0, p.y), (0, 0, 1, 0), (0, 0, 0, 1))); m2.caja((-l / 2 + .008, 0, -.2), (l / 2 - .008, .185, rr.uniform(-.005, .008)), "Losa en sombra", M, .3 + .7 * rr.random()); t += l
    m3 = Malla("Sombra larga"); t = -.5   # muro oculto que sigue el bordillo: su sombra termina justo en él
    while t < T: p, u = eje(max(0, t)); n = Vector((u.y, -u.x, 0)); al = 1.7 * SOL.z / max(.1, SOL.x * n.x + SOL.y * n.y); M = Matrix(((u.x, n.x, 0, p.x), (u.y, n.y, 0, p.y), (0, 0, 1, 0), (0, 0, 0, 1))); m3.caja((-.6, 1.62, 0), (.6, 1.7, al), "Hierro", M); t += .8
    m3.hecho(); m.hecho(None, .008); m2.hecho(None, .015); m = Malla("Calzada"); m.caja((-14, -2, CALZADA - .1), (90, 160, CALZADA), "Asfalto"); m.hecho()


def plantas(f1, d):
    def pon(m, x, y, esc=1.0, giro=0.0): o = m.hecho(); o.location = suelo(x, y); o.scale = (esc,) * 3; o.rotation_euler.z = giro; return o
    ab = pl.arbusto; pon(pl.areca(alto=1.30, r=4, frondas=22, tiesto=(.30, .55)), 40, 746, 1, .5); pon(ab("Brote en maceta", .26, .20, 9, 6, .12, .055, "oval", "Hoja arbusto", ("cono", .085, .17), 21), 97, 730)
    pon(ab("Arbusto de hoja ancha", .74, .42, 22, 10, .30, .155, "lanza", "Hoja arbusto", ("jarra", .245, .56), 2, .9, .22), 359, 692, 1, .4); pon(ab("Mata clara", .46, .42, 34, 11, .22, .058, "lanza", "Hoja arbusto", ("cono", .22, .48), 3, 1.0, .15), 597, 659)
    pon(ab("Arbolito de maceta", 1.06, .55, 11, 10, .20, .125, "oval", "Hoja arbolito", ("cono", .24, .52), 5, .7, .28, 5), 658, 653); pon(ab("Arbusto redondo", .52, .32, 18, 9, .19, .105, "oval", "Hoja arbusto", ("cono", .19, .42), 6, .8, .2), 810, 627)
    for x, y, e, r in ((887, 617, 1.0, 7), (909, 613, .82, 8), (993, 600, 1.12, 9), (1050, 588, 1.25, 10), (1062, 587, 1.1, 11), (1096, 584, 1.5, 12), (1141, 580, 1.4, 13)): pon(ab("Arbusto redondo", .70, .46, 24, 10, .23, .135, "oval", "Hoja arbolito" if r % 2 else "Hoja arbusto", ("cono", .22, .48), r, .8, .15), x, y, e, r)
    g = lambda n, a, ra, t, h, r, L=.36: ab(n, a, ra, t, h, L, L * .56, "oval", "Hoja grande", ("cono", .235, .42), r, .8, .26, 0, "Terracota en sombra", .011)
    pon(g("Planta de hoja grande", 1.42, .46, 11, 11, 7, .44), 1245, 736, 1, 1.0); pon(g("Planta de hoja grande baja", .80, .46, 14, 9, 8, .36), 1211, 713, .95, 2.0); pon(ab("Arbusto de sombra", .66, .46, 24, 10, .23, .135, "oval", "Hoja arbolito", ("cono", .21, .40), 14, .8, .15, 0, "Terracota en sombra"), 1164, 634, 1.25); pon(ab("Arbusto de sombra", .66, .46, 24, 10, .23, .135, "oval", "Hoja arbusto", ("cono", .21, .40), 15, .8, .15, 0, "Terracota en sombra"), 1153, 612, 1.5)
    # balcón: macetas, mata y tiras
    f = .62
    for s, r in ((9.85, 1), (10.75, 2), (12.0, 4)): o = ab("Maceta de balcón", .26, .24, 13, 7, .13, .06, "oval", "Hoja arbusto", ("cono", .15, .27), 30 + r, .8, .1).hecho(); o.location = f1.p(s, f - .1, 3.63)
    m = pl.Malla("Enredadera del balcón"); pl.mata(m, [(*f1.p(s, k, z), r) for s, k, z, r in ((11.75, .75, 4.45, .30), (12.2, .85, 4.55, .34), (12.55, .85, 4.35, .36), (12.75, .8, 4.05, .32), (12.35, .95, 4.05, .32), (12.95, .75, 4.35, .28), (13.25, .7, 4.50, .20), (12.6, .95, 3.75, .24), (11.95, .95, 4.12, .22))], 130, 3, .13, .105); rr = random.Random(4)
    for s, l in ((9.62, .55), (9.85, .95), (10.0, .42), (11.0, .7), (11.12, 1.15), (11.28, .85), (11.45, .45), (12.2, .5), (12.36, .85), (12.45, .6), (12.55, .35)): x = .95; pl.enredadera(m, [f1.p(s - .1, x - .12, 3.95), f1.p(s, x + .02, 3.66), f1.p(s + rr.uniform(-.06, .06), x + .02, 3.66 - l * .5), f1.p(s + rr.uniform(-.10, .10), x, 3.66 - l)], int(s * 100), .055, .15, .115)
    for i in range(9): s = 12.3 + .14 * i; pl.enredadera(m, [f1.p(s, .8, 4.4), f1.p(s + .2, .85, 4.72 - .02 * i), f1.p(s + .5, .85, 4.78 - .05 * i)], 60 + i, .05, .13, .10)
    m.hecho()
    # ramas de primer plano, dibujadas sobre los píxeles de la referencia
    fr = -rayo(653, 300).normalized()
    def ramas(n, lista, mh, L, Aa, sem):
        m = pl.Malla(n)
        for i, (pz, gr, nr, la, ho, pp) in enumerate(lista): pl.rama(m, [P(x, y, pz) for x, y in pp], gr, nr, la, L, Aa, mh, sem + i, fr, "oval", ho, .55, .05, .7)
        return m.hecho()
    ramas("Rama de primer plano", [(3.7, .030, 10, .22, 7, ((-60, 205), (10, 165), (60, 118), (130, 84), (228, 92))), (4.0, .020, 9, .24, 7, ((-60, 90), (40, 45), (120, 30), (190, 35), (245, 65))), (3.9, .020, 11, .24, 7, ((-50, 10), (60, -8), (160, 0), (250, 5), (330, 28))), (4.2, .018, 11, .22, 7, ((150, -50), (240, -35), (320, -15), (380, 20))),
        (4.3, .014, 13, .17, 6, ((380, -50), (460, -34), (540, -22), (632, -14))), (3.8, .018, 7, .22, 7, ((-60, 100), (0, 75), (50, 62), (110, 55)))], "Hoja rama", .130, .098, 40)
    ramas("Rama de la derecha", [(6.2, .04, 10, .34, 7, ((1345, 285), (1292, 245), (1235, 205), (1175, 200))), (6.0, .022, 9, .32, 6, ((1330, 250), (1270, 215), (1200, 205), (1135, 225))), (6.3, .022, 9, .32, 7, ((1330, 265), (1265, 255), (1215, 280), (1185, 320))), (6.1, .02, 10, .28, 8, ((1330, 185), (1290, 170), (1250, 160), (1200, 165))), (5.8, .02, 4, .3, 5, ((1340, 70), (1318, 85), (1300, 95)))], "Hoja rama derecha", .165, .105, 60)


def fondo():
    for x, y, r, s in ((690, 238, 72, 1), (868, 325, 47, 2), (980, 367, 50, 3), (1068, 397, 36, 4)): D = 3.25 / (r / F); p = P(x, y, D); o = pl.cocotero("Cocotero", max(4, p.z), 3.0, 19, s, .4).hecho(); o.location = (p.x - .4, p.y, 0)
    def copa(n, x, y, D, bolas, mh="Hoja árbol", h=330, L=.6): k = D / F; o = pl.arbol(n, [(a * k, 0 if i % 2 else 1.5, b * k, c * k) for i, (a, b, c) in enumerate(bolas)], int(h * (1.6 / (max(c for *_, c in bolas) * k) ** 2) + 1), L, L * .62, mh, 0, int(x)).hecho(); q = P(x, y, D); o.location = (q.x, q.y, q.z - max(c for *_, c in bolas) * k); o.rotation_euler.z = GIRO; return o
    copa("Árbol de copa", 770, 345, 70, [(-30, 0, 20), (0, 12, 26), (28, 2, 22), (8, -15, 25), (45, -12, 18)], h=1500, L=.75); copa("Árbol de copa grande", 1035, 470, 72, [(-28, 32, 26), (6, 42, 26), (30, 18, 26), (-10, 0, 32), (38, -12, 24), (15, -30, 30), (-35, -10, 24), (52, -38, 22)], h=2600, L=.8)
    copa("Monte de árboles", 1130, 430, 160, [(-45, 5, 26), (-15, 30, 30), (18, 44, 26), (45, 22, 30), (0, 0, 34), (35, -10, 32), (62, 48, 26), (70, 5, 30), (-60, -25, 26), (-25, -35, 32)], "Hoja monte", 2400, 1.7); copa("Árbol del fondo", 1165, 520, 95, [(0, 30, 24), (12, 0, 24), (-10, -18, 18), (20, 52, 22)], h=1700, L=1.0)


def sombras(f1):
    """Hojas que no ve la cámara: dibujan en los muros y la calzada las manchas de sombra de la referencia."""
    rr = random.Random(12); m = pl.Malla("Hojas que dan sombra")
    def plana(p, n, r, L, t):
        c = Vector(p) + SOL * t
        for _ in range(n): a = rr.uniform(0, 6.3); q = rr.uniform(.7, 1.25); m.hoja(c + Vector((rr.uniform(-.1, .1), rr.gauss(0, r), rr.gauss(0, r))), Vector((0, math.cos(a), math.sin(a))), Vector((1, 0, 0)), L * q, L * .62 * q, "Hoja rama", "oval", .2, .1, .5, 6, 1)
    def mancha(p, n, r, L, t):
        c = Vector(p) + SOL * t
        for _ in range(n): v = pl.pol(rr.uniform(0, 6.3), rr.uniform(-.5, .5)); o = Vector((rr.gauss(0, r), rr.gauss(0, r), rr.gauss(0, r))); m.hoja(c + o, v, SOL + Vector((rr.gauss(0, .5), rr.gauss(0, .5), 0)), L * rr.uniform(.7, 1.2), L * .55, "Hoja rama", "oval", .4, .1, .5, 5, 1)
    def zona(n, x0, x1, y0, y1, hoj=7, r=.13, L=.2, si=lambda x, y: True):
        for _ in range(n):
            x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
            if si(x, y): s, z = f1.px(x, y); plana(f1.p(s, 0, z), hoj, r, L, rr.uniform(1.5, 2.4))
    zona(125, -40, 345, 60, 330, 7, .17, .20, lambda x, y: x < 350 - .25 * (y - 60)); zona(78, -40, 322, 330, 560, 6, .15, .18); zona(24, 0, 318, 560, 720, 6, .12, .17); zona(6, 318, 362, 340, 470, 5, .10, .15); zona(4, 455, 505, 388, 430, 5, .09, .15); zona(3, 555, 600, 570, 645, 6, .10, .15); zona(4, 325, 350, 610, 680, 5, .09, .14)
    for _ in range(38): x, y = rr.uniform(60, 520), rr.uniform(696, 760); p = suelo(x, y); mancha(p, 7, .16, .22, rr.uniform(1.6, 2.6))
    m.hecho().visible_camera = False; m = pl.Malla("Copas que dan sombra")
    for x, y, a, b, n in ((880, 712, 95, 13, 60), (640, 730, 110, 7, 40), (1010, 690, 80, 12, 46), (965, 662, 70, 7, 36), (1050, 650, 58, 6, 34), (1035, 632, 60, 5, 34), (1085, 615, 40, 4, 26), (1075, 600, 45, 2.5, 22), (770, 700, 60, 5, 18), (1060, 720, 35, 12, 24)):
        for _ in range(n):
            t = rr.random() * 6.283; q = rr.random() ** .5; p = suelo(x + a * q * math.cos(t), y + b * q * math.sin(t), CALZADA); c = p + SOL * rr.uniform(3.6, 4.6)
            for _ in range(5): m.hoja(c + Vector((rr.gauss(0, .16), rr.gauss(0, .16), rr.gauss(0, .1))), pl.pol(rr.uniform(0, 6.3)), SOL, .34, .19, "Hoja rama", "oval", .3, .1, .5, 5, 1)
    m.hecho().visible_camera = False


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; cielo(); F_ = casas(); calle(*F_)
    if "plantas" not in SIN: plantas(F_[0], F_[3])
    if "fondo" not in SIN: fondo()
    if "sombras" not in SIN: sombras(F_[0])
    ob = bpy.data.objects; sc_ = sc.collection
    def col(n, f):
        c = bpy.data.collections.new(n)
        for o in ob:
            if f(o): c.objects.link(o)
        return c
    der = lambda o: o.name.startswith("Rama de la derecha"); izq = lambda o: o.name.startswith("Rama de primer"); mac = lambda o: o.name.startswith(("Areca", "Arbusto de hoja", "Arbusto redondo", "Mata", "Arbolito", "Brote", "Maceta de", "Enredadera")); som = lambda o: o.name.startswith(("Planta de hoja", "Arbusto de sombra")); fon = lambda o: o.name.startswith(("Cocotero", "Árbol", "Monte")); casa_d = lambda o: ("derech" in o.name and not der(o) and not o.name.startswith(("Acera", "Bordillo"))) or (o.name.startswith(("Marco", "Derrame", "Clave", "Vidrio", "Bastidor", "Fondo", "Carpintería")) and o.data.vertices[0].co.x > -1.5 and o.data.vertices[0].co.y < 45)
    for o in ob:
        if casa_d(o) or (o.name.startswith("Alero") and o.data.vertices and o.data.vertices[0].co.x > 0 and o.data.vertices[0].co.y < 30 and o.data.vertices[0].co.x < 2.5): o.visible_shadow = False
    m = Malla("Sombra corta del balcón"); m.caja((MURO, 9.4, 3.4), (MURO + .42, 12.55, 3.6), "Hierro"); m.hecho().visible_camera = False; bpy.data.objects["Sombra larga"].visible_camera = False
    def sol(n, d, e, rec, blo=None):
        l = ob.new(n, bpy.data.lights.new(n, "SUN")); l.data.energy = e; l.data.angle = .008; l.rotation_euler = (-d.normalized()).to_track_quat("-Z", "Y").to_euler(); sc_.objects.link(l); l.light_linking.receiver_collection = rec
        if blo: l.light_linking.blocker_collection = blo
    if SIN == [""]: sol("Sol de la rama derecha", Vector((-.55, -.75, .95)), 3.1, col("Recibe rama", der), col("Tapa rama", der)); sol("Sol de la rama izquierda", Vector((.50, -.30, 1.05)), 3.3, col("Recibe rama izquierda", izq), col("Tapa rama izquierda", izq)); sol("Sol de las macetas", Vector((.95, -.25, 1.25)), 3.5, col("Recibe macetas", mac), col("Tapa macetas", mac)); sol("Sol de las plantas en sombra", Vector((-.4, -.7, 1.1)), 1.5, col("Recibe plantas en sombra", som), col("Tapa plantas en sombra", som)); sol("Sol del fondo", Vector((.55, -.75, 1.15)), 5.6, col("Recibe fondo", fon), col("Tapa fondo", fon))
    s = ob.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = 3.75; s.data.angle = .008; s.rotation_euler = (-SOL).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s); s.light_linking.receiver_collection = col("Recibe sol", lambda o: not (der(o) or fon(o) or izq(o) or mac(o) or som(o))); s.light_linking.blocker_collection = col("Tapa sol", lambda o: not der(o) and not fon(o) and not (casa_d(o) or not o.visible_shadow) and not o.name.startswith(("Enredadera", "Losa del balcón", "Baranda")))
    w = bpy.data.worlds.new("Sin luz ambiente"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w
    c = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara")); c.data.sensor_width = 36; c.data.lens = 36 * F / AN; c.data.shift_y = (HOR - CY) / AN; c.data.clip_end = 4000; c.location = (0, 0, ALTO); c.rotation_euler = (R(90), 0, GIRO); sc.collection.objects.link(c); sc.camera = c
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = int(arg("muestras", "64")); sc.eevee.shadow_resolution_scale = 1.0; sc.view_settings.view_transform = "Standard"; an = int(arg("ancho", "1960")); sc.render.resolution_x, sc.render.resolution_y = an, round(an * AL / AN); sc.render.image_settings.file_format = "JPEG" if arg("salida").endswith("jpg") else "PNG"; sc.render.image_settings.quality = 94
    if arg("blend"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend")), compress=True)
    sc.render.filepath = os.path.abspath(arg("salida")); bpy.ops.render.render(write_still=True); print("CALLE", sc.render.filepath, len(sc.objects))


if __name__ == "__main__": main()
