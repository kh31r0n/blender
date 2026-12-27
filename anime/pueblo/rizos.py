"""Pelo corto y rizado, y mechones sueltos de la barba: el casco de personajes/cabello.py con rizos que rompen el contorno desde cualquier lado.

Un peinado es un diccionario como RIZADO: las siluetas de frente, de lado y por detrás (radio por ángulo desde la coronilla), el flequillo en píxeles de la cara y las hileras de rizos.
"""
import math, random
import cuerpo_robusto   # rutas y cuello ancho
import numpy as np
from mathutils import Vector
import bpy
import cabello as CB, craneo as CR, rostro as RO, tema_anime as T
import cabeza as K
from craneo import t_
from cabeza import catmull, curva, paso
from tema_anime import G

RIZADO = dict(
    frente=t_((0, 153), (8, 154), (23, 155), (36, 165), (51, 176), (61, 184), (69, 188), (77, 186), (87, 176), (95, 165), (180, 165)), lado=t_((0, 154), (15, 153), (30, 157), (41, 163), (51, 162), (61, 164), (71, 164), (79, 159), (90, 155), (99, 157), (108, 157), (116, 150), (126, 138), (180, 132)),
    atras=t_((0, 155), (11, 155), (32, 151), (50, 156), (65, 165), (76, 167), (90, 170), (100, 176), (110, 175), (116, 179), (125, 181), (134, 190), (141, 200), (149, 214), (180, 225)), borde=24, detras=None, nuca=None, otro=[], puntas=[], mechon=[],
    # flequillo: (puntos (x, y) en la cara, ancho)
    flequillo=[([(-112, -112), (-111, -90), (-103, -70), (-83, -53)], 27), ([(-80, -122), (-75, -98), (-65, -78), (-44, -67)], 30), ([(-42, -124), (-40, -100), (-32, -80), (-13, -60)], 28), ([(-26, -122), (-24, -104), (-17, -87), (-2, -75)], 19), ([(28, -124), (29, -102), (24, -82), (7, -68)], 27), ([(44, -120), (41, -102), (42, -88), (52, -77)], 18), ([(76, -122), (74, -98), (68, -76), (50, -62)], 29), ([(106, -112), (105, -90), (98, -68), (79, -50)], 27), ([(-10, -128), (-9, -119), (-6, -111), (1, -102)], 17), ([(13, -128), (12, -119), (8, -111), (2, -103)], 15)],
    # rizos del contorno: hileras (th, separación, desfase); cada uno arranca pegado y se levanta con la punta vuelta
    hileras=[(6, 170, 40), (27, 74, 15), (47, 47, 0), (67, 41, 22), (86, 40, 2), (104, 34, 20), (120, 32, 4)], lados=[(84, 63), (91, 83), (96, 97), (108, 90)], largo=(20, 28), ancho=(23, 32), alza=(17, 30), semilla=11,
    # puntas de la nuca: (x, y) de la punta, fondo y ancho
    nuca_=[(-92, 100, -188, 30), (-78, 118, -206, 34), (-55, 112, -220, 26), (-40, 131, -230, 36), (-17, 122, -236, 27), (3, 139, -238, 36), (24, 120, -235, 26), (44, 131, -229, 35), (62, 110, -217, 27), (80, 119, -204, 34), (93, 99, -187, 28)])
# Más corto y pegado, sin flequillo sobre las cejas
CORTO = dict(RIZADO, frente=t_((0, 150), (23, 152), (36, 158), (51, 166), (61, 170), (69, 171), (77, 166), (87, 158), (95, 152), (180, 152)), borde=20, alza=(6, 13), ancho=(14, 20), semilla=23,
    flequillo=[([(x, -134), (x + d * .10, -118), (x + d * .45, y - 9), (x + d, y)], an) for x, y, d, an in ((-104, -80, 10, 24), (-88, -92, 15, 22), (-66, -86, 18, 26), (-46, -99, 14, 20), (-26, -89, 17, 25), (-4, -96, 9, 20), (22, -87, -14, 26), (40, -98, -12, 20), (62, -88, -17, 26), (84, -95, -13, 21), (104, -80, -10, 24))])
