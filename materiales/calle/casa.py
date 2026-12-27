"""Recrea la casa con porche y charco (reference/ca15869e….jpg): paleta medida, piezas 3D y viento.

    blender -b --factory-startup -P casa.py -- --salida casa_charco.png [--blend Casa_charco.blend] [--ancho 2614] [--muestras 64] [--cuadro 1] [--sin plantas,fondo,sombras]
"""
import math, os, random, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "paletas")]
import comun
comun.camara(1307, 736, 1300, 1170, 505, .55)
from comun import *
from arquitectura import *
import plantas as pl, gama
from cielo import cielo
from viento import viento, pon_grupo, grupo_petalos

A = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d
SIN = (arg("sin") or "").split(","); XM, XC, PISO = -7.87, -6.70, .81; CREMA, ROJO, CAOBA = "Crema casa", "Rojo zócalo", "Caoba"


def con_musgo(nombre, base, z0, z1, denso=.5, verde="#A79A34", **aj):
    """Mezcla dos pintados: el musgo sube desde z0 y desaparece en z1, roto por el ruido."""
    m = bpy.data.materials.get(nombre)
    if m: return nombre
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree)
    def nd(n): q = gama.material(n).node_tree.nodes["Pintado"]; k = g.n("ShaderNodeGroup", node_tree=q.node_tree); [setattr(k.inputs[i.name], "default_value", i.default_value) for i in q.inputs]; return k
    a, b = nd(base), nd("Verde oliva"); b.inputs["Color"].default_value = lin(verde); b.inputs["Variacion"].default_value = .35; b.inputs["Escala"].default_value = 3
    for k, v in aj.items(): a.inputs[k.replace("_", " ")].default_value = v
    p = g.n("ShaderNodeNewGeometry").outputs["Position"]; x, y, z = g.xyz(p); r = g.suma(g.por(g.ruido(g.vec(y, z), 3.2), .65), g.por(g.ruido(g.vec(g.suma(x, y), z), 11), .35)); f = g.suma(g.rampa(z, z1, z0, suave=False), g.por(g.resta(r, .5), 1.5)); mx = g.n("ShaderNodeMixShader"); g.con(g.por(g.rampa(f, .42, .62), denso), mx.inputs[0]); g.con(a.outputs[0], mx.inputs[1]); g.con(b.outputs[0], mx.inputs[2]); o = g.n("ShaderNodeOutputMaterial"); g.con(mx.outputs[0], o.inputs[0]); return nombre


GAMA = gama.GAMA
def liso(n, c):
    m = bpy.data.materials.get(n)
    if not m: m = bpy.data.materials.new(n); g = G(arbol=m.node_tree); e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0])
    return n
comun.EXTRA.update({"Mar": lambda n: bpy.data.materials[liso("Mar_", "#7CC3EE")], "Monte azul": lambda n: bpy.data.materials[liso("Monte azul_", "#3E86B8")], "Monte bajo": lambda n: bpy.data.materials[liso("Monte bajo_", "#3F8F86")]})


def columna(m, c, z0, z1, k=1.0):
    """Columna torneada de madera sobre basa cuadrada."""
    h = z1 - z0; c = Vector((c[0], c[1], z0)); C = CAOBA
    for a, b, w in ((0, .10, .215), (.10, .36, .165), (.36, .40, .185)): m.caja((-w * k, -w * k, a), (w * k, w * k, b), C, Matrix.Translation(c))
    m.torno([(.17 * k, .40), (.185 * k, .43), (.15 * k, .46), (.18 * k, .50), (.135 * k, .55), (.145 * k, .62), (.125 * k, h * .5), (.11 * k, h - .52), (.14 * k, h - .49), (.11 * k, h - .45), (.15 * k, h - .36), (.12 * k, h - .33), (.17 * k, h - .24)], C, c, 24)
    for a, b, w in ((h - .24, h - .12, .19), (h - .12, h, .25)): m.caja((-w * k, -w * k, a), (w * k, w * k, b), C, Matrix.Translation(c))


def silla(p, giro):
    m = Malla("Silla de porche"); C = "Barro viejo"; r = .022
    for x in (-.26, .26): m.tubo([(x, -.28, 0), (x, -.27, .40), (x, -.27, .62)], r, C); m.tubo([(x, .24, 0), (x, .20, .38), (x, .36, .98)], r, C); m.tubo([(x, -.32, .62), (x, .02, .63), (x, .28, .62)], r * 1.2, C); m.tubo([(x, -.27, .16), (x, .23, .16)], r * .7, C)
    for y, z in ((-.27, .36), (.20, .38), (.35, .95), (.24, .50), (-.27, .16)): m.tubo([(-.26, y, z), (.26, y, z)], r, C)
    m.caja((-.25, -.27, .37), (.25, .20, .395), "Rejilla"); M = Matrix.Translation((0, .295, .72)) @ Matrix.Rotation(R(-15), 4, "X"); m.caja((-.23, -.008, -.21), (.23, .008, .21), "Rejilla", M); o = m.hecho(); o.location = p; o.rotation_euler.z = giro; return o


def rejilla(n):
    m = bpy.data.materials.new(n); g = G(arbol=m.node_tree); x, y, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); w = lambda a: g.m("PINGPONG", g.por(a, 34), .5); f = g.rampa(g.m("MINIMUM", w(x), w(g.suma(z, y))), .10, .22); c = g.mezcla(f, "#C79A5C", "#4A2F18"); e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0]); return m
comun.EXTRA["Rejilla"] = rejilla


