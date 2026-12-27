"""Cara de los personajes: contornos, rasgos a tinta, barba y expresiones, en píxeles de la cara (ver craneo.py).

Una cara es un diccionario como ANTAGONISTA. Para otro personaje se copia y se cambia lo que haga falta: variante(ANTAGONISTA, ancho=…, cejas=…).
Los controles son las propiedades del hueso «cabeza», con los mismos nombres que en la cara de Jesús (anime/cabeza.py) y dos más: «media_sonrisa» y «entrecejo».
"""
import math
import bpy
import numpy as np
from mathutils import Vector
import craneo as CR
import cabeza as K, colores, tema_anime as T, acabado as A, orejas as OR
from craneo import t_, U, CARA_Z
from cabeza import curva, paso, campana, catmull, trazo
from tema_anime import G

CZ, RA = -110.0, 110.0   # eje y radio del desarrollo de la cabeza: el ángulo alrededor de la vertical, en píxeles
giro = lambda x, z: np.arctan2(x, np.asarray(z) - CZ) * RA

ANTAGONISTA = dict(
    # --- contornos (craneo.py)
    alto=t_((-215, -219), (-208, -213), (-118, -112), (-30, -24), (0, 0), (66, 67), (88, 89), (115, 117), (146, 145), (182, 197), (230, 248)),
    fondo=t_((-300, -302), (-264, -268), (-200, -236), (-140, -190), (-100, -134), (-50, -66), (0, -3), (20, 22), (43, 48), (60, 66)),
    oreja=dict(ancho=144.8, fondo=45),   # hasta dónde sale vista de frente y cuánto va hacia atrás (orejas.py)
    ancho=t_((-170, 95.5), (-155, 107), (-140, 115), (-125, 121), (-110, 124.5), (-80, 126.5), (-50, 125.5), (-35, 123), (-15, 119), (10, 114.5), (40, 109), (67, 104), (93, 100), (117, 94), (130, 87), (148, 73), (171, 56), (188, 37)),
    perfil=t_((-150, 4), (-104, 21), (-63, 26), (-23, 31), (-2, 19), (27, 33), (50, 43.5), (67, 49), (77, 44), (89, 20), (100, 18), (110, 17.5), (117, 13.5), (125, 13), (136, 5), (150, 7), (176, 6), (190, -2)),
    alcance=t_((-150, 90), (-60, 80), (-20, 34), (0, 20), (40, 18), (70, 20), (90, 26), (117, 40), (150, 44), (190, 40)),
    quijada=t_((75, -136), (117, -128), (130, -120), (148, -98), (171, -70), (188, -40)),
    # --- ojos: párpados, grosor de pestañas, línea al cerrar y arco al sonreír, por x; centro y radios del iris
    ojo=dict(sup=t_((29.5, 4.8), (34, .6), (40, -3.4), (48, -6.0), (58, -7.2), (72, -7.0), (83, -5.4), (89, -3.4)), inf=t_((29.5, 5.2), (35, 7.4), (42, 9.0), (54, 10.6), (67, 9.0), (77, 5.0), (84, .6), (89, -3.0)), pestana=t_((29.5, 1.8), (37, 3.8), (48, 5.0), (62, 5.4), (76, 5.6), (89, 3.8)),
             cierre=t_((29.5, 5.0), (43, 8.6), (57, 9.4), (74, 5.4), (89, -2.6)), arco=t_((29.5, 5), (43, -2.6), (57, -5.2), (74, -4), (89, -1.4)), iris=(56.4, 0.4, 11.6, 11.8), pliegue=[(50, -13.2), (64, -14.6), (80, -13.4), (93, -9.6)]),
    ceja=(t_((13, -9.5), (15, -12.6), (20, -14.6), (37, -20), (52, -25.6), (65, -30.2), (76, -33.2), (85, -33.8), (94, -31.2), (102, -26.4)), t_((13, -8.6), (15, -6.2), (20, -5.6), (37, -10.2), (52, -14.8), (67, -18.8), (78, -22), (86, -24.8), (94, -26.8), (102, -26.2))),
    boca=dict(y=117.6, medio=49.5, cae=3.2), quijada_y=(119, 131),
    # --- tinta: (nombre, material, puntos, grosor, forma, lados[, «ceño»])   lados: 2 los dos, 1 izquierda del personaje, -1 derecha, 0 central
    trazos=(("Narina", "pliegue", [(20.4, 78.4), (17, 80.6), (12, 83.4), (7.4, 87), (2.6, 90)], 2.2, "cae", 2), ("Entrecejo", "medio", [(5.8, -18), (7.4, -25), (13, -35), (20.4, -45)], 1.25, "fino", 1, "ceño"), ("Entrecejo", "medio", [(6.2, -17), (8.4, -25), (14, -34), (22, -44)], 1.25, "fino", -1, "ceño"),
            ("Bolsa", "medio", [(25, 9), (31, 13.2), (38, 17.6), (45, 22)], 1.25, "cae", 2), ("Frente", "suave", [(84, -63), (85.4, -53), (84.4, -44)], 1.3, "fino", 2)),
    # línea del pómulo, de perfil (z, y): una marca corta en diagonal
    mejilla=[(-84, 29), (-75, 43), (-65, 56), (-56, 68)],
    # --- sombras pintadas: (clase, puntos de frente, lados). Clase: 1 sombra, 0.5 media sombra, 3 media sombra que solo se ve de frente. Los contornos se redondean
    sombras=((3, [(8, -4), (17, -5), (25, -4), (21, 5), (18.4, 16), (19.6, 28), (25, 42), (28, 56), (27, 67), (21, 77), (13, 78), (7.6, 74), (7.2, 48), (7.2, 20)], -1), (3, [(9, -5), (20, -6), (25, -4), (18, 4), (14, 14), (12.4, 28), (13.4, 44), (15, 60), (12, 66), (9.6, 54), (8.6, 36), (8.4, 16)], 1), (.5, [(12, -7), (24, -13), (40, -17), (54, -20), (70, -21), (92, -17), (80, -13), (62, -11), (46, -7), (35, 0), (29, 6), (22, 5)], 2),
             (1, [(-19.4, 134), (0, 133.4), (19.4, 134), (15.4, 140.4), (9, 144.4), (0, 145.4), (-9, 144.4), (-15.4, 140.4)], 0), (1, [(-20.4, 78.6), (-9, 85.4), (0, 88.4), (9, 85.4), (20.4, 78.6), (15.6, 88), (9, 93.4), (0, 96.6), (-9, 93.4), (-15.6, 88)], 0),
             (3, [(None, 40, -118), (101, 54), (97, 68), (94, 82), (92, 96), (91, 108), (None, 98, -124), (None, 70, -124)], 2),
             (.5, [(74, -112), (83, -110), (91, -92), (91, -72), (86, -56), (85, -76), (80, -96)], 1), (.5, [(64, -110), (50, -109), (54, -86), (50, -50), (56, -62), (66, -88)], -1)),
    # --- sin pelo se ve la sien; sin barba, la mandíbula sale más corta y con su línea
    rapado=dict(sien=[(98.5, -89), (100.4, -76), (102.4, -60), (105, -42), (99, -54), (96.6, -68)]),
    afeitado=dict(ancho=t_((-170, 95.5), (-155, 107), (-140, 115), (-125, 121), (-110, 124.5), (-80, 126.5), (-50, 125.5), (-35, 123), (-15, 119), (10, 114.5), (40, 109), (67, 104), (93, 98.5), (107, 94), (119.4, 88), (136, 71.4), (154, 53), (169, 39), (182, 26.6)), alto=t_((-215, -213), (-208, -207), (-118, -112), (-30, -24), (0, 0), (66, 67), (88, 89), (115, 117), (146, 144), (182, 190), (230, 240)), quijada=t_((75, -133), (107, -127), (119, -118), (136, -99), (154, -78), (169, -62), (182, -46)), boca=dict(y=119, medio=41, cae=1.2)),
    claros=((.9, [(-3.4, 12), (1.4, 12), (3.8, 40), (4.6, 62), (1.2, 73), (-3.4, 64), (-4.2, 40)], 0), (.5, [(38, 24), (60, 20), (78, 24), (72, 42), (56, 50), (44, 40)], 2), (.4, [(-34, -92), (0, -86), (40, -90), (44, -70), (0, -58), (-38, -68)], 0)),
    # --- zonas con pelo, lado izquierdo y en espejo: puntos de frente (x, y) o en el espacio (x, y, z)
    barba=[(0, 143.5), (6.5, 157), (18, 167), (30, 166), (43, 160), (52, 152), (59.5, 142), (62, 128), (60.5, 114.5), (55, 107.5), (37, 105), (15, 105), (0, 107), (0, 97.5), (6, 99), (20, 96), (37, 95), (55, 98.4), (65.5, 106), (68, 120), (67.4, 137), (74, 132), (83, 121), (90, 108), (None, 97, -100), (None, 80, -106), (None, 58, -109), (None, 40, -109), (None, 20, -107), (None, 6, -103), (None, 6, -138), (None, 74, -139), (102, 100, -152), (96, 130, -168), (60, 236, -120), (0, 236, -60)],
    pelo=[(0, -97.5), (12, -103.5), (30, -107), (55, -109), (78, -109), (96, -106), (107, -100), (111, -88), (112, -76), (None, -62, -62), (None, -48, -74), (None, -36, -85), (None, -22, -93), (None, 2, -98), (None, 26, -105), (None, 45, -109), (None, 45, -135), (None, 20, -139), (None, -24, -146), (None, -30, -164), (None, -10, -172), (None, 20, -176), (84, 38, -168), (75, 50, -176), (62, 60, -185), (44, 67, -192), (22, 72, -198), (0, 74, -202), (0, 74, -202.1), "fondo"])


