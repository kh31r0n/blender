"""Pelo corto de los personajes: un casco con el volumen del peinado y mechones de contorno a tinta que lo peinan.

Todo se coloca en la «esfera» del peinado: th, grados desde la coronilla hacia abajo, y fi, grados alrededor (0 = frente, + = izquierda del personaje, 180 = nuca), con centro en
CENTRO. El radio sale de las siluetas de frente y de perfil de cada peinado. Un peinado es un diccionario como ATRAS.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
import craneo as CR, rostro as RO
import cabeza as K, colores, tema_anime as T
from craneo import t_
from cabeza import curva, paso, campana, catmull
from tema_anime import G

CENTRO = np.array([0, -60, -120.0]); R_ = np.radians

ATRAS = dict(   # peinado del antagonista: nace en el centro de la frente, sube y se va hacia los lados y atrás
    frente=t_((0, 177), (18, 178), (31, 190), (44, 189), (54, 190), (65, 180), (73, 152), (95, 147), (180, 147)), lado=t_((0, 178), (13, 177), (23, 172), (35, 172), (47, 170), (60, 163), (70, 159), (81, 151), (94, 143), (106, 138), (125, 122), (180, 122)),
    atras=t_((0, 177), (20, 178), (36, 176), (50, 174), (64, 172), (74, 171), (89, 171), (105, 164), (120, 163), (137, 180), (146, 206), (160, 250), (180, 260)), borde=34,
    # mechones: (puntos (fi, th), ancho en px, levanta, tono). Lado derecho del personaje; el izquierdo es su espejo con las diferencias de «otro»
    lados=[([(-1, 71), (-8, 57), (-25, 47), (-50, 46), (-80, 56), (-105, 69), (-126, 82)], 30, 3, .5), ([(-7, 71), (-17, 60), (-33, 55), (-55, 57), (-80, 66), (-104, 78), (-124, 91)], 27, 4, .45), ([(-17, 70), (-29, 63), (-46, 62), (-66, 67), (-84, 75), (-102, 84), (-118, 92)], 25, 4, .55), ([(-32, 70), (-44, 67), (-58, 69), (-72, 75), (-85, 83), (-97, 89), (-107, 93)], 20, 4, .4),
           ([(-46, 70), (-56, 72), (-67, 77), (-77, 85), (-86, 92), (-92, 97)], 16, 4, .5), ([(-61, 74), (-68, 82), (-74, 90), (-80, 98), (-84, 105)], 13, 3, .45), ([(2, 70), (-1, 53), (-12, 38), (-40, 30), (-85, 38), (-115, 53), (-135, 68)], 32, 3, .55), ([(6, 68), (6, 47), (-4, 27), (-60, 15), (-135, 28), (-150, 48), (-157, 66)], 30, 2, .5)],
    otro=[([(9, 71), (15, 59), (31, 51), (54, 49), (80, 57), (106, 71), (127, 85)], 29, 3, .5), ([(14, 71), (24, 62), (40, 58), (60, 60), (83, 69), (106, 80), (125, 92)], 26, 4, .55), ([(24, 70), (36, 64), (52, 64), (69, 70), (87, 77), (104, 85), (119, 93)], 23, 4, .45), ([(38, 70), (50, 67), (63, 71), (76, 77), (88, 84), (99, 90), (108, 94)], 19, 4, .55), ([(50, 70), (59, 73), (69, 79), (79, 86), (87, 93), (93, 98)], 15, 4, .4), ([(62, 74), (69, 82), (75, 90), (81, 98), (85, 105)], 13, 3, .5), ([(10, 69), (12, 52), (22, 37), (48, 31), (88, 40), (116, 55), (136, 70)], 31, 3, .45)],
    # detrás no hay mechones sueltos: es una masa plana con lo que se dibuja encima. Todo en píxeles vistos desde atrás (x + = izquierda del personaje, y), calcado de la hoja de pelo.
    # cuñas: la sombra de la capa de debajo que sube entre las puntas; puntas_: el pelo de arriba que baja sobre ella; líneas: tinta; brillos: zigzags de picos (x, y de arriba, x, y de la punta)
    detras=dict(
        corte=((-150, -38), (-118, -10), (-70, 2), (0, 6), (70, 2), (118, -10), (150, -38)),
        cunas=[([(-126, -84), (-122, -50), (-109, -20), (-94, 4)], 20), ([(-74, -78), (-70, -46), (-58, -15), (-44, 10)], 21), ([(-47, -54), (-40, -25), (-28, -2), (-17, 16)], 18), ([(-15, -17), (-11, -4), (-6, 10)], 9), ([(30, -36), (26, -18), (18, -2), (9, 14)], 16), ([(57, -74), (54, -46), (43, -15), (30, 10)], 21), ([(97, -90), (95, -56), (83, -20), (62, 7)], 21), ([(134, -84), (131, -52), (118, -22), (100, 2)], 19)],
        puntas_=[([(-112, -44), (-100, -18), (-82, 6)], 17), ([(-62, -32), (-52, -5), (-35, 22)], 18), ([(-34, -24), (-26, -4), (-14, 18)], 13), ([(0, -36), (0, -10), (0, 16)], 30), ([(43, -26), (34, -4), (20, 20)], 15), ([(74, -32), (62, -5), (45, 22)], 18), ([(112, -40), (102, -16), (84, 6)], 16)],
        lineas=[([(-26, -206), (-54, -186), (-63, -146), (-58, -100), (-46, -68), (-32, -50)], 2.4), ([(-19, -197), (-38, -171), (-47, -130), (-45, -90), (-37, -62)], 5.0), ([(9, -201), (38, -186), (58, -155), (66, -128), (65, -112)], 2.4), ([(14, -196), (36, -174), (50, -146), (57, -125)], 3.6), ([(-86, -180), (-62, -204), (-28, -212)], 5.0), ([(4, -205), (25, -213), (48, -204)], 4.6), ([(-90, -164), (-103, -136), (-108, -106), (-103, -80)], 2.2), ([(98, -160), (110, -132), (113, -106), (107, -82)], 2.0), ([(-86, 8), (-76, 28), (-67, 50)], 2.0), ([(-52, 20), (-40, 48), (-31, 76)], 2.2), ([(46, 24), (39, 50), (32, 74)], 2.0), ([(64, 20), (52, 36), (43, 52)], 2.0), ([(88, 4), (80, 26), (72, 44)], 1.8)],
        brillos=[[(-102, -174, -132, -128), (-116, -160, -121, -120), (-104, -162, -109, -120)], [(-94, -154, -99, -118), (-84, -146, -79, -108)], [(-37, -136, -34, -104), (-31, -128, -23, -108)], [(-9, -122, -8, -109)], [(36, -134, 25, -104), (36, -130, 39, -110), (41, -154, 47, -98)], [(80, -142, 82, -118)], [(93, -148, 96, -118), (103, -168, 110, -124), (112, -156, 121, -110)], [(118, -174, 131, -148)]]),
    # nuca: el borde en puntas, pintado sobre el cuello (x, y), del lado de la oreja al centro
    nuca=[(None, 40, -172), (88, 62), (90, 93), (81, 78), (79, 107), (70, 90), (65, 116), (57, 98), (51, 122), (42, 103), (35, 126), (26, 107), (18, 128), (9, 109), (0, 130)],
    # puntas que rompen la silueta: (puntos (fi, th, separación), ancho). Son el final de un mechón que se levanta
    puntas=[([(-60, 30, 0), (-74, 42, 2), (-84, 49, 7), (-92, 53, 25)], 22), ([(-62, 52, 0), (-78, 61, 3), (-88, 67, 11), (-96, 69.5, 31)], 24), ([(-30, 24, 0), (-52, 24, 2), (-72, 26, 6), (-88, 30, 18)], 20), ([(-74, 62, 0), (-82, 73, 3), (-88, 83, 8), (-91, 95, 20)], 22), ([(72, 58, 0), (84, 69, 2), (92, 76, 6), (99, 80, 22)], 18), ([(76, 72, 0), (85, 81, 3), (92, 88, 8), (98, 94, 19)], 18),
            ([(-14, 26, 0), (-32, 16, 2), (-62, 10, 6), (-105, 11, 17)], 18),
            ([(-96, 74, 0), (-114, 86, 2), (-130, 97, 8), (-141, 103, 31)], 27), ([(-112, 92, 0), (-124, 106, 1), (-134, 118, 5), (-142, 127, 21)], 23), ([(112, 80, 0), (126, 92, 2), (138, 102, 7), (147, 108, 26)], 25),
            ([(-70, 28, 0), (-98, 34, 0), (-120, 43, 3), (-134, 47, 25)], 27), ([(-84, 50, 0), (-106, 58, 1), (-125, 67, 5), (-138, 71, 28)], 29), ([(-104, 72, 0), (-120, 84, 1), (-130, 94, 4), (-137, 103, 20)], 26), ([(84, 50, 0), (106, 58, 1), (125, 68, 4), (136, 73, 22)], 27)],
    # mechón que cae sobre la frente, en píxeles: (puntos (x, y, z), ancho); se separa lo justo de la piel
    mechon=[([(-24, -158, 22), (-44, -150, 18), (-62, -133, 6), (-73, -108, -6), (-74, -84, -8), (-69, -58, -2), (-59, -33, 6)], 16), ([(66, -152, 12), (80, -140, 22), (91, -119, 32), (94, -96, 35), (91, -74, 31), (83, -50, 24)], 13)])

RASO = dict(frente=t_((0, 158), (30, 161), (60, 160), (73, 150), (95, 147), (180, 147)), lado=t_((0, 158), (30, 150), (60, 137), (81, 130), (94, 126), (106, 124), (125, 118), (180, 118)), atras=t_((0, 158), (36, 156), (64, 156), (89, 156), (105, 153), (120, 156), (137, 176), (146, 204), (160, 250), (180, 260)), borde=22, lados=[], otro=[], detras=None, nuca=None, puntas=[], mechon=[])   # corto a máquina: solo el casco


def radio(e, th, fi):
    f, l, a = curva(e["frente"], th), curva(e["lado"], th), curva(e["atras"], th); c, s = np.cos(R_(fi)), np.sin(R_(fi)); m = np.where(c > 0, f, a); return 1 / np.sqrt((c / m) ** 2 + (s / l) ** 2)


def punto(e, fi, th, sube=0.0):
    fi, th = np.asarray(fi, float), np.asarray(th, float); d = np.stack([np.sin(R_(th)) * np.sin(R_(fi)), -np.cos(R_(th)), np.sin(R_(th)) * np.cos(R_(fi))], -1); return CENTRO + d * (radio(e, th, fi) + sube)[..., None], d


def casco(e, cara, mat):
    """El volumen del pelo: la piel del cráneo, separada hasta la silueta del peinado, y pegada a la piel en el nacimiento."""
    Q, F = CR.cabeza(cara); o, q, f, N = RO.malla("Casco", Q, F, 1); d = RO.pintar(q, f, cara, N)["pelo"]; v = q - CENTRO; r = np.linalg.norm(v, axis=1); u = v / r[:, None]; th = np.degrees(np.arccos(np.clip(-u[:, 1], -1, 1))); fi = np.degrees(np.arctan2(u[:, 0], u[:, 2])); R = np.maximum(radio(e, th, fi), r + 3); ancho = e["borde"] * (1 + 2.6 * paso(th, 122, 146) * paso(np.abs(fi), 105, 140)); k = paso(d, 5, 5 + ancho) ** .8 * (1 - paso(q[:, 1], 46, 82) * paso(q[:, 2], -185, -205));   # en la nuca se afina poco a poco
    P = CENTRO + u * (r + 1.0 + (R - 1.0 - r) * k)[:, None]
    F = [c for c in f if min(d[i] for i in c) > 4.5]; us = np.unique(np.concatenate([np.array(c) for c in F])); ix = np.full(len(q), -1); ix[us] = np.arange(len(us)); bpy.data.objects.remove(o); o, *_ = RO.malla("Casco del pelo", P[us], [tuple(int(ix[i]) for i in c) for c in F], 1); o.data.materials.append(mat); w = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", w); w = CR.a_q(w.reshape(-1, 3)); x = w - CENTRO; RO.atributos(o, dict(px=w[:, 0], py=w[:, 1], fi=np.abs(np.degrees(np.arctan2(x[:, 0], x[:, 2]))), th=np.degrees(np.arccos(np.clip(-x[:, 1] / np.linalg.norm(x, axis=1), -1, 1))))); return o


def con_nuca(cara, e):
    """La cara con el borde del pelo de la nuca que pide el peinado."""
    if not e.get("nuca"): return cara
    p = cara["pelo"]; k = next(i for i, q in enumerate(p) if len(q) == 3 and q[0] is None and q[1] > 20 and q[2] < -170 or q[0] is not None and q[1] > 30); q = [(*v, -130 - 70 * math.sqrt(max(1 - (v[0] / 93) ** 2, 0))) if len(v) == 2 else v for v in e["nuca"]]; return dict(cara, pelo=[*p[:k], *q, (0, 130, -200.1), "fondo"], nuca_honda=True)


def mechones(e, mat, tinta, cara, semilla=5):
    piel = CR.arbol(*CR.cabeza(cara)); rr = random.Random(semilla); r = rr.uniform; M = K.Mechones(); n = 40; t = np.linspace(0, 1, n)
    def forma(an, raiz=.45, punta=.55, ex=1.35): return an / 2 * np.maximum((raiz + (1 - raiz) * paso(t, 0, .22)) * (1 - np.clip((t - punta) / (1 - punta), 0, 1) ** ex) ** .95, .02)
    for pts, an, sube, to in e["lados"] + e["otro"]:
        an *= 1.22; c = catmull(np.array(pts, float), n - 1); w = forma(an, .22); g = np.minimum(8.5, .42 * w + .2); P, N = punto(e, c[:, 0], c[:, 1])
        if c.shape[1] > 2: P = P + N * c[:, 2:]
        P = P + N * ((sube - 6) * paso(t, 0, .16) - 10 * (1 - paso(t, 0, .14)) + 5 * paso(t, .72, 1))[:, None]; M.pon(P, N, w, g, to, 14, np.clip(w / an * 3, .12, 1))
    for pts, an in e["puntas"]:
        c = catmull(np.array(pts, float), n - 1); w = forma(an, .12, .40, 1.15); P, N = punto(e, c[:, 0], c[:, 1], 0); M.pon(P + N * (c[:, 2] + 3 - 9 * (1 - paso(t, 0, .3)))[:, None], N, w, .5 * w + .2, r(.35, .6), 12, np.clip(w / an * 3, .12, 1))
    for pts, an in e["mechon"]:
        c = catmull(np.array(pts, float), n - 1); w = forma(an, .5, .45, 1.2); N = np.tile([-.35, -.1, .93], (n, 1)); c[:, 2] = np.maximum(c[:, 2], [(lambda h: h[2] if h else -99)(piel.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1)))[0]) + 4 + 4 * k for x, y, k in zip(c[:, 0], c[:, 1], np.sin(math.pi * t))]); M.pon(c, N, w, .5 * w + .2, .62, 14, np.clip(w / an * 3, .12, 1))
    o = M.hecho("Mechones", mat); T.linea(o, tinta, .0014, 1, "linea").thickness_vertex_group = .05; return o


def dibujo_detras(d, esc=3):
    """El dibujo de la masa de atrás en grises: 0 tinta, .3 sombra, .6 pelo y 1 brillo. Marco: x de -200 a 200, y de -270 a 170."""
    import acabado as AC; W, H = 400 * esc, 440 * esc; X, Y = np.meshgrid((np.arange(W) + .5) / esc - 200, 170 - (np.arange(H) + .5) / esc); t = np.full((H, W), .6)
    def pon(pts, w, v):   # pincelada con ancho propio en cada punto
        nonlocal t; q = catmull(np.array(pts, float), 60); w = w(np.linspace(0, 1, 61)); m = np.full((H, W), -9.0); x0, x1 = q[:, 0].min() - w.max() - 2, q[:, 0].max() + w.max() + 2; y0, y1 = q[:, 1].min() - w.max() - 2, q[:, 1].max() + w.max() + 2; s = (slice(*np.searchsorted(-Y[:, 0], (-y1, -y0))), slice(*np.searchsorted(X[0], (x0, x1)))); x, y = X[s], Y[s]; n = np.full(x.shape, -9.0)
        for a, b, wa, wb in zip(q[:-1], q[1:], w[:-1], w[1:]): e = b - a; k = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1); n = np.maximum(n, (wa + (wb - wa) * k) / 2 - np.hypot(x - a[0] - k * e[0], y - a[1] - k * e[1]))
        k = np.clip(n * esc * .7 + .5, 0, 1); t[s] = t[s] * (1 - k) + v * k
    q = catmull(np.array(d["corte"], float), 80); k = np.clip((Y - np.interp(X, q[:, 0], q[:, 1])) * esc * .7 + .5, 0, 1); t = t * (1 - k) + .3 * k
    for p, a in d["cunas"]: pon(p, lambda u, a=a: a * u ** .8, .3)
    for p, a in d["puntas_"]: pon(p, lambda u, a=a: a * paso(u, 0, .45) * (1 - u) ** .75 * 1.25, .6)
    for z in d["brillos"]:
        for k, (x, a, v, b) in enumerate(z):
            pon([(x, a), ((x + v) / 2 - 1.5, (a + b) / 2), (v, b)], lambda u: 7.5 * paso(u, -.1, .3) * (1 - u) ** .8, 1.0)
            if k: pon([z[k - 1][2:], ((z[k - 1][2] + x) / 2, (z[k - 1][3] + a) / 2), (x, a)], lambda u: 4.5 * u, 1.0)
    for p, a in d["lineas"]: pon(p, lambda u, a=a: a * np.sin(math.pi * np.clip(u, .02, .98)) ** .7, 0.0)
    return AC.imagen("Pelo por detrás", t[:, :].astype(float))


def material(color, mechon=True, detras=None):
    """Dos tonos casi planos, brillo en vetas a lo largo del mechón y hebras de tinta."""
    m = bpy.data.materials.new("Pelo" if mechon else "Pelo del casco"); g = G(arbol=m.node_tree); a = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
    if mechon: u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); s = g.por(a("tono"), 37)
    else: fi, th = g.m("ABSOLUTE", a("fi")), a("th"); k = g.rampa(fi, 125, 150); u, v, s = g.suma(g.por(g.resta(th, g.por(fi, .42)), g.por(g.resta(1, k), .11)), g.por(g.por(fi, k), .16)), g.suma(g.por(fi, .010), g.por(th, .008)), 0.0
    h = g.ruido(g.vec(g.suma(g.por(u, 6.0), s), g.por(v, .9), 0), 1); f = g.ruido(g.vec(g.suma(g.por(u, 16), s), g.por(v, 1.6), 5), 1); d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); q = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], q.inputs[0]); luz = g.rampa(g.suma(g.rgb(q.outputs[0])[0], g.por(g.resta(h, .5), .8)), .22, .34)
    c = g.mezcla(g.suma(.35, g.por(luz, .65)), T.tono(color, "Medio"), T.tono(color)); c = g.mezcla(g.por(g.rampa(f, .54, .62), .5), c, T.tono(color, "Medio")); c = g.mezcla(g.rampa(f, .34, .28), c, T.tono(color, "Sombra"))
    if mechon:
        ri = g.ruido(g.vec(g.por(u, 2.6), s, 7), 1); ce = g.suma(.40, g.por(g.resta(ri, .5), .55)); b = g.por(g.rampa(g.m("ABSOLUTE", g.resta(v, ce)), .22, .07), g.rampa(h, .42, .52)); c = g.mezcla(g.por(g.por(b, g.suma(.40, g.por(luz, .60))), .95), c, T.tono(color, "Claro")); bo = g.m("ABSOLUTE", g.resta(u, .5)); c = g.mezcla(g.por(g.rampa(bo, .30, .46), .6), c, T.tono(color, "Sombra")); c = g.mezcla(g.por(g.rampa(v, .10, .0), .7), c, T.tono(color, "Sombra"))
    if detras:   # la masa de atrás, plana, con su dibujo
        im = g.n("ShaderNodeTexImage"); im.image = detras; im.extension = "EXTEND"; g.con(g.vec(g.por(g.suma(a("px"), 200), 1 / 400), g.por(g.resta(170, a("py")), 1 / 440), 0), im.inputs[0]); t = g.rgb(im.outputs[0])[0]
        z = g.mezcla(g.rampa(t, .03, .27), T.tono(color, "Sombra"), T.tono(color, "Medio")); z = g.mezcla(g.rampa(t, .34, .56), z, T.tono(color)); z = g.mezcla(g.rampa(t, .66, .96), z, T.tono(color, "Claro")); c = g.mezcla(g.rampa(g.m("ABSOLUTE", a("fi")), 100, 112), c, z)
    T._sale(g, c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def construir(peinado, cara, color="Pelo negro", tinta="Tinta negra"):
    ca = casco(peinado, cara, material(color, False, dibujo_detras(peinado["detras"]) if peinado["detras"] else None)); T.linea(ca, tinta, .0012, 1); os_ = [ca]
    if peinado["lados"]: os_.append(mechones(peinado, material(color), tinta, cara))
    for o in os_: o.visible_shadow = False
    return os_