# El mismo corte con las puntas levantadas, que rompen el contorno
REVUELTO = dict(CORTO, alza=(20, 33), largo=(27, 36), ancho=(22, 30), caida=.68, vuelta=2.0)
PEINADOS = {"rizado": RIZADO, "corto": CORTO, "revuelto": REVUELTO, "calvo": None}


def _forma(t, an, raiz=.35, punta=.35, ex=1.2): return an / 2 * np.maximum((raiz + (1 - raiz) * paso(t, 0, .22)) * (1 - np.clip((t - punta) / (1 - punta), 0, 1) ** ex) ** .95, .02)


def mechones(e, cara, mat, tinta, casco):
    """Flequillo, rizos del contorno y puntas de la nuca, en una sola malla."""
    piel = CR.arbol(*CR.cabeza(cara)); P = np.empty(len(casco.data.vertices) * 3); casco.data.vertices.foreach_get("co", P); pelo = CR.arbol(CR.a_q(P.reshape(-1, 3)), [tuple(f.vertices) for f in casco.data.polygons]); rr = random.Random(e["semilla"]); r = rr.uniform; M = K.Mechones(); n = 34; t = np.linspace(0, 1, n)
    guia = []   # dirección del pelo de debajo: con ella la línea solo se marca en el contorno
    def pon(C, N, w, g, sec=12, an=1.0): M.pon(C, N, w, g, r(.35, .6), sec, np.clip(w / an * 3, .12, 1)); guia.append(np.repeat(np.asarray(N, float) / np.linalg.norm(N, axis=1, keepdims=True), sec, 0))
    toca = lambda b, x, y: (lambda h: h.z if h else -99.0)(b.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1)))[0])
    for pts, an in e["flequillo"]:
        c = catmull(np.array(pts, float), n - 1); z = np.array([max(toca(pelo, x, y), toca(piel, x, y)) for x, y in c]); s = np.array([toca(piel, x, y) for x, y in c]); a = np.maximum(z[0] - 13 * (1 - paso(t, 0, .30)) + 1.0 - 12 * t ** 1.5, s + 4 + 5 * np.sin(math.pi * t)); w = _forma(t, an, .8, .22, 1.05); pon(np.c_[c, a], np.tile([0, -.15, 1.0], (n, 1)), w, .30 * w + .2, 12, an)
    sitios = [(des + k * paso_f + r(-6, 6), th + r(-4, 4), False) for th, paso_f, des in e["hileras"] for k in range(int(360 / paso_f))] + [(q * f + r(-3, 3), h + r(-3, 3), True) for f, h in e["lados"] for q in (1, -1)]
    for fi, th, fijo in sitios:
        fi = (fi + 180) % 360 - 180
        if not fijo and (abs(fi) < 66 and th > 54 or 66 <= abs(fi) < 116 and th > 60): continue   # ahí están la cara y las orejas; los de los lados van uno a uno
        s = rr.choice((-1, 1)) if abs(fi) > 25 else np.sign(fi) or 1; la = r(*e["largo"]); an = r(*e["ancho"]); al = r(*e["alza"]) * (.75 if th < 25 else 1); ab = 1 / max(math.sin(math.radians(th + la * .5)), .35)
        fis = fi + s * ab * la * np.array([-.35, -.12, .28, .62]); ths = th + la * np.array([-.35, .22, .58, e.get("caida", .52)]); c = catmull(np.stack([fis, ths], 1), n - 1); Q, N = CB.punto(e, c[:, 0], c[:, 1]); b = np.array([pelo.find_nearest(Vector(q))[0] for q in Q]); w = _forma(t, an, .2, .34, 1.15); h = -7 * (1 - paso(t, 0, .35)) + 3 * paso(t, .1, .4) + al * np.clip((t - .42) / .58, 0, 1) ** e.get("vuelta", 1.5); pon(b + N * h[:, None], N, w, .42 * w + .2, 12, an)
    detras = lambda x, y: (lambda h: h.z if h else -200.0)(pelo.ray_cast(Vector((x, y, -500)), Vector((0, 0, 1)))[0])
    for x, y, z, an in e["nuca_"]:   # caen sobre el cuello y tapan su unión con la cabeza
        x1 = x * .97; c = catmull(np.array([(x1, y - 74, detras(x1, y - 74) + 9), (x * 1.01, y - 46, min(detras(x * 1.01, y - 46), z - 8) - 2), (x * 1.02, y - 20, z - 15), (x + (-4 if x > 0 else 4), y, z - 6)]), n - 1); N = np.tile([x / 95, .1, -1.1], (n, 1)); w = _forma(t, an, .55, .34, 1.1); pon(c, N, w, .36 * w + .2, 12, an)
    o = M.hecho("Rizos", mat); o.data.attributes.new("guia", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (np.concatenate(guia) * [1, -1, -1])[:, [0, 2, 1]].astype(np.float32).ravel()); T.linea(o, tinta, .0014, 1, "linea").thickness_vertex_group = .05; i = next(k for k, m in enumerate(o.data.materials) if m.name.startswith("Línea")); o.data.materials[i] = linea_rizos(tinta, mat["gama"]); return o