def variante(cara, **cambios): return {**cara, **cambios}
def rapar(c): return variante(c, pelo=None, sombras=c["sombras"][:-2], trazos=tuple(q for q in c["trazos"] if q[0] != "Frente"), sien=c["rapado"]["sien"])   # las dos últimas sombras son las que echa el pelo en la frente
def afeitar(c): return variante(c, barba=None, **c["afeitado"])


# Otra cara con el mismo cráneo: cejas rectas y sin ceño, mandíbula algo más estrecha y nariz más corta
SERENO = variante(ANTAGONISTA, ancho=t_((-60, 112), (20, 110), (75, 103), (117, 91), (130, 83), (148, 68), (171, 50), (188, 32)), perfil=t_((-150, 4), (-104, 20), (-63, 24), (-23, 27), (-2, 18), (27, 29), (50, 38), (67, 43), (77, 38), (89, 20), (100, 18), (110, 17.5), (117, 13.5), (125, 13), (136, 5), (150, 6), (176, 4), (190, -5)),
                  ceja=(t_((13, -21), (15, -24.6), (20, -26.4), (37, -29), (52, -31.6), (65, -33.6), (76, -34.4), (85, -33.4), (94, -29.6), (102, -24)), t_((13, -20), (15, -17.4), (20, -17), (37, -19.4), (52, -21.8), (67, -23.6), (78, -24.6), (86, -25), (94, -25), (102, -23.6))),
                  ojo=dict(ANTAGONISTA["ojo"], sup=t_((29.5, 4.8), (34, -.6), (40, -5.2), (48, -8.4), (58, -9.6), (72, -8.8), (83, -5.8), (89, -2.4)), pliegue=[(38, -14), (52, -18.2), (68, -18), (88, -10)]), trazos=tuple(q for q in ANTAGONISTA["trazos"] if q[0] != "Entrecejo"), sombras=ANTAGONISTA["sombras"][:-2],   # sin las que echa el pelo en la frente
                   boca=dict(y=117.6, medio=46, cae=4.6))