def asfalto(n):
    """Asfalto de la referencia: gris malva a lo lejos, azul oscuro cerca y pardo en la esquina izquierda."""
    m = bpy.data.materials.new(n); g = G(arbol=m.node_tree); p = g.n("ShaderNodeNewGeometry").outputs["Position"]; x, y, _ = g.xyz(p); le = g.rampa(y, 5.5, 15); iz = g.por(g.rampa(x, -.9, -2.4), g.rampa(y, 7.5, 4.5)); gr = g.suma(g.por(g.ruido(p, 42), .5), g.por(g.ruido(g.gira(p, .9), 27), .5)); fi = g.rampa(gr, .58, .68); c = lambda a, b, d: g.mezcla(iz, g.mezcla(le, a, b), d)
    k = g.grupo(comun.grupo_color(), Sombra=c("#404F6C", "#6A738E", "#40393A"), Medio=c("#666C84", "#87869A", "#5E4E42"), Sol=c("#BD9488", "#AC9EA4", "#8C6F58"), Claro=c("#DDB4A0", "#C2B0B2", "#B08C6E"), Variacion=.16, Escala=1.4, Estuco=.5)
    col = g.mezcla(g.por(fi, g.por(.30, g.resta(1, le))), k[0], "#E6C6B4"); col = g.mezcla(g.por(g.rampa(gr, .44, .34), .30), col, "#4F4648"); e = g.n("ShaderNodeEmission"); g.con(col, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0]); return m
comun.EXTRA["Asfalto de la casa"] = asfalto
FO = lambda a="Follaje bosque", b="Follaje fresco", c="Follaje lima": tuple(a_ for a_ in (a, b, c))


def casa():
    w, c = Fachada((XM, 0)), Fachada((XC, 0)); F_IN = 14.0
    cp = gama.material("Crema del porche", "#EFCF9C", "Crema casa").name; comun.EXTRA[cp] = gama.material
    # muro del porche, con puerta y ventana de madera
    hp, hv = rect(8.97, 10.0, PISO, 2.86), rect(11.46, 12.32, 1.65, 2.77); placa("Porche muro", [rect(7.2, 13.17, .3, 3.6), hp, hv], -.02, 0, cp, w.M); placa("Porche zócalo", [rect(10.08, 13.17, PISO, 1.05)], 0, .02, ROJO, w.M); m = Malla("Porche puerta")
    for a, b, z0, z1 in ((8.90, 9.02, PISO, 2.95), (9.95, 10.08, PISO, 2.95), (8.90, 10.08, 2.83, 2.95)): w.caja(m, a, b, -.10, .05, z0, z1, CAOBA)
    w.caja(m, 9.02, 9.95, -.12, -.06, PISO, 2.83, CAOBA)
    for a, b in ((9.06, 9.46), (9.51, 9.91)):
        for z0, z1 in ((PISO + .12, 1.42), (1.50, 2.05), (2.13, 2.74)): w.caja(m, a + .05, b - .05, -.06, -.035, z0, z1, CAOBA)
    m.hecho(None, .01); m = Malla("Porche ventana")
    for a, b, z0, z1 in ((11.40, 11.50, 1.58, 2.84), (12.28, 12.38, 1.58, 2.84), (11.40, 12.38, 2.74, 2.84), (11.40, 12.38, 1.58, 1.68), (11.85, 11.93, 1.6, 2.8)): w.caja(m, a, b, -.06, .05, z0, z1, CAOBA)
    for s in (11.68, 12.10): w.caja(m, s - .012, s + .012, -.05, -.01, 1.66, 2.76, CAOBA)
    for i in range(1, 4): z = 1.66 + 1.1 * i / 4; w.caja(m, 11.48, 12.30, -.05, -.01, z - .012, z + .012, CAOBA)
    w.caja(m, 11.45, 12.33, -.07, -.055, 1.6, 2.8, "Vidrio"); m.hecho(None, .008)
    # cuerpo que avanza a la izquierda, con pilastra
    pc = gama.material("Crema de la pilastra", "#F6E0B6", "Crema casa", Luz_extra=.42).name; comun.EXTRA[pc] = gama.material; m = Malla("Muro de la casa"); c.caja(m, 1, 7.26, -4, 0, .3, 3.2, CREMA); c.caja(m, 6.92, 7.26, -.2, .05, PISO - .03, 3.1, pc); c.caja(m, 1, 6.9, -.1, .05, .3, .78, ROJO); c.caja(m, 6.88, 7.30, -.2, .10, .3, .78, ROJO); w.caja(m, 12.9, 13.17, -4, -.02, .3, 3.5, CREMA); m.hecho(None, .012)
    # plinto y escalones
    zo = gama.material("Zócalo gastado", "#DE8263", "Rojo zócalo", Variacion=.42, Escala=2.4, Estuco=.8).name; comun.EXTRA[zo] = gama.material; m = Malla("Plinto"); c.caja(m, c.px(214, 495, .28)[0], c.px(519, 500, .28)[0], -1.6, .28, .1, PISO, zo); c.caja(m, c.px(296, 505, .60)[0], c.px(440, 508, .60)[0], .2, .60, .1, .64, zo, .4); c.caja(m, c.px(350, 522, .95)[0], c.px(470, 525, .95)[0], .2, .95, .1, .46, zo, .6); c.caja(m, 7.2, 7.9, -1.6, .10, .1, PISO, zo); m.hecho(None, .02)
    tj = gama.material("Teja de la casa", "#DC7148", "Teja roja", Brillo=.42, Variacion=.32).name; tl = gama.material("Teja de la casa lejana", "#E08A58", "Teja vieja", Brillo=.45, Variacion=.25).name; comun.EXTRA.update({tj: gama.material, tl: gama.material})
    # columnas, vigas y tejado
    m = Malla("Columnas del porche"); [columna(m, (XC, s), PISO, 2.98, .92) for s in (7.92, 10.93, 12.40)]; m.hecho(None, .008); pe = math.atan2(2.35, 3.45); v = .66; m = Malla("Vigas"); c.caja(m, 5, F_IN - .5, -.10, .10, 2.98, 3.14, CAOBA)
    for s in (7.92, 9.4, 10.93, 12.40, 13.3): c.caja(m, s - .06, s + .06, -1.2, .35, 3.02, 3.13, CAOBA)
    m.hecho(None, .01); tejado("Tejado de la casa", faldon(c, 3.0, F_IN, v, 2.95, pe), F_IN - 3.0, 4.15, tj, (.24, .36), .045, semilla=21); alero(c, 3.2, F_IN - .1, v - .04, 2.93, pe, .52, (.08, .11), mt=CAOBA); m = Malla("Cumbrera")
    for i in range(int((F_IN - 3) / .36)): m.torno([(.12, 0), (.105, .40)], "Barro", (0, 0, 0), 10); k = len(m.v) - 20; M = Matrix.Translation((XC + v - 3.45, 3.0 + i * .36, 5.36)) @ Matrix.Rotation(R(-90), 4, "X"); m.v[k:] = [M @ q for q in m.v[k:]]
    m.hecho(); silla(suelo(368, 474, PISO), R(100)).scale = (.74,) * 3