def linea_rizos(tinta, color):
    """Tinta en el contorno del peinado; donde el rizo se ve de frente, casi del color del pelo."""
    m = bpy.data.materials.new("Línea de rizos"); g = G(arbol=m.node_tree); vt = g.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"); g.con(g.n("ShaderNodeAttribute", attribute_name="guia").outputs["Vector"], vt.inputs[0]); f = g.vm("DOT_PRODUCT", vt.outputs[0], g.n("ShaderNodeNewGeometry").outputs["Incoming"]); f = g.m("ABSOLUTE", f)
    T._sale(g, g.mezcla(g.rampa(f, .42, .72), T.tono(tinta, "Sombra"), T.tono(color, "Medio"))); m.use_backface_culling = m.use_backface_culling_shadow = m.use_backface_culling_lightprobe_volume = True; m["gama"] = tinta; return m


def mechones_barba(cara, mat, tinta, semilla=4):
    """Puntas cortas por el borde de la barba: el contorno se ve de pelo y no de piel."""
    b = CR.arbol(*CR.cabeza(cara)); e_ = dict(dict(largo=(9, 15), ancho=(5, 8), paso=(5.5, 9), abre=.38), **cara.get("puntas_barba", {})); rr = random.Random(semilla); r = rr.uniform; M = K.Mechones(); n = 14; t = np.linspace(0, 1, n); y, x, z = RO.borde(b, cara); L = np.r_[0, np.cumsum(np.sqrt(np.diff(x) ** 2 + np.diff(y) ** 2 + np.diff(z) ** 2))]
    for s in (1, -1):
        d = 26.0
        while d < L[-1] - 2:
            i = float(np.interp(d, L, np.arange(len(L)))); k = int(i); q = np.array([np.interp(d, L, v) for v in (x, y, z)]); a = np.array([x[min(k + 3, len(x) - 1)] - x[k - 3], y[min(k + 3, len(x) - 1)] - y[k - 3], z[min(k + 3, len(x) - 1)] - z[k - 3]]); a /= np.linalg.norm(a) + 1e-9; h = b.find_nearest(Vector(q)); N = np.array(h[1]); N *= np.sign((N * [1, .4, 0]).sum() or 1); ba = np.array([.25, 1, .1]); dirc = .75 * a + .55 * ba + e_["abre"] * N; dirc /= np.linalg.norm(dirc); la = r(*e_["largo"]); w0 = r(*e_["ancho"])
            C = np.array(h[0]) - dirc * 5 - N * 1.5 + dirc * (la * t)[:, None] + N * (2.6 * np.sin(math.pi * t * .8))[:, None]; w = _forma(t, w0, .5, .25, 1.1); e = np.array([s, 1, 1]); M.pon(C * e, np.tile(N * e, (n, 1)), w, .5 * w + .1, r(.3, .6), 8, np.clip(w / w0 * 3, .12, 1)); d += r(*e_["paso"])
    for x0 in np.linspace(-1, 1, e_.get("menton", 0)) if e_.get("menton") else ():   # la punta de la barba, por delante
        x1 = 54 * x0 + r(-2, 2); q = b.ray_cast(Vector((x1, 192 + 14 * (1 - x0 * x0) + r(-2, 2), 400)), Vector((0, 0, -1)))[0]; la = r(22, 30) + 12 * (1 - abs(x0)); q = q or b.find_nearest(Vector((x1, 190, 20)))[0]; w0 = r(14, 19); C = np.array(q)[None] + np.outer(t, [-.22 * x1 * la / 50, la, -7]) + np.outer(-9 + 3 * t, [0, 0, 1.0]); w = _forma(t, w0, .7, .35, 1.1); M.pon(C, np.tile([x1 / 90, .1, 1.0], (n, 1)), w, .30 * w + .1, r(.3, .6), 8, np.clip(w / w0 * 3, .12, 1))
    o = M.hecho("Puntas de la barba", mat); T.linea(o, tinta, .0010, 1, "linea").thickness_vertex_group = .05; return o