# ---- zonas pintadas en la malla ----------------------------------------------------------------------------------
class Lienzo:
    """Convierte puntos de frente en puntos del desarrollo de una superficie (giro, y) y mide distancias a polígonos."""
    def __init__(s, Q, F): s.b = CR.arbol(Q, F); s.a = giro(Q[:, 0], Q[:, 2]); s.y = Q[:, 1]
    def pt(s, p):
        if len(p) == 3:   # (None, y, z): sobre el lado de la cabeza, a esa profundidad
            x = p[0] if p[0] is not None else (lambda h: h.x if h else 100.0)(s.b.ray_cast(Vector((300, p[1], p[2])), Vector((-1, 0, 0)))[0]); return float(giro(x, p[2])), p[1]
        h = s.b.ray_cast(Vector((p[0], p[1], 400)), Vector((0, 0, -1)))[0]; return float(giro(p[0], h.z if h else -40.0)), p[1]
    def campo(s, pts, lado=0, redondo=False):
        """Distancia con signo (+ dentro). lado: 2 los dos en espejo, 1 y -1 uno solo, 0 tal cual."""
        if redondo: q = [s.pt(p) for p in pts]; n = len(q); P = np.array([(a, y, 0) for a, y in catmull(q[-2:] + q + q[:3], t=(2 + np.arange(n * 6) / 6) / (n + 4))]); return K.campo(P, np.abs(s.a) if lado == 2 else s.a * (lado or 1), s.y)[0]
        P = []
        for p in pts:
            if isinstance(p, str): P += [(math.pi * RA + 20, 114), (math.pi * RA + 20, -300), (0, -300)]
            else: P.append(s.pt(p))
        P = ([(-30, P[0][1])] + P + [(-30, P[-1][1])]) if lado == 2 and abs(P[0][0]) < 2 else P; P = np.array([(a, y, 0) for a, y in P]); S = np.abs(s.a) if lado == 2 else s.a * (lado or 1); return K.campo(P, S, s.y)[0]


def pintar(Q, F, c, N):
    """Campos de la piel por vértice: sombra, media sombra, barba y pelo (píxeles, + dentro) y claro (0 a 1)."""
    L = Lienzo(Q, F); de = Q[:, 2] > -150; so, me, fr = (np.full(len(Q), -30.0) for _ in "abc"); cl = np.zeros(len(Q))
    for k, p, la in c["sombras"]: d = np.where(de, np.clip(L.campo(p, la, True), -30, 30), -30); so, me, fr = (np.maximum(so, d) if k == 1 else so, np.maximum(me, d) if k in (.5, 3) else me, np.maximum(fr, d) if k == 3 else fr)
    if c.get("sien"): me = np.maximum(me, L.campo(c["sien"], 2, True))
    for k, p, la in c["claros"]: cl = np.maximum(cl, k * paso(L.campo(p, la, True), -7, 9) * de)
    vacio = np.full(len(Q), -99.0); ba = L.campo(c["barba"], 2) if c.get("barba") else vacio; pe = L.campo(c["pelo"], 2) if c.get("pelo") else vacio
    ba = np.where(Q[:, 1] > 120, np.minimum(ba, 9 - 22 * paso(N[:, 1], .80, .97) * paso(Q[:, 2], -32, -56)), ba); y, _, z = borde(L.b, c); d = np.interp(Q[:, 1], y, z) - Q[:, 2]; ba = np.where((Q[:, 1] > 72) & (Q[:, 1] <= y[-1]), np.minimum(ba, 3.5 - d), ba); d = np.where(Q[:, 1] > y[-1], 30 * paso(N[:, 1], .6, .9) - 15, d); d = np.minimum(np.minimum(d, bajo_oreja(Q)), 30 - 60 * (N[:, 2] > .75)); so = np.maximum(so, np.where(ba < 0, np.clip(d, -30, 30), -30)); return dict(sombra=so, media=me, frontal=fr, claro=cl, barba=ba, pelo=pe, giro=L.a, alto=Q[:, 1])