def bajo_y_tapias():
    pie = con_musgo("Piedra con musgo", "Gris piedra", .80, -.55, .85, "#7F7C1E", Color=lin("#74633F"), Variacion=.7, Escala=5.0, Estuco=.9); tap = con_musgo("Tapia con musgo", "Crema tapia", .22, .66, .75); m = Malla("Muro bajo de piedra"); a, b = Vector((-5.98, 8.62, 0)), Vector((-4.15, 2.6, 0)); u = (b - a).normalized(); n = Vector((-u.y, u.x, 0)); L = (b - a).length; rr = random.Random(3); t = 0
    M = Matrix(((u.x, n.x, 0, a.x), (u.y, n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    if (n.x > 0): M = M @ Matrix.Diagonal((1, -1, 1, 1))
    while t < L: l = min(rr.uniform(1.5, 2.3), L - t + .05); m.caja((t, -.02, -.1), (t + l, .55, .43), pie, M, rr.random()); t += l
    o = m.hecho(None, .05); q = o.modifiers.new("Dividir", "SUBSURF"); q.subdivision_type = "SIMPLE"; q.levels = q.render_levels = 5; tx = bpy.data.textures.new("Piedra", "CLOUDS"); tx.noise_scale = .22; tx.noise_depth = 3; q = o.modifiers.new("Relieve", "DISPLACE"); q.texture = tx; q.strength = .09; q.mid_level = .5; q.texture_coords = "GLOBAL"
    # tapia de la izquierda, con pilares y portón
    q = P(570, HOR, 18); f = Fachada((q.x, q.y), 1076); m = Malla("Tapia"); z = .1; f.caja(m, -2.1, 0, -1.0, .12, z, 2.02, tap); f.caja(m, -2.15, .05, -1.05, .17, z, .75, tap); f.caja(m, 0, 7.6, -.25, 0, z, 1.80, tap); f.caja(m, 0, 7.6, -.30, .06, 1.80, 1.88, tap); f.caja(m, 0, 7.6, -.3, .05, z, .72, tap)
    def pilar(m, a, b, h, mt, f=f, fu=.10, cap=None):
        f.caja(m, a, b, -.35, fu, z, h, mt); f.caja(m, a - .08, b + .08, -.43, fu + .08, h, h + .10, cap or mt); k = len(m.v); mi = m._m(cap or mt); s = (a + b) / 2; w = (b - a) / 2 + .05; y = (fu - .35) / 2; e = (fu + .35) / 2 + .05; m.v += [f.p(s - w, y + e, h + .1), f.p(s + w, y + e, h + .1), f.p(s + w, y - e, h + .1), f.p(s - w, y - e, h + .1), f.p(s, y, h + .1 + .22)]; m.t += [.5] * 5; [m.cara([k + i, k + (i + 1) % 4, k + 4][::f.lado], mi, suave=False) for i in range(4)]
    pilar(m, 7.6, 9.9, 2.10, tap); pilar(m, 13.9, 16.6, 2.12, tap); f.caja(m, 16.6, 24, -.25, 0, z, 1.80, tap); f.caja(m, 16.6, 24, -.30, .06, 1.80, 1.90, tap); [pilar(m, a, a + 3.2, 2.5, tap, cap="Barro") for a in (37, 45, 54)]; f.caja(m, 37, 57, -.25, 0, z, 2.35, tap); m.hecho(None, .02); m = Malla("Portón"); n = 13
    for i in range(n): a = 9.95 + 3.9 * i / n; f.caja(m, a + .015, a + 3.9 / n - .015, -.10, -.05, .30, 2.02 + .10 * math.sin(math.pi * (i + .5) / n), "Madera de portón", i / n)
    for y in (.55, 1.75): f.caja(m, 9.95, 13.85, -.14, -.10, y, y + .12, "Madera de portón")
    m.hecho(None, .01)
    # muro de la derecha, a contraluz
    q = P(1190, HOR, 16); d = Fachada((q.x, q.y), 1045, -1); cl = gama.material("Crema a contraluz", "#CFC6BA", "Crema casa", Luz_extra=.10).name; ro = gama.material("Rojo a contraluz", "#8A5F56", "Rojo zócalo", Luz_extra=.08).name; comun.EXTRA.update({cl: gama.material, ro: gama.material}); m = Malla("Muro derecho")
    d.caja(m, -13, .3, -.3, 0, 0, 1.76, cl); d.caja(m, -13, .3, -.36, .05, 1.70, 1.88, ro); d.caja(m, -13, .3, -.3, .05, 0, .70, ro)
    for a in (0, -6.26, -12.5): d.caja(m, a, a + .62, -.35, .28, 0, 1.96, cl); d.caja(m, a - .04, a + .66, -.4, .32, 0, .72, ro); pilar(m, a, a + .62, 1.94, cl, d, .28, ro)
    d.caja(m, 6.5, 16, -.3, 0, 0, 2.0, cl); m.hecho(None, .02); m = Malla("Portón derecho"); [d.caja(m, 3.0 + i * .44, 3.4 + i * .44, -.1, -.04, .15, 1.9, "Madera de portón", i / 8) for i in range(8)]; m.hecho(); return f, d


def casa_lejana():
    k = 40 / F; o = P(640, HOR, 40); u = Vector((CA, SA, 0)); f = Fachada((o.x, o.y)); f.u, f.n = u, Vector((SA, -CA, 0)); f.M = Matrix(((u.x, 0, f.n.x, o.x), (u.y, 0, f.n.y, o.y), (0, 1, 0, 0), (0, 0, 0, 1))); f.C = Matrix(((u.x, f.n.x, 0, o.x), (u.y, f.n.y, 0, o.y), (0, 0, 1, 0), (0, 0, 0, 1))); z = ALTO + (HOR - 402) * k; W = 268 * k; h = 76 * k
    m = Malla("Casa lejana"); f.caja(m, -2, W - .5, -9, -1.0, 0, z, "Crema de la pilastra"); [f.caja(m, W - .55, W - .30, -1.2 - 2.4 * i, -.95 - 2.4 * i, 0, z, "Crema de la pilastra") for i in range(4)]; f.caja(m, W - .5, W - .2, -9, -.8, z - .15, z + .02, CAOBA); f.caja(m, -2, W, -.9, -.7, z - .15, z + .02, CAOBA); m.hecho(None, .02); pe = R(38); fl = h / math.sin(pe) + .2; tejado("Tejado lejano", faldon(f, -3, W, 0, z, pe), W + 3, fl, "Teja de la casa lejana", (.30, .42), cortes=(0, .80), semilla=31)
    g = Fachada((0, 0)); g.u, g.n = -f.n, f.u; q = f.p(W, 0, 0); g.C = Matrix(((g.u.x, g.n.x, 0, q.x), (g.u.y, g.n.y, 0, q.y), (0, 0, 1, 0), (0, 0, 0, 1))); tejado("Tejado lejano lateral", faldon(g, 0, 10, 0, z, pe), 10, fl, "Teja de la casa lejana", (.30, .42), cortes=(.80, .8), semilla=33)


def agua_(x, y, TI=.027): nw = Vector((SA * math.sin(TI), -CA * math.sin(TI), math.cos(TI))); r = rayo(x, y); o = Vector((0, 0, ALTO)); return o + r * ((suelo(700, 736, .024) - o).dot(nw) / r.dot(nw))


def suelos():
    m = Malla("Calzada"); m.caja((-60, -3, -.1), (60, 170, 0), "Asfalto de la casa"); o = m.hecho(); tie = con_musgo("Tierra con hierba", "Piedra rosada", 1.0, -.6, .62, Color=lin("#C2A57C")); k = [suelo(x, y, .12) for x, y in ((352, 566), (420, 560), (500, 551), (600, 537), (700, 527), (800, 519.5), (900, 514), (1000, 509))]; b = [Vector((-9, 8, .43)), Vector((-9.5, 10, .43)), Vector((-10, 13, .42)), *[P(x, HOR, D) + Vector((0, 0, -.29)) for x, D in ((560, 24), (650, 34), (740, 50), (840, 90), (930, 170))]]; m = Malla("Ribera"); mi = m._m(tie); n = len(k)
    for i, (p, q) in enumerate(zip(k, b)): d = q - p; m.v += [p - Vector((0, 0, .14)), p, p + d * .12 + Vector((0, 0, .05)), Vector((q.x, q.y, max(q.z, .2)))]; m.t += [.5] * 4
    for i in range(n - 1): [m.cara([i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1], mi) for j in range(3)]
    m.hecho(); rr = random.Random(5); pts = pl.camino(k, 10); m = Malla("Bordillo de la casa"); kb = con_musgo("Bordillo con musgo", "Piedra rosada", .4, -.5, .38, Color=lin("#C9AE88"))
    def bord(m, pts, mt, an=.2, al=.14):
        q = [pts[0]]; [q.append(p) for p in pts if (p - q[-1]).length > .8]; pts = q
        for p, q in zip(pts, pts[1:]): d = q - p; l = d.length; d.normalize(); e = Vector((-d.y, d.x, 0)); M = Matrix(((d.x, e.x, 0, p.x), (d.y, e.y, 0, p.y), (0, 0, 1, 0), (0, 0, 0, 1))); m.caja((.01, -an / 2, -.02), (l - .01, an / 2, al + rr.uniform(-.01, .01)), mt, M, rr.random())
    bord(m, pts, kb); r = [suelo(x, y, .1) for x, y in ((1040, 510), (1078, 517), (1085, 525), (1120, 535), (1200, 553), (1307, 571), (1420, 590))]; pr = pl.camino(r, 8); ad = con_musgo("Acera derecha", "Gris piedra", .5, -.4, .5, "#7F8A34", Color=lin("#9A938A")); bord(m, pr, ad, .22, .12); m.hecho(None, .02); m = Malla("Acera de la derecha"); mi = m._m(ad); q = P(1190, HOR, 16); d = Fachada((q.x, q.y), 1045, -1); fin = [d.p(s, .02, .16) for s in (90, 60, 42, 18, 0, -7, -12)]
    for i, (p, e) in enumerate(zip(r, fin)): m.v += [p, e]; m.t += [.5] * 2
    for i in range(len(r) - 1): m.cara([i * 2 + 1, i * 2, i * 2 + 2, i * 2 + 3], mi)
    m.hecho()
    # charco: espejo con ondas suaves y borde mojado
    TI = .027; nw = Vector((SA * math.sin(TI), -CA * math.sin(TI), math.cos(TI))); p0 = suelo(700, 736, .012)   # 1,5° hacia la cámara: enseña más cielo, como la referencia
    def agua(x, y, e=0): r = rayo(x, y); o = Vector((0, 0, ALTO)); return o + r * ((p0 + nw * e - o).dot(nw) / r.dot(nw))
    c = pl.camino([(x, y, 0) for x, y in ((262, 648), (285, 615), (350, 603), (470, 598), (600, 599), (700, 606), (760, 616), (850, 632), (960, 647), (1060, 668), (1130, 690), (1190, 716), (1250, 760), (900, 850), (500, 850), (330, 765), (300, 705), (235, 672), (262, 648))], 9); ce = agua(700, 670)
    def disco(n, k, e, mt):
        me = bpy.data.meshes.new(n); q = sum(c, Vector()) / len(c); vs = [tuple(agua(q.x + (p.x - q.x) * k + 5 * math.sin(i * 1.7) + 4 * math.sin(i * .6), max(585, q.y + (p.y - q.y) * k + 1.6 * math.sin(i * 1.1) + 1.2 * math.sin(i * 2.9)), e)) for i, p in enumerate(c[:-1])]; me.from_pydata(vs, [], [tuple(range(len(vs)))]); me.materials.append(mt); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
    ag = bpy.data.materials.new("Agua del charco"); g = G(arbol=ag.node_tree); p = g.n("ShaderNodeNewGeometry").outputs["Position"]; t = g.n("ShaderNodeValue"); t.name = "Tiempo"; dr = t.outputs[0].driver_add("default_value").driver; dr.expression = "frame/24"; n1 = g.ruido(g.vm("ADD", p, g.vec(g.por(t.outputs[0], .05), g.por(t.outputs[0], .03))), 2.2); n2 = g.ruido(g.vm("ADD", p, g.vec(g.por(t.outputs[0], -.04), g.por(t.outputs[0], .06))), 5.0); bp = g.n("ShaderNodeBump"); bp.name = "Ondas"; bp.inputs["Strength"].default_value = .016; bp.inputs["Distance"].default_value = .02; g.con(g.suma(n1, n2), bp.inputs["Height"])
    gl = g.n("ShaderNodeBsdfGlossy"); gl.inputs["Color"].default_value = lin("#D3E0F1"); gl.inputs["Roughness"].default_value = .0; g.con(bp.outputs[0], gl.inputs["Normal"]); o = g.n("ShaderNodeOutputMaterial"); g.con(gl.outputs[0], o.inputs[0]); disco("Charco", 1, .0, ag); mo = gama.material("Asfalto mojado", "#54484A", "Gris piedra"); mo.node_tree.nodes["Pintado"].inputs["Variacion"].default_value = .3; disco("Borde mojado", 1.05, -.004, mo)
    lp = bpy.data.lightprobes.new("Espejo del charco", "PLANE"); po = bpy.data.objects.new("Espejo del charco", lp); po.location = ce + nw * .010; po.rotation_euler = nw.to_track_quat("Z", "Y").to_euler(); po.scale = (6, 6, 1); lp.influence_distance = .12; bpy.context.scene.collection.objects.link(po)


def hierba(m, p, n=9, h=.16, mh="Follaje fresco", r=1):
    rr = random.Random(r)
    for i in range(n): m.hoja(Vector(p) + Vector((rr.gauss(0, .05), rr.gauss(0, .05), 0)), pl.pol(rr.uniform(0, 6.3), rr.uniform(.6, 1.35)), pl.pol(rr.uniform(0, 6.3)), h * rr.uniform(.6, 1.2), h * .16, mh, "lanza", .8, .3, rr.random(), 4, 1)


def banano(nombre, hojas, r=1, alto=1.6):
    """Banano con hojas anchas; hojas = [(acimut, elevación, largo, caída)]."""
    m = Malla(nombre); rr = random.Random(r); m.tubo([(0, 0, 0), (.03, 0, alto * .6), (.02, 0, alto)], [.14, .11, .07], "Hoja de banano", 12, .2)
    for az, el, L, ca in hojas:
        d = pl.pol(az, el); p = Vector((.02, 0, alto - .15)); q = p + d * L * .22; m.tubo([p, p + d * L * .1, q], [.035, .028, .02], "Hoja de banano", 6, .6); lado = Vector((0, 0, 1)) if abs(d.z) < .92 else Vector((.3, -1, .2)); m.hoja(q, d, lado + Vector((.25, -.7, 0)), L, L * .30, "Hoja de banano", "banano", ca, .42, rr.uniform(.2, .95), 26, 4)
    return m


def plantas(f, d):
    ab, V = pl.arbusto, []
    def pon(m, p, esc=1.0, giro=0.0, alto=1.0, va=.05, al=.02): o = m.hecho(); o.location = p; o.scale = (esc,) * 3; o.rotation_euler.z = giro; viento(o, va, al, alto); return o
    mc = con_musgo("Maceta con musgo", "Barro", .60, -.1, .45, "#8E8A22", Color=lin("#DC8E62"), Luz_extra=.32, Variacion=.5, Escala=6)
    hb = gama.material("Hibisco rojo", "#F0503C", "Flor de hibisco", Variacion=.75, Nervios=.35).name; bn = gama.material("Hoja de banano", "#86B53E", "Follaje banano", Brillo=.30, Nervios=.55, Variacion=.65).name; comun.EXTRA.update({hb: gama.material, bn: gama.material})
    # hibisco en su maceta, sobre el muro bajo
    m = ab("Hibisco en maceta", 1.02, .62, 13, 9, .19, .125, "oval", FO("Follaje en sombra", "Follaje bosque", "Follaje fresco"), ("cono", .245, .42), 4, .7, .18, 4, mc); ph = suelo(56, 528, .43)
    for x, y, r_ in ((45, 327, .105), (94, 380, .105)): q = P(x, y, (Matrix(((CA, SA, 0), (-SA, CA, 0), (0, 0, 1))) @ (ph - Vector((0, 0, 0)))).y - .42); gama.flor(m, q - ph, rayo(x, y) * -1 + Vector((.15, 0, .25)), r_, hb, 5, None, .92, .34, .4, .45, n=5); gama.flor(m, q - ph - rayo(x, y).normalized() * .012, rayo(x, y) * -1 + Vector((.15, 0, .25)), r_ * .42, "Arce rojo", 5, None, .5, .34, .4, .3, "lanza", n=3); e = (rayo(x, y) * -1 + Vector((.3, 0, .1))).normalized(); m.tubo([q - ph, q - ph + e * .10], [.008, .005], "Flor de hibisco", 6)
    pon(m, ph, 1, .0, 1.2); pon(ab("Planta del porche", .62, .50, 24, 9, .22, .08, "lanza", FO(), ("cono", .17, .32), 6, .9, .15, 0, mc), suelo(477, 481, PISO), 1, .3, .8)
    fc = gama.material("Coral suave", "#F09A72", "Flor coral").name; comun.EXTRA[fc] = gama.material
    # flor coral colgando sobre la tapia, banano y maleza
    rr = random.Random(8); m = Malla("Arbusto de flor coral"); c = [(P(x, y, D), r * D / F) for x, y, r, D in ((572, 392, 26, 18.6), (600, 372, 30, 19.0), (632, 382, 32, 19.6), (612, 408, 26, 18.7), (660, 400, 28, 20.4), (645, 425, 18, 19.6), (690, 412, 24, 21.4), (628, 440, 13, 19.4), (590, 412, 20, 18.6), (670, 425, 16, 20.6))]; o0 = f.p(3, 0, 1.4)
    pl.mata(m, [(*(p - o0), r) for p, r in c], 85, 5, .24, .115, FO())
    for _ in range(85): p, r = rr.choice(c); e = Vector((rr.gauss(.3, .7), rr.gauss(-.7, .5), rr.gauss(.4, .6))).normalized(); gama.flor(m, p - o0 + e * r * rr.uniform(.95, 1.2), e + Vector((0, -.5, .1)), .095, fc if rr.random() < .8 else "Flor coral", 5, None, .7, .3, rr.random() * 6, rr.random(), "lanza", 3)
    pon(m, o0, 1, 0, 1.2, .03)
    pb = P(640, HOR, 23); pb.z = .3; g = lambda x: GIRO + R(x)   # acimut 0 = derecha del cuadro
    pon(banano("Banano", [(g(120), R(83), 2.35, .22), (g(66), R(70), 1.9, .45), (g(30), R(50), 2.5, .55), (g(-8), R(30), 2.9, 1.1), (g(-20), R(8), 2.6, 1.0), (g(168), R(44), 2.4, 1.2), (g(196), R(16), 2.0, 1.0), (g(140), R(62), 1.6, .8)], 3, 3.0), pb, 1, 0, 3.8, .10, .05); pc = P(545, HOR, 21); pc.z = .3; pon(banano("Banano pequeño", [(g(100), R(75), 1.1, .5), (g(50), R(60), 1.1, .7), (g(150), R(52), 1.1, .8), (g(185), R(20), 1.0, .8), (g(10), R(30), 1.1, .9)], 5, 2.2), pc, 1, 0, 2.5, .08, .05)
    def masa(n, bolas, mh, L, nh, D0, va=.05):
        m = Malla(n); o = P(bolas[0][0], bolas[0][1], D0); pl.mata(m, [(*(P(x, y, D0 + dz) - o), r * D0 / F) for x, y, r, dz in bolas], nh, int(o.y * 10), L, L * .62, mh); q = m.hecho(); q.location = o; viento(q, va, va * .5, 1.0); return q
    masa("Maleza de la tapia", [(880, 480, 26, 0), (862, 500, 22, -.3), (900, 500, 20, 0), (872, 455, 18, .2), (890, 445, 16, .3), (850, 478, 18, 0)], FO("Follaje bosque", "Follaje banano", "Follaje lima"), .42, 60, 30); masa("Maleza tras la tapia", [(800, 425, 28, 0), (770, 415, 24, 0), (700, 395, 26, 0), (745, 392, 20, 1), (828, 432, 16, 0)], FO(), .36, 80, 33); masa("Verde tras el porche", [(460, 340, 30, 0), (500, 330, 34, 0), (460, 400, 34, 0), (505, 390, 30, 0), (545, 360, 28, 1), (580, 335, 22, 1), (430, 360, 20, 0)], FO("Follaje en sombra", "Follaje bosque", "Follaje fresco"), .30, 90, 25)
    masa("Mata de la derecha", [(1125, 410, 28, 0), (1150, 385, 32, 0), (1185, 370, 30, 0), (1130, 440, 22, 0), (1165, 350, 26, 0), (1210, 365, 24, 0), (1145, 465, 14, 0)], FO(), .27, 85, 19); masa("Planta baja de la derecha", [(1145, 505, 13, 0), (1152, 515, 10, 0)], FO("Follaje en sombra", "Follaje bosque", "Follaje fresco"), .22, 40, 17)
    m = Malla("Hierba"); [hierba(m, suelo(x, y, z), 9, h, "Follaje fresco" if i % 2 else "Follaje banano", i) for i, (x, y, z, h) in enumerate([(276, 522, .43, .20), (95, 526, .43, .13), (195, 521, .43, .12), (290, 521, .43, .14), (150, 524, .43, .11)])]
    k = [suelo(x, y, .12) for x, y in ((420, 566), (500, 552), (600, 535), (700, 525), (800, 518.5), (900, 513.5))]; c = pl.camino(k, 14); [hierba(m, p + Vector((rr.gauss(-.25, .2), rr.gauss(0, .1), .05)), 9, .17, "Follaje fresco" if i % 2 else "Musgo", i) for i, p in enumerate(c * 2)]; k = [suelo(x, y, .1) for x, y in ((1085, 522), (1120, 531), (1200, 547), (1307, 563))]; [hierba(m, p + Vector((rr.uniform(.1, .5), 0, .03)), 7, .12, "Follaje bosque" if i % 2 else "Musgo", 99 + i) for i, p in enumerate(pl.camino(k, 12) * 2)]; o = m.hecho(); viento(o, .0, .015, 1)
    for i, (x, y, z, r) in enumerate(((320, 580, 0, .10), (372, 570, .02, .13), (384, 566, .05, .09), (75, 628, 0, .12), (100, 622, 0, .09), (15, 655, 0, .13), (45, 650, 0, .08), (276, 512, .5, .09))): o = suelo(x, y, z); pon(pl.mata(Malla("Brote del suelo"), [(0, 0, r * .8, r)], 13, i, .15, .075, FO("Follaje bosque", "Follaje fresco", "Follaje fresco")), o, 1, 0, .4, .012, .012)
    m = Malla("Hojas secas"); [m.hoja((suelo(x, y) + Vector((0, 0, .015))) if y == 692 else agua_(x, y), (math.cos(a), math.sin(a), .12), (0, -.2, 1), L, L * .42, "Hoja seca" if i % 2 else "Otoño amarillo", "oval", .35, .25, .7, 6, 2) for i, (x, y, a, L) in enumerate(((70, 692, .2, .19), (258, 694, .1, .10), (237, 681, .3, .055), (1062, 672, .2, .06), (1178, 692, .1, .10)))]; m.hecho()
    comun.EXTRA["Corteza a la sombra"] = gama.material
    # rama de primer plano
    fr = -rayo(300, 150).normalized(); m = Malla("Rama de primer plano")
    for i, (pz, gr, nr, la, ho, pp) in enumerate(((3.9, .035, 6, .30, 4, ((-40, 130), (10, 70), (50, 25), (100, -15), (150, -50))), (4.0, .020, 6, .28, 3, ((60, 20), (120, 5), (190, 10), (235, 45))), (4.1, .018, 6, .28, 3, ((90, -10), (180, -15), (280, 5), (370, 25))), (4.2, .016, 5, .26, 3, ((250, -50), (340, -40), (430, -25), (490, 0))), (3.8, .018, 5, .30, 4, ((-40, 85), (20, 60), (60, 70), (85, 95))), (4.0, .014, 3, .22, 4, ((330, -30), (380, -5), (410, 25), (425, 45))))): pl.rama(m, [P(x, y, pz) for x, y in pp], gr, nr, la, .180, .125, ("Follaje en sombra", "Follaje bosque", "Follaje fresco"), 70 + i, fr, "corazon", ho, .5, .05, .75)
    m.tubo([P(-30, 330, 4.4), P(-12, 230, 4.3), P(15, 140, 4.2), P(45, 60, 4.1), P(95, -10, 4.0)], [.075, .07, .055, .045, .035], gama.material("Corteza a la sombra", "#A89472", "Corteza gris", Luz_extra=.30).name, 12); o = m.hecho(); viento(o, .012, .018, 1)


def fondo():
    comun.EXTRA["Hoja palmera"] = lambda n: gama.material(n, "#9CBE5E", "Follaje cocotero", Brillo=.30)
    for x, y, r, s, inc in ((565, 88, 128, 1, .9), (727, 205, 57, 2, .4), (1122, 200, 72, 3, .1), (1066, 332, 64, 4, -1.1), (969, 402, 21, 5, .2), (931, 422, 15, 6, .2), (1062, 466, 13, 7, .1)):
        D = 3.2 / (r / F); p = P(x, y, D); o = pl.cocotero("Cocotero", max(3, p.z), 3.0, 19, s, inc).hecho(); o.location = (p.x - inc * CA, p.y - inc * SA, 0); o.rotation_euler.z = GIRO; viento(o, .16, .09, p.z)
    o = pl.cocotero("Cocotero del reflejo", 9.0, 3.0, 19, 2, .4).hecho(); q = P(792, 372, 14); o.scale = (.20,) * 3; o.location = (q.x, q.y, q.z - 1.8); o.rotation_euler.z = GIRO; o.visible_camera = False; o.visible_shadow = False; viento(o, .16, .09, 9)
    def copa(n, x, y, D, bolas, mh, h, L):
        k = D / F; o = pl.arbol(n, [(a * k, 0 if i % 2 else 1.5, b * k, c * k) for i, (a, b, c) in enumerate(bolas)], int(h * (1.6 / (max(c for *_, c in bolas) * k) ** 2) + 1), L, L * .62, mh, 0, int(x)).hecho(); q = P(x, y, D); o.location = (q.x, q.y, q.z - max(c for *_, c in bolas) * k); o.rotation_euler.z = GIRO; viento(o, .06, .06, 4)
    copa("Árbol redondo", 880, 340, 55, [(-35, -8, 26), (-10, 22, 26), (22, 18, 26), (45, -8, 22), (5, -22, 28), (-50, 20, 16)], FO("Follaje lejano", "Follaje bosque", "Follaje fresco"), 1700, .7); copa("Árbol alto", 790, 295, 70, [(0, 0, 18), (-14, -12, 14), (16, -8, 14)], "Follaje lejano", 800, .8); copa("Árboles tras la casa", 480, 200, 32, [(-40, 0, 24), (-10, -10, 26), (25, 5, 26), (50, -15, 22), (-110, -90, 26), (-140, -60, 22), (-80, -60, 22), (0, -45, 26)], FO(), 1500, .55)
    copa("Árbol de la derecha", 1245, 235, 24, [(-20, 95, 40), (30, 100, 44), (60, 40, 50), (0, 30, 46), (-48, -10, 34), (20, -40, 46), (65, -60, 44), (-30, -65, 30), (-70, -80, 24)], FO("Follaje lejano", "Follaje bosque", "Follaje fresco"), 1700, .44); copa("Orilla", 962, 472, 80, [(-45, 5, 14), (-25, -5, 17), (0, 0, 20), (18, 8, 22), (32, -4, 18), (-12, -16, 14), (12, -20, 17)], "Follaje lejano", 1500, .9); copa("Orilla derecha", 1095, 488, 95, [(-38, 0, 7), (-22, 2, 8), (-4, 4, 9), (25, 8, 14), (45, 0, 16)], "Follaje lejano", 1200, .9)
    m = Malla("Mar"); a, b, c, e = P(900, HOR + 6, 150), P(1160, HOR + 6, 150), P(1160, HOR - 1, 285), P(900, HOR - 1, 285); m.v += [a, b, c, e]; m.t += [.5] * 4; m.cara([0, 1, 2, 3], m._m("Mar")); D = 280; k = len(m.v); X = list(range(940, 1160, 5)); [m.v.extend((P(x, HOR + 2, D), P(x, HOR - 8 - 5 * math.sin(x * .031) - 3 * math.sin(x * .083 + 1), D))) for x in X]; m.t += [.5] * (2 * len(X)); [m.cara([k + 2 * i, k + 2 * i + 2, k + 2 * i + 3, k + 2 * i + 1], m._m("Monte azul")) for i in range(len(X) - 1)]; m.hecho()


def sombras():
    rr = random.Random(12); m = Malla("Copas que dan sombra"); H = "Follaje bosque"
    for x, y, a, b, n in ((900, 546, 210, 6, 120), (1150, 580, 190, 14, 95), (640, 588, 260, 10, 130), (1050, 625, 270, 17, 120), (1200, 660, 180, 30, 105), (840, 533, 120, 3, 60), (130, 690, 240, 36, 170), (140, 640, 190, 20, 130), (330, 596, 120, 6, 40), (900, 600, 260, 12, 130), (1180, 715, 170, 22, 65), (800, 575, 200, 8, 60)):
        for _ in range(n):
            t = rr.random() * 6.283; q = rr.random() ** .5; p = suelo(x + a * q * math.cos(t), y + b * q * math.sin(t)) + SOL * rr.uniform(3.2, 4.6)
            for _ in range(5): m.hoja(p + Vector((rr.gauss(0, .16), rr.gauss(0, .16), rr.gauss(0, .1))), pl.pol(rr.uniform(0, 6.3)), SOL, .27, .16, H, "oval", .3, .1, .5, 5, 1)
    m.hecho().visible_camera = False
    def plana(m, p, L, n=6, r=.15, dr=SOL, t=2.0):
        for _ in range(n): a = rr.uniform(0, 6.3); q = rr.uniform(.7, 1.25); m.hoja(Vector(p) + dr * t + Vector((rr.uniform(-.1, .1), rr.gauss(0, r), rr.gauss(0, r))), (0, math.cos(a), math.sin(a)), (1, 0, 0), L * q, L * .62 * q, H, "oval", .2, .1, .5, 6, 1)
    m = Malla("Hojas sobre la casa"); [plana(m, (XC, rr.uniform(3, 7.4), rr.uniform(.4, 3.0)), .20) for _ in range(46)]; [plana(m, (XC + .28, rr.uniform(7.2, 12.9), rr.uniform(.2, .8)), .15, 6) for _ in range(20)]; m.hecho().visible_camera = False
    m = Malla("Hojas del porche"); L_ = Vector((1, -.10, .62)).normalized(); 
    for _ in range(1000):
        q = Vector((XM, rr.uniform(7.0, 13.4), rr.uniform(.6, 3.2))); u, v = px(q); cl = min(((u - a) / c / 1.35) ** 2 + ((v - b) / d / 1.3) ** 2 for a, b, c, d in ((170, 285, 24, 26), (330, 338, 26, 20), (298, 412, 26, 42), (352, 330, 10, 22), (285, 462, 16, 10), (228, 330, 8, 60)))
        if cl > 1 or rr.random() < .07: plana(m, q, .22, 7, .14, L_, 3.2)
    m.hecho().visible_camera = False


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; ob = bpy.data.objects
    cielo([(0, "#0370E4"), (150, "#0B7BE8"), (330, "#3E9CF0"), (430, "#8ACAF4"), (505, "#B4DEF4")], [dict(x=885, y=178, an=560, al=400, u=(.12, .47), v=(.12, .74), borde=.10), dict(x=1010, y=290, an=420, al=170, u=(.60, .95), v=(.10, .42), borde=.22, fuerza=.95), dict(x=600, y=215, an=460, al=230, u=(.44, .70), v=(.10, .44), borde=.22, fuerza=.9), dict(x=1000, y=400, an=420, al=120, u=(.02, .40), v=(.07, .24), borde=.28, fuerza=.8), dict(x=1220, y=190, an=260, al=110, u=(.44, .62), v=(.08, .24), borde=.3, fuerza=.7)])
    casa(); f, d = bajo_y_tapias(); casa_lejana(); suelos()
    if "plantas" not in SIN: plantas(f, d)
    if "fondo" not in SIN: fondo()
    if "sombras" not in SIN: sombras()
    def col(n, q):
        c = bpy.data.collections.new(n); [c.objects.link(o) for o in ob if o.type == "MESH" and q(o)]; return c
    def sol(n, v, e, rec, blo): l = ob.new(n, bpy.data.lights.new(n, "SUN")); l.data.energy = e; l.data.angle = .008; l.data.shadow_maximum_resolution = .006; l.rotation_euler = (-v.normalized()).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(l); l.light_linking.receiver_collection = rec; l.light_linking.blocker_collection = blo
    em = lambda *p: (lambda o: o.name.startswith(p)); por = em("Porche"); hp = em("Hojas del porche"); fon = em("Cocotero", "Árbol", "Orilla", "Tejado lejano", "Casa lejana"); cols = em("Columnas", "Silla"); ram = em("Rama"); mat_ = em("Hibisco", "Planta", "Arbusto", "Banano", "Brote", "Maleza", "Verde", "Mata", "Hierba"); der = em("Muro derecho", "Portón derecho")
    sol("Sol", SOL, 3.75, col("Recibe sol", lambda o: not (por(o) or fon(o) or ram(o) or mat_(o) or cols(o))), col("Tapa sol", lambda o: not (hp(o) or em("Banano", "Maleza tras")(o) or fon(o) or ram(o) or der(o)))); sol("Sol del porche", Vector((1, -.10, .62)), 2.6, col("Recibe porche", por), col("Tapa porche", hp)); sol("Sol de la madera", Vector((-.45, -.7, .5)), 2.7, col("Recibe madera", cols), col("Tapa madera", lambda o: cols(o) or em("Hojas sobre")(o)))
    sol("Sol del fondo", Vector((.55, -.75, 1.15)), 3.2, col("Recibe fondo", fon), col("Tapa fondo", fon)); sol("Sol de la rama", Vector((.45, -.35, 1.05)), 2.3, col("Recibe rama", ram), col("Tapa rama", ram)); sol("Sol de las matas", Vector((.85, -.40, 1.2)), 2.7, col("Recibe matas", mat_), col("Tapa matas", mat_))
    for o in ob: o.hide_probe_plane = em("Teja", "Tejado", "Cumbrera", "Casa lejana", "Árbol", "Orilla", "Maleza tras", "Portón", "Mata", "Muro derecho", "Copas que", "Hojas sobre", "Hojas del porche")(o)   # el reflejo queda limpio, como en la referencia
    w = bpy.data.worlds.new("Sin luz ambiente"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w; c = ob.new("Cámara", bpy.data.cameras.new("Cámara")); c.data.sensor_width = 36; c.data.lens = 36 * F / AN; c.data.shift_y = (HOR - CY) / AN; c.data.clip_end = 4000; c.location = (0, 0, ALTO); c.rotation_euler = (R(90), 0, GIRO); sc.collection.objects.link(c); sc.camera = c
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = int(arg("muestras", "64")); sc.eevee.use_raytracing = True; sc.eevee.use_overscan = True; sc.eevee.overscan_size = 5; sc.view_settings.view_transform = "Standard"; an = int(arg("ancho", "2614")); sc.render.resolution_x, sc.render.resolution_y = an, round(an * AL / AN); sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 192; sc.frame_set(int(arg("cuadro", "1")))
    if arg("blend"): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend")), compress=True)
    sc.render.filepath = os.path.abspath(arg("salida")); bpy.ops.render.render(write_still=True); print("CASA", sc.render.filepath, len(sc.objects))


if __name__ == "__main__": main()