def brillos(e, casco, mat, semilla=3):
    """Rayitas claras en grupos, como en la hoja: (fi, th) del centro de cada grupo."""
    P = np.empty(len(casco.data.vertices) * 3); casco.data.vertices.foreach_get("co", P); b = CR.arbol(CR.a_q(P.reshape(-1, 3)), [tuple(f.vertices) for f in casco.data.polygons]); rr = random.Random(semilla); r = rr.uniform; M = K.Mechones(); n = 14; t = np.linspace(0, 1, n)
    for fi, th, m in ((-52, 60, 4), (-26, 50, 3), (36, 57, 4), (62, 54, 3), (105, 52, 4), (-108, 52, 4), (140, 55, 4), (-142, 54, 5), (172, 50, 4), (-86, 40, 3), (84, 38, 3)):
        for k in range(m):
            f0, t0 = fi + (k - m / 2) * 6.5 + r(-1, 1), th + r(-3, 3); c = np.stack([f0 - 3.5 * t + 3 * t * t, t0 + r(8, 13) * t], 1); Q, N = CB.punto(e, c[:, 0], c[:, 1]); q = np.array([b.find_nearest(Vector(v))[0] for v in Q]); w = r(2.4, 4.2) / 2 * np.sin(math.pi * np.clip(t, .04, .96)) ** .7; M.pon(q + N * 1.0, N, w, .25 * w + .1, .5, 6)
    o = M.hecho("Brillos del pelo", mat); return o


def material(color, mechon=True):
    """Masa casi plana de dos tonos, más oscura hacia abajo y hacia las raíces, como en la hoja."""
    m = bpy.data.materials.new("Rizos" if mechon else "Pelo del casco"); g = G(arbol=m.node_tree); d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); q = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], q.inputs[0]); x, y, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); h = g.ruido(g.vec(g.por(g.suma(x, y), 210), g.por(z, 38), 0), 1)
    alt = g.por(g.resta(CR.CARA_Z, z), 1 / CR.U); luz = g.rampa(g.suma(g.rgb(q.outputs[0])[0], g.por(g.resta(h, .5), .5)), .16, .26); baja = g.rampa(g.suma(alt, g.por(g.resta(h, .5), 70)), -30, 6); luz = g.suma(.45, g.por(luz, .55)); c = g.mezcla(g.por(luz, g.resta(1, g.por(baja, .45))), T.tono(color, "Medio"), T.tono(color)); c = g.mezcla(g.por(baja, g.por(g.resta(1, luz), .5)), c, T.tono(color, "Sombra"))
    if mechon: u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(u, .5)), .30, .48), .55), c, T.tono(color, "Sombra"))
    T._sale(g, c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def construir(peinado, cara, color, tinta, barba=None):
    ca = CB.casco(peinado, cara, material(color, False)); T.linea(ca, tinta, .0014, 1); os_ = [ca, mechones(peinado, cara, material(color), tinta, ca), brillos(peinado, ca, T.plano("Brillo del pelo", color, "Claro"))]
    for o in os_: o.visible_shadow = False
    return os_