# ---- mallas ----------------------------------------------------------------------------------------------------------
def malla(nombre, Q, F, niveles=2):
    """Objeto ya subdividido, en metros, y sus puntos en píxeles."""
    me = bpy.data.meshes.new(nombre); me.from_pydata(CR.mundo(Q).tolist(), [], F); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("s", "SUBSURF"); m.levels = niveles; dg = bpy.context.evaluated_depsgraph_get(); n = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = n; bpy.data.meshes.remove(me); n.name = nombre; n.polygons.foreach_set("use_smooth", [True] * len(n.polygons)); P = np.empty(len(n.vertices) * 3); n.vertices.foreach_get("co", P); N = np.empty(len(P)); n.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); return o, CR.a_q(P.reshape(-1, 3)), [tuple(p.vertices) for p in n.polygons], np.stack([N[:, 0], -N[:, 2], -N[:, 1]], 1)


def atributos(o, d):
    for n, a in d.items(): o.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32))


def quijada(Q, baja, c):
    """Baja la mandíbula: lo que queda por debajo de la boca, menos cuanto más atrás."""
    Q = np.array(Q, float); w = paso(Q[..., 1], *c["quijada_y"]) * paso(Q[..., 2], -140, -60); Q[..., 1] += baja * w; Q[..., 2] -= .30 * baja * w; return Q


# ---- materiales --------------------------------------------------------------------------------------------------------
def piel(nombre, color, barba="Barba negra", pelo="Pelo negro", campos=True, honda=False):
    """Piel a tinta: tono claro liso, sombras pintadas de borde limpio, y la barba y la raíz del pelo con el borde roto en hebras."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]; so = g.rampa(at("sombra"), -.7, .7); me = g.rampa(at("media"), -.9, .9); fr = g.rampa(at("frontal"), -3.5, -1.2); vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); ve = g.rampa(g.m("DIVIDE", g.vm("DOT_PRODUCT", vt.outputs[0], (0, -1, 0)), g.vm("LENGTH", vt.outputs[0])), .93, .985); me = g.por(me, g.resta(1, g.por(fr, g.resta(1, ve)))); viva = A.luz_viva(g, .34); base = g.suma(g.suma(.70, viva), g.por(at("claro"), .20)); t = g.resta(base, g.m("MAXIMUM", g.por(so, .37), g.por(me, .17))); c = A.rampa(g, t, color, (.08, .36, .66, .97))
    if campos:
        a, y = at("giro"), at("alto"); h = g.ruido(g.vec(g.por(a, .75), g.por(y, .07), 0), 1); f = g.ruido(g.vec(g.por(a, 1.5), g.por(y, .11), 5), 1)
        b = g.suma(at("barba"), g.por(g.resta(h, .5), 10)); cb = g.mezcla(g.rampa(f, .44, .62), T.tono(barba, "Medio"), T.tono(barba, "Sol")); cb = g.mezcla(g.rampa(h, .46, .34), cb, T.tono(barba, "Sombra")); cb = g.mezcla(g.por(g.rampa(at("barba"), 5, 0), .5), cb, T.tono(barba, "Medio")); c = g.mezcla(g.por(g.rampa(b, -4.2, -1.2), .34), c, T.tono(barba, "Sol")); c = g.mezcla(g.rampa(b, -1.4, .4), c, cb)
        q = g.suma(at("pelo"), g.por(g.resta(g.ruido(g.vec(g.por(a, .42), g.por(y, .05), 9), 1), .5), g.suma(16, g.por(g.rampa(y, 40, 60), -11)) if honda else 16)); c = g.mezcla(g.rampa(q, -.8, .8), c, g.mezcla(g.por(g.rampa(h, .40, .62), g.resta(1, g.rampa(y, 20, 34)) if honda else 1), T.tono(pelo, "Medio"), T.tono(pelo)))
    T._sale(g, c); m["gama"] = f"{color}, {barba}, {pelo}"; m.diffuse_color = T.lin_de(color); return m


def tinta_frente(tinta):
    """Tinta que solo se ve de frente y se borra al girar la cabeza."""
    m = bpy.data.materials.new("Tinta de frente"); g = G(arbol=m.node_tree); vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); T._sale(g, T.tono(tinta, "Sombra")); sa = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); de = sa.inputs[0].links[0].from_socket; mx = g.n("ShaderNodeMixShader"); g.con(g.rampa(g.m("DIVIDE", g.vm("DOT_PRODUCT", vt.outputs[0], (0, -1, 0)), g.vm("LENGTH", vt.outputs[0])), .9915, .9940), mx.inputs[0]); g.con(g.n("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1]); g.con(de, mx.inputs[2]); g.con(mx.outputs[0], sa.inputs[0]); m["gama"] = tinta; return m


def material_ojo(lado, c, iris):
    """Blanco con la sombra del párpado e iris claro de borde oscuro. Sigue a «mirada_x» y «mirada_y» (-1 a 1)."""
    m = bpy.data.materials.new(f"Ojo {'L' if lado > 0 else 'R'}"); g = G(arbol=m.node_tree); cx, cy, rx, ry = c["ojo"]["iris"]; x, _, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); ob = lambda n: g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"]; px = 1 / U
    ex, ey = g.resta(g.por(x, px), g.suma(lado * cx, g.por(ob("mirada_x"), 12))), g.resta(g.por(g.resta(CARA_Z, z), px), g.suma(cy, g.por(ob("mirada_y"), -6))); v = g.por(g.resta(1, g.xyz(g.n("ShaderNodeUVMap").outputs[0])[1]), g.n("ShaderNodeAttribute", attribute_name="grueso").outputs["Fac"])
    r = lambda ox, oy, a, b: g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(ex, ox), a), g.m("DIVIDE", g.resta(ey, oy), b), 0)); en = lambda q, b=.05: g.rampa(q, 1 + b, 1 - b); q = r(0, 0, rx, ry); w = g.mezcla(g.rampa(v, 4.6, 3.2), T.tono("Algodón blanco", "Claro"), T.tono("Algodón blanco", "Medio"))
    ir = g.mezcla(g.rampa(ey, -3.5, 6.5), T.tono(iris, "Sol", .86), T.tono(iris, "Claro", .92)); ra = g.ruido(g.vec(g.por(g.m("ARCTAN2", ex, ey), 4.2), 0, lado), 1); ir = g.mezcla(g.por(g.rampa(ra, .50, .62), g.rampa(q, .35, .55)), ir, T.tono(iris, "Sol", .74)); ir = g.mezcla(g.rampa(v, 5.0, 3.6), ir, T.tono(iris, "Medio")); ir = g.mezcla(g.rampa(q, .82, .93), ir, T.tono(iris, "Medio")); ir = g.mezcla(g.por(g.rampa(q, .94, .99), .7), ir, T.tono(iris, "Sombra"))
    ir = g.mezcla(en(r(0, 0, 3.7, 3.9), .16), ir, T.tono(iris, "Sombra")); w = g.mezcla(en(q, .04), w, ir); w = g.mezcla(en(r(-4.2, -2.4, 1.7, 1.6), .14), w, T.tono("Algodón blanco", "Claro")); T._sale(g, w); m["gama"] = f"Algodón blanco, {iris}"; return m


def material_ceja(pelo):
    m = bpy.data.materials.new("Cejas"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); r = g.ruido(g.vec(g.suma(g.por(u, 24), g.por(v, 3.5)), g.por(v, 1.2), 0), 1); T._sale(g, g.mezcla(g.por(g.rampa(r, .56, .64), g.rampa(u, .75, .2)), T.tono(pelo, "Medio"), T.tono(pelo, "Sol"))); m["gama"] = pelo; return m


def material_boca(tinta):
    """Cerrada es una línea; al abrir aparecen el interior, los dientes y la lengua."""
    m = bpy.data.materials.new("Boca"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); ab = g.rampa(g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="abierta").outputs["Fac"], .06, .25); c = T.tono("Granate", "Sombra", .5); c = g.mezcla(g.rampa(v, .36, .28), c, T.tono("Granate", "Medio")); c = g.mezcla(g.por(g.rampa(v, .68, .72), g.rampa(g.m("ABSOLUTE", g.resta(u, .5)), .38, .34)), c, T.tono("Algodón blanco"))
    bo = g.m("MINIMUM", v, g.resta(1, v)); c = g.mezcla(g.m("MAXIMUM", g.rampa(bo, .09, .05), g.resta(1, ab)), c, T.tono(tinta, "Medio")); T._sale(g, c); m["gama"] = f"Granate, Algodón blanco, {tinta}"; return m


# ---- rasgos --------------------------------------------------------------------------------------------------------------
def parpado(o, cierra=0.0, alegre=0.0, abre=0.0, n=25):
    a, b = o["sup"][0][0], o["sup"][0][-1]; x = a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2; s, i = curva(o["sup"], x), curva(o["inf"], x); c = curva(o["arco"] if alegre else o["cierre"], x); k = max(cierra, alegre); q = np.sin(math.pi * (x - a) / (b - a)); s, i = s + (c - s) * k - abre * 5.0 * q, i + (c + .3 - i) * k + abre * 1.8 * q; return list(zip(x, s)), list(zip(x, np.maximum(i, s + .1)))


def pestana(o, sup):
    x, y = np.array(sup).T; g = curva(o["pestana"], x); b = x[-1]; co = paso(x, b - 9, b); a = list(zip(x + 5.4 * co, y - g * (1 - .72 * co) - 2.2 * co)); d = list(zip(x + 5.2 * co, y + .5 - .9 * co)); a.insert(0, (x[0] - 3.4, y[0] + 2.0)); d.insert(0, (x[0] - 3.0, y[0] + 2.8)); return a, d


def ceja(c, sube=0.0, dentro=0.0, fuera=0.0, n=30):
    x0, x1 = c["ceja"][0][0][0], c["ceja"][0][0][-1]; x = x0 + (x1 - x0) * (1 - np.cos(np.linspace(0, math.pi, n + 1))) / 2; a, b = (np.stack([x, curva(q, x)], 1) for q in c["ceja"])
    for q in (a, b): t = np.clip((q[:, 0] - x0) / (x1 - x0), 0, 1); q[:, 1] -= sube + dentro * (1 - t) ** 1.3 + fuera * t ** 1.3
    return [tuple(p) for p in a], [tuple(p) for p in b]


def boca(c, abre=0.0, ancho=1.0, sonrie=0.0, redonda=0.0, lado=0.0, n=27):
    """Línea o abertura de la boca. sonrie sube las dos comisuras; lado, solo la izquierda del personaje."""
    q = c["boca"]; s = np.linspace(-1, 1, n); x = q["medio"] * ancho * s + 2.5 * lado / 8 * np.maximum(s, 0); o = np.clip(1 - np.abs(s) ** (2.6 - .6 * redonda), 0, 1); y = q["y"] - q["cae"] * (1 - redonda) * np.abs(s) ** 1.6 + 1.5 * paso(np.abs(s), .86, 1) - sonrie * np.abs(s) ** 1.7 - lado * np.maximum(s, 0) ** 1.6; g = (.62 + .85 * campana(np.abs(s), .92, .08) + .35 * campana(s, 0, .2)) * np.sqrt(np.clip((1 - np.abs(s)) / .03, .05, 1)); return list(zip(x, y - g - abre * .16 * o)), list(zip(x, y + g + abre * .84 * o))


EXPRESIONES = dict(K.EXPRESIONES, media_sonrisa=(0, 1, "Sube solo la comisura izquierda"), entrecejo=(0, 1, "Quita las arrugas del entrecejo"))
JAW = {"boca_A": 10.0, "boca_E": 4.0, "boca_O": 8.0}


class Lado(K.Cara):
    """Proyecta de perfil puntos (z, y) sobre el lado de la cabeza."""
    def __init__(s, o, lado): super().__init__(o); s.lado = lado
    def __call__(s, z, y, sal=1.2):
        p, _, _, _ = s.b.ray_cast(Vector((s.lado * 400, y, z)), Vector((-s.lado, 0, 0))); p = p or Vector((s.lado * 100, y, z)); return np.array((p.x + s.lado * sal, p.y, p.z))


def rasgos(cab, c, iris, pelo, tinta, color, quij=True):
    """Ojos, pestañas, cejas, boca y líneas, como tiras pegadas a la cara con sus claves de forma."""
    cara = K.Cara(cab); os_ = []; mat = {"tinta": T.plano("Tinta", tinta, "Sombra"), "medio": T.plano("Tinta parda", color, "Sombra", .80), "suave": T.plano("Tinta suave", color, "Medio", .82), "pliegue": T.plano("Tinta de pliegue", color, "Sombra", .50), "frente": tinta_frente(tinta)}; mc = material_ceja(pelo); O = c["ojo"]
    ojo = {"Base": parpado(O), "parpadeo": parpado(O, cierra=1), "ojos_alegres": parpado(O, alegre=1), "ojos_abiertos": parpado(O, abre=1)}; op = {k: v for k, v in ojo.items() if k != "Base"}
    for L, s in (("L", 1), ("R", -1)):
        e = lambda q: tuple([(s * x, y) for x, y in p] for p in q); d = lambda f: {k: e(f(v)) for k, v in op.items()}
        def pliegue(o_): q = np.array(o_[0]); b0 = np.array(ojo["Base"][0]); return trazo([(x, y + .5 * (np.interp(x, q[:, 0], q[:, 1]) - np.interp(x, b0[:, 0], b0[:, 1]))) for x, y in O["pliegue"]], 1.1)
        def bajo(o_): q = [p for p in o_[1] if 38 < p[0] < 82]; return trazo([(x, y + .3) for x, y in q[::2]], 1.3)
        os_ += [K.tira(f"Ojo.{L}", cara, e(ojo["Base"]), material_ojo(s, c, iris), 1.4, 5, d(lambda v: v)), K.tira(f"Pestaña.{L}", cara, e(pestana(O, ojo["Base"][0])), mat["tinta"], 3.0, 2, d(lambda v: pestana(O, v[0]))), K.tira(f"Pliegue del ojo.{L}", cara, e(pliegue(ojo["Base"])), mat["medio"], 1.5, 1, d(pliegue)), K.tira(f"Párpado inferior.{L}", cara, e(bajo(ojo["Base"])), mat["medio"], 2.4, 1, d(bajo)),
                K.tira(f"Ceja.{L}", cara, e(ceja(c)), mc, 3.2, 4, {"cejas_arriba": e(ceja(c, 9)), "cejas_compasion": e(ceja(c, 1.0, 13.0, -5.0)), "cejas_firmes": e(ceja(c, -1.6, -3.0, 2.0))})]
    for q in c["trazos"]:
        n, k, p, w, f, la = q[:6]
        for s in {2: (1, -1), 1: (1,), -1: (-1,), 0: (0,)}[la]: os_.append(K.tira(n + {1: ".L", -1: ".R", 0: ""}[s], cara, trazo(p, w, 26, f, s or 1), mat[k], 1.2, 1, {"entrecejo": trazo(p, .001, 26, f, s or 1)} if len(q) > 6 else None))
    b = {"Base": boca(c), "sonrisa": boca(c, 0, 1.05, 6), "media_sonrisa": boca(c, lado=8), "tristeza": boca(c, 0, .95, -4), "boca_A": boca(c, 19, .80), "boca_E": boca(c, 9, .98, 1.5), "boca_O": boca(c, 16, .48, 0, 1), "boca_U": boca(c, 5, .40, 0, 1)}; os_.append(K.tira("Boca", cara, b["Base"], material_boca(tinta), 2.2, 6, {k: v for k, v in b.items() if k != "Base"})); return os_, mat


def orejas(cab, c, mat, piel_, tinta):
    """Las dos orejas con sus sombras y sus líneas."""
    b = Lado(cab, 1).b; os_ = []
    for s, L in ((1, "L"), (-1, "R")):
        e = OR.Oreja(b, c, s); V, F, UV, de = e.malla(); o, *_ = malla(f"Oreja.{L}", V, F, 0); so, me = OR.pintar(UV, de); n = 0 * so; atributos(o, dict(sombra=so, media=me, frontal=n - 30, claro=n, barba=n - 99, pelo=n - 99, giro=UV[:, 0], alto=UV[:, 1])); o.data.materials.append(piel_); T.linea(o, tinta, .0015, 1); os_.append(o)
        os_ += [K.tira(f"Pliegue de oreja {i + 1}.{L}", e.linea, trazo(p, g, 40, f), mat[k], .9, 1) for i, (p, g, f, k) in enumerate(OR.LINEAS)]
    return os_


def cordon(nombre, P, a, n, g, mat):
    """Línea de tinta por los puntos P (píxeles), de grosor g por punto; a: dirección de su ancho; n: cuánto se separa de la piel y hacia dónde."""
    a, n = np.broadcast_to(a, P.shape), np.broadcast_to(n, P.shape); V = np.stack([P - a * g[:, None] / 2 + n, P + a * g[:, None] / 2 + n], 1).reshape(-1, 3); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)]; o, *_ = malla(nombre, V, F, 0); o.data.materials.append(mat); o.visible_shadow = False; return o


def tubo(nombre, P, N, B, r, mat, k=8):
    """Línea de tinta redonda: se ve igual de gruesa desde cualquier lado. N y B, perpendiculares a la línea; r, radio por punto."""
    a = 2 * np.pi * np.arange(k) / k; V = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3); F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(P) - 1) for j in range(k)]; o, *_ = malla(nombre, V, F, 0); o.data.materials.append(mat); o.visible_shadow = False; return o


def borde(b, c, n=70):
    """Canto de la mandíbula, del lóbulo a la barbilla: la profundidad la da la cara (c["quijada"]) y el ancho, la malla. Devuelve y, x, z."""
    y = np.linspace(66, c["quijada"][0][-1] + 2, n); z = curva((np.r_[60, c["quijada"][0]], np.r_[c["quijada"][1][0] + 1, c["quijada"][1]]), y); x = np.array([min((lambda h: h.x if h else 999.0)(b.ray_cast(Vector((300, k, v)), Vector((-1, 0, 0)))[0]), CR.ancho(b, k)) for k, v in zip(y, z)])
    for _ in range(3): x = np.convolve(np.r_[[x[0]] * 3, x, [x[-1]] * 3], np.ones(7) / 7, "valid")
    return y, x, z


# sombra que echan la oreja y la mandíbula en el cuello, de perfil: (z, y)
BAJO_OREJA = np.array([(40, 58), (-100, 58), (-134, 58), *map(tuple, catmull([(-134, 58), (-150, 47), (-164, 42), (-174, 54), (-173, 72), (-163, 84), (-150, 93), (-141, 112), (-130, 138), (-104, 172), (-60, 215)], 40)), (40, 215)], float)
bajo_oreja = lambda Q: K.campo(np.c_[BAJO_OREJA, np.zeros(len(BAJO_OREJA))], Q[:, 2], Q[:, 1])[0]


def con_quijada(o, Q, c):
    """Claves de forma para que la línea baje con la mandíbula al abrir la boca. Q: sus vértices en el sistema de la cara."""
    o.shape_key_add(name="Base")
    for n, d in JAW.items(): k = o.shape_key_add(name=n); k.value = 0; k.data.foreach_set("co", CR.mundo(quijada(Q, d, c)).astype(np.float32).ravel())


def contornos(cab, c, mat):
    """Las líneas que el contorno de la malla no da: el borde de la cara delante de la oreja, que solo se ve de frente, y el canto de la mandíbula sobre el cuello."""
    b = Lado(cab, 1).b; os_ = []; suave = lambda v, k=2: np.convolve(np.r_[[v[0]] * k, v, [v[-1]] * k], np.ones(2 * k + 1) / (2 * k + 1), "valid"); y = np.linspace(-48, 74, 50); x = suave(np.array([CR.ancho(b, k) for k in y])); z = suave(np.array([(lambda h: h.z if h else -120.0)(b.ray_cast(Vector((w - 1.6, k, 400)), Vector((0, 0, -1)))[0]) for w, k in zip(x, y)])); g = 2.5 * paso(y, -50, -36) * paso(-y, -76, -66) + .05
    for s, L in ((1, "L"), (-1, "R")): os_.append(cordon(f"Borde de la cara.{L}", np.stack([s * (x + .4), y, z], 1), np.array([1.0, 0, 0]), np.array([0, 0, 2.0]), g, mat["frente"]))
    y, x, z = borde(b, c); P = np.stack([x, y, z], 1); g = 1.45 * paso(y, 64, 78) * paso(-y, -y[-1], -y[-1] + 14) + .02; su = lambda V: np.stack([np.convolve(np.r_[[V[0, i]] * 3, V[:, i], [V[-1, i]] * 3], np.ones(7) / 7, "valid") for i in range(3)], 1); un = lambda V: V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9)
    t = un(np.gradient(P, axis=0)); h = [b.find_nearest(Vector(p)) for p in P]; N = un(su(su(np.array([tuple(q[1]) for q in h])))); N *= np.sign((N * [1, .4, 0]).sum(1))[:, None]; P = su(np.array([tuple(q[0]) for q in h])); an = un(np.cross(N, t))
    for s, L in ((1, "L"), (-1, "R")): e = np.array([s, 1, 1]); os_.append(tubo(f"Mandíbula.{L}", (P + N * 1.1) * e, N * e, an * e, g, mat["tinta"])); con_quijada(os_[-1], np.concatenate([(P + N * 1.1)[:, None] * e + g[:, None, None] * (np.cos(a)[None, :, None] * (N * e)[:, None] + np.sin(a)[None, :, None] * (an * e)[:, None]) for a in [2 * np.pi * np.arange(8) / 8]]).reshape(-1, 3), c)
    return os_


# ---- montaje ---------------------------------------------------------------------------------------------------------------
def controlar(r, os_):
    """Propiedades del hueso «cabeza» -> claves de forma y mirada."""
    g = K.EXPRESIONES; K.EXPRESIONES = EXPRESIONES
    try: K.controlar(r, os_)
    finally: K.EXPRESIONES = g


def construir(c, color="Piel clara", iris="Azul hielo", pelo="Pelo negro", barba="Barba negra", tinta="Tinta negra"):
    """Cabeza con su cuello y sus rasgos. Devuelve {"cabeza": objeto, "cuello": objeto, "rasgos": [objetos], "pesos": pesos del cuello}."""
    Q, F = CR.cabeza(c); o, q, f, _ = malla("Cabeza0", Q, F); bpy.data.objects.remove(o); o, q, f, N = malla("Cabeza", CR.afinar(q, f, c), f, 0); atributos(o, pintar(q, f, c, N)); m = piel("Piel de la cara", color, barba, pelo, honda=bool(c.get("nuca_honda"))); o.data.materials.append(m); gl = o.vertex_groups.new(name="Contorno"); w = 1 - paso(np.abs(q[:, 0]), 20, 27) * paso(-np.abs(q[:, 0]), -104, -94) * paso(q[:, 1], -26, -18) * paso(-q[:, 1], -24, -16) * paso(q[:, 2], -70, -50); [gl.add([int(i)], float(w[i]), "REPLACE") for i in range(len(w))]; T.linea(o, tinta, .0015, 1, "Contorno").thickness_vertex_group = 0; ra, mat = rasgos(o, c, iris, pelo, tinta, color); ra += orejas(o, c, mat, m, tinta); ra += [K.tira(f"Mejilla.{'L' if s > 0 else 'R'}", Lado(o, s), trazo(c['mejilla'], 8.5, 26, 'fino'), T.plano('Marca de la mejilla', color, 'Medio', .96), .8, 2) for s in (1, -1)] if c.get('mejilla') else []; ra += contornos(o, c, mat); o.visible_shadow = False; o.shape_key_add(name="Base")
    for n, d in JAW.items(): k = o.shape_key_add(name=n); k.value = 0; k.data.foreach_set("co", CR.mundo(quijada(q, d, c)).astype(np.float32).ravel())
    Qc, Fc, W = CR.cuello(); u, qc, fc, _ = malla("Cuello", Qc, Fc, 2); y = qc[:, 1]; ca, pe = 1 - paso(y, 130, 205), paso(y, 205, 275); L = Lienzo(qc, fc); so = np.clip(L.campo([(0, 60, -50), (None, 60, -120), (None, 122, -132), (84, 143, -122), (70, 165.6), (57.4, 180), (45, 202), (28, 216), (8, 222), (0, 223)], 2), -30, 30); so = np.maximum(so, np.clip(np.minimum(bajo_oreja(qc), np.abs(qc[:, 0]) - 55), -30, 30)); pn = L.campo(c["pelo"], 2) + (1.5 if c.get("nuca_honda") else -6) if c.get("pelo") else np.full(len(y), -99.0); atributos(u, dict(sombra=so, media=0 * y - 30, frontal=0 * y - 30, claro=0 * y, barba=0 * y - 99, pelo=pn, giro=L.a, alto=y)); u.data.materials.append(m); T.linea(u, tinta, .0015, 1); cu = K.Cara(u)
    ra += [K.tira(f"Músculo del cuello.{'L' if s > 0 else 'R'}", cu, trazo([(64, 170), (59.5, 182), (55, 194), (48.6, 214)], 1.6, 22, "fino", s), mat["medio"], .8, 1) for s in (1, -1)] + [K.tira("Músculo del cuello.C", cu, trazo([(-19, 198), (-14, 208), (-8.6, 219), (-2.8, 231)], 1.8, 22, "fino"), mat["medio"], .8, 1)]; return dict(cabeza=o, cuello=u, rasgos=ra, pesos={"cabeza": ca, "cuello": np.clip(1 - ca - pe, 0, 1), "pecho": pe})
