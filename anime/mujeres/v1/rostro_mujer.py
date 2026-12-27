"""Cara de las mujeres: contornos y rasgos a tinta, medidos en referencia/maria_calva.jpeg, con las mismas piezas y los mismos controles que los demás personajes.

Todo va en píxeles de cara (0,6 mm; ver personajes/craneo.py): x desde el eje, y hacia abajo desde el iris, z hacia quien mira. 1 píxel de la lámina calva son 1,45 de cara.
Para otra mujer, copia MARIA con variante(MARIA, …) y añade la entrada en CARAS.
"""
import math
import hojas as H
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import craneo as CR, craneo_mujer, rostro as RO, cuerpo_mujer as CM, colores_mujer
import cabeza as K, tema_anime as T
from craneo import t_, U
from cabeza import curva, paso, campana, catmull, trazo
from tema_anime import G

variante = RO.variante
# --- lo común a las mujeres: un cuello más fino que el de los hombres
DELANTE = t_((84, -68), (140, -71), (180, -73), (200, -78), (221, -82), (241, -86.5), (262, -86), (282, -79))
DETRAS = t_((58, -229), (68, -224), (79, -218), (89, -213), (99, -209), (112, -207), (150, -208.5), (180, -214), (200, -220), (221, -227), (241, -239), (282, -261))
MEDIO = t_((62, 58), (84, 62), (120, 65), (150, 66), (180, 64), (205, 64.5), (221, 68), (282, 82))
def columna(y): return curva(DELANTE, y), curva(DETRAS, y), curva(MEDIO, y), 0 * np.asarray(y, float) + 2.0
CR.columna = columna

# --- dónde va la cara en el cuerpo de la lámina: de la posición de craneo.py a la suya
ORIGEN = np.array([0, (642 - H.EJE_P) * H.MM - 12 * U, float(H.z(163.5))])   # el punto (0, 0, 0) de la cara
MUEVE = Vector(ORIGEN) - Vector((0, CR.CARA_Y, CR.CARA_Z))
def a_mundo(Q): return CR.mundo(Q) + np.array(MUEVE)
def a_cara(P): return CR.a_q(np.asarray(P, float) - np.array(MUEVE))

MARIA = dict(
    oreja=dict(ancho=140, fondo=50, nace=-139, alto=.89, baja=18),
    ancho=t_((-175, 71), (-165, 84.8), (-155, 95.7), (-144.6, 103), (-134, 110), (-124, 114.6), (-114, 119), (-104, 121.8), (-94, 124.7), (-84, 126.2), (-63, 127.6), (-43, 127.6), (-23, 126.2), (-12, 124.7), (0, 121.8), (20, 117.5), (37, 112.8), (60, 107.2), (76, 102.7), (89, 99), (99, 95.7), (109, 91.4), (119, 85.2), (129.5, 76), (138.7, 66), (146, 58.5), (152, 51.5), (159, 45), (165, 36), (170, 26.4)),
    perfil=t_((-175, -43), (-165, -27), (-155, -14), (-144.6, -4), (-134, 3.4), (-124, 10.4), (-114, 15), (-94, 22), (-73, 26.6), (-53, 29.4), (-38, 30), (-23, 27.8), (-8, 23.6), (4, 23), (17.8, 26.4), (28, 32), (38, 38), (48, 45.4), (54, 51.4), (58.4, 55.4), (61, 54.4), (65, 49.4), (70, 43.4), (75, 37.6), (80, 32.6), (87, 28.4), (97, 30.4), (104, 28.6), (112, 21), (121, 19.6), (131, 14), (140, 10.4), (155, 9), (166, 6), (173, 1), (177, -5), (180, -13)),
    base=t_((-175, -43), (-165, -27), (-155, -14), (-144.6, -4), (-134, 3.4), (-124, 10.4), (-114, 15), (-94, 22), (-73, 26.6), (-53, 29.4), (-38, 29.6), (-23, 27), (-8, 23.4), (10, 21), (40, 21.5), (70, 22.5), (88, 22.4), (104, 19.6), (121, 15.4), (140, 10.4), (155, 9), (166, 6), (173, 1), (177, -5), (180, -13)),
    alcance=t_((-140, 90), (-20, 30), (0, 11), (30, 11), (50, 12), (62, 13.4), (74, 14.6), (86, 18), (97, 24), (121, 26), (140, 34), (176, 40)),
    tres=t_((-175, 17), (-155, 43), (-134, 59), (-114, 71), (-94, 77), (-73, 81), (-53, 84), (-33, 85.5), (-12, 81), (8, 77), (28, 74), (48, 72.5), (68, 71), (79, 68), (89, 65), (99, 61), (109, 55), (119, 49), (129.5, 42), (140, 35), (150, 27.6), (160, 20), (170, 13)),
    quijada=t_((75, -139), (94, -133), (112, -124), (128, -113), (145, -97), (158, -78), (167, -58), (173, -40)),
    ojo=dict(sup=t_((32.8, 4.0), (36.5, -3.6), (43.8, -8.8), (51, -10.6), (61, -11.0), (71.3, -10.2), (80, -7.7), (86, -4.4), (90, -.6)), inf=t_((32.8, 4.4), (36, 8.4), (39.4, 12), (45, 15.2), (52, 16.4), (60, 16.8), (71, 16.4), (78.6, 14.2), (85, 7.8), (90, -.2)), pestana=t_((32.8, 1.0), (38, 2.2), (46, 3.4), (58, 4.0), (70, 4.0), (80, 4.4), (90, 4.6)),
             cierre=t_((32.8, 5.4), (43, 12.0), (57, 14.6), (72, 12.4), (90, 1.6)), arco=t_((32.8, 6), (44, -1.6), (58, -5.2), (74, -3.6), (90, 2.4)), iris=(58.4, 1.8, 14.2, 15.4), pliegue=[(33, -10.4), (40.9, -17.4), (52.5, -20.4), (64, -20.0), (77, -17.0)]),
    ceja=(t_((25, -34.6), (27, -36.6), (34, -38.4), (50, -41.2), (66, -43.0), (78, -42.6), (88, -40.0), (99, -34.4)), t_((25, -33.4), (27, -31.6), (34, -32.0), (50, -35.2), (66, -38.2), (78, -39.0), (88, -37.8), (99, -34.0))),
    boca=dict(y=112.6, medio=32.4, cae=3.0), quijada_y=(114, 126),
    trazos=(("Narina", "pliegue", [(11.6, 80.0), (8.4, 80.6), (4.4, 82.8)], 1.8, "llega", 2), ("Entrecejo", "medio", [(23, -18.4), (18.6, -12), (13.5, -1.7)], 1.2, "fino", -1, "ceño"), ("Labio", "pliegue", [(-13.4, 126.4), (-7, 127.8), (0, 128.2), (7, 127.8), (13.4, 126.4)], 1.3, "fino", 0),
            ("Pestaña baja 1", "tinta", [(66, 17.4), (70, 18.2), (74, 17.8)], 1.5, "fino", 2), ("Pestaña baja 2", "tinta", [(77.4, 16.4), (80.6, 16.6)], 1.9, "fino", 2), ("Pestaña baja 3", "tinta", [(81.8, 12.6), (85, 12.2)], 1.6, "fino", 2)),
    sombras=((.5, [(23.8, -12.6), (26.4, -21.3), (33.6, -25.7), (42.3, -26.4), (56.8, -24.6), (48, -22), (38, -17), (30.7, -9.7), (26.4, -6.5)], 2), (1, [(-14.6, 80), (-8.4, 78.4), (0, 79.4), (8.4, 78.4), (14.6, 80), (9, 85.6), (0, 90), (-9, 85.6)], 0), (.5, [(-13.4, 127), (0, 128), (13.4, 127), (9.4, 133), (0, 135.6), (-9.4, 133)], 0),
             (3, [(None, 34, -126), (108, 60), (103, 76), (99, 90), (94, 101), (90, 110), (None, 104, -128), (None, 70, -134)], 2)),
    claros=((.8, [(-4.6, 48), (-2.4, 68), (-4.8, 70), (-7.4, 68)], 0),),
    # la piel que queda bajo la melena va del color del pelo; el borde es el nacimiento del dibujo
    pelo=[(0, -128), (18, -134), (36, -137), (52, -132), (64, -112), (78, -84), (92, -58), (106, -38), (None, -26, -84), (None, -8, -112), (None, 16, -124), (None, 34, -132), (None, 60, -150), (None, 84, -168), (None, 100, -180), "fondo"])
MARIA["rapado"] = dict(sien=[(0, -400), (1, -400), (1, -401)])
# otra cara con la misma cabeza: cejas más rectas y pobladas, boca más ancha con las comisuras altas
VECINA = variante(MARIA, ceja=(t_((23, -30.6), (25, -34.0), (34, -38.6), (50, -43.0), (66, -45.0), (80, -42.8), (92, -37.6), (102, -30.6)), t_((23, -29.0), (25, -26.6), (34, -30.2), (50, -35.4), (66, -38.4), (80, -37.6), (92, -34.0), (102, -30.0))), boca=dict(y=112.0, medio=36.5, cae=-1.6))
CARAS = {"maria": MARIA, "vecina": VECINA}


def rapar(c): return variante(c, pelo=None)


# ---- ojos y pestañas ----------------------------------------------------------------------------------------------------
def material_ojo(lado, c, iris):
    """Ojo grande de iris oscuro: aro, pupila, luz baja y un brillo arriba a la derecha de quien mira. Sigue a «mirada_x» y «mirada_y» (-1 a 1)."""
    m = bpy.data.materials.new(f"Ojo {'L' if lado > 0 else 'R'}"); g = G(arbol=m.node_tree); cx, cy, rx, ry = c["ojo"]["iris"]; x, _, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); ob = lambda n: g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"]; px = 1 / U
    ex, ey = g.resta(g.por(x, px), g.suma(lado * cx, g.por(ob("mirada_x"), 11))), g.resta(g.por(g.resta(CR.CARA_Z, z), px), g.suma(cy, g.por(ob("mirada_y"), -6))); v = g.por(g.resta(1, g.xyz(g.n("ShaderNodeUVMap").outputs[0])[1]), g.n("ShaderNodeAttribute", attribute_name="grueso").outputs["Fac"])
    r = lambda ox, oy, a, b: g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(ex, ox), a), g.m("DIVIDE", g.resta(ey, oy), b), 0)); en = lambda q, b=.05: g.rampa(q, 1 + b, 1 - b); q = r(0, 0, rx, ry); bl = "Algodón blanco"; w = g.mezcla(g.rampa(v, 6.4, 4.8), T.tono("Lino marfil", "Claro"), T.tono("Lino marfil", "Medio", 1.02))
    ir = g.mezcla(g.rampa(ey, -4.0, 9.0), T.tono(iris, "Medio"), T.tono(iris, "Sol")); ir = g.mezcla(g.por(en(r(0, 6.5, 8.6, 7.0), .25), .75), ir, T.tono(iris, "Claro")); ra = g.ruido(g.vec(g.por(g.m("ARCTAN2", ex, ey), 4.2), 0, lado), 1); ir = g.mezcla(g.por(g.rampa(ra, .50, .62), .35), ir, T.tono(iris, "Medio")); ir = g.mezcla(g.rampa(q, .78, .92), ir, T.tono(iris, "Sombra"))
    ir = g.mezcla(g.rampa(v, 7.0, 4.6), ir, T.tono(iris, "Sombra")); ir = g.mezcla(en(r(0, .4, 5.0, 6.2), .10), ir, T.tono(iris, "Sombra", .7)); w = g.mezcla(en(q, .04), w, ir); w = g.mezcla(en(r(-6.6, -5.0, 3.3, 3.5), .10), w, T.tono(bl, "Claro")); w = g.mezcla(g.por(en(r(5.4, 6.4, 1.7, 1.8), .16), .55), w, T.tono(iris, "Claro")); T._sale(g, w); m["gama"] = f"Lino marfil, {bl}, {iris}"; return m


def pestana(o, sup):
    """Pestañas de arriba: finas en el lagrimal, y una cuña que baja por la esquina de fuera y acaba en punta."""
    x, y = np.array(sup).T; g = curva(o["pestana"], x); b = x[-1]; co = paso(x, b - 12, b); v = 4 * co * (1 - co); a = list(zip(x + 9.4 * co, y - g * (1 - co) - 3.0 * co - 1.0 * v)); d = list(zip(x + 9.2 * co - 4.4 * v, y + .5 - 3.2 * co + 4.6 * v)); a.insert(0, (x[0] - 2.2, y[0] + 2.4)); d.insert(0, (x[0] - 1.8, y[0] + 3.0)); return a, d


RO.material_ojo, RO.pestana = material_ojo, pestana


def puntas_pestana(cab, c, mat):
    """La segunda punta, más corta, por encima de la cola."""
    cara = K.Cara(cab); return [K.tira(f"Punta de pestaña.{'L' if s > 0 else 'R'}", cara, trazo([(82, -9.6), (87.4, -11.6), (92.4, -15.4)], 3.4, 14, "cae", s), mat, 3.2, 1, {"parpadeo": trazo([(84, 6.4), (89, 5.0), (94, 1.6)], 3.0, 14, "cae", s), "ojos_alegres": trazo([(83, -1.6), (88, -2.6), (93, -5.6)], 3.0, 14, "cae", s)}) for s in (1, -1)]


# ---- cuello ---------------------------------------------------------------------------------------------------------------
def cuello(o):
    """El cuello del cuerpo sube por dentro de la cabeza con la forma de «columna»; hacia los hombros vuelve poco a poco a la anatomía de la malla."""
    P = CM.leer(o); Q = a_cara(P); y = Q[:, 1]; de, at, w, _ = columna(y); m, r = (de + at) / 2, (de - at) / 2; ro = np.hypot(Q[:, 0] / w, (Q[:, 2] - m) / r); t = paso(-y, -262, -196) * paso(-ro, -2.9, -1.9); f = 1 + (1 / np.maximum(ro, .2) - 1) * t; atras = paso(-(Q[:, 2] - m) / r, -.2, .5); f = np.where(y < 128, f * (1 - .14 * paso(-y, -124, -92) * (1 - atras) - .06 * paso(-y, -84, -72) * atras), f)
    N = Q.copy(); N[:, 0] *= f; N[:, 2] = m + (Q[:, 2] - m) * f; CM.poner(o, P + (CR.mundo(N) - CR.mundo(Q)))
    # la malla acaba en una tapa inclinada, más baja por delante: sube por dentro de la cabeza para que no quede hueco bajo la oreja
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); f = [q for q in b.faces if q.normal.z > .55 and all(v.co.z > 1.385 and abs(v.co.x) < .06 for v in q.verts)]
    if f:
        n = bmesh.ops.extrude_face_region(b, geom=f)["geom"]; bmesh.ops.delete(b, geom=[q for q in f if q.is_valid], context="FACES_ONLY")
        for v in {q for q in n if isinstance(q, bmesh.types.BMVert)}: q = a_cara(np.array([v.co]))[0]; v.co = a_mundo(np.array([[q[0] * .92, min(q[1], 58), -140 + (q[2] + 140) * .92]]))[0]
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()


# Sombras del cuello: la de la barbilla, de frente (x, y); la de la mandíbula y la oreja, de lado (z, y); la de la nuca, de espaldas (x, y)
BARBILLA = [(-72, 120), (-70, 150), (-62, 176), (-48, 197), (-32, 212), (-16, 220), (0, 222.5), (16, 220), (32, 212), (48, 197), (62, 176), (70, 150), (72, 120), (0, 96)]
DE_LADO = [(-60, 50), (-118, 50), (-150, 60), (-166, 82), (-158, 104), (-146, 128), (-126, 160), (-102, 192), (-74, 218), (-50, 224), (-40, 120)]
NUCA_D = [(0, 29.5), (28, 32), (58, 41), (84, 32), (112, 8), (150, -6), (150, 128), (62, 128), (57, 108), (49, 95), (34, 86), (16, 82), (0, 81)]
CLAVICULA = [(11, 311), (22, 301), (33, 294), (60, 291.6), (92, 287), (130, 275)]
TENDON = [(38.5, 238), (32, 264), (27, 286), (24, 297)]
poligono = lambda p, x, y, n=8: K.campo(np.c_[(q := catmull(np.array(p[-2:] + p + p[:3], float), t=(2 + np.arange(len(p) * n) / n) / (len(p) + 4))), np.zeros(len(q))], x, y)[0]
def nuca(x, y, z):
    """Sombra de la nuca y de debajo de la oreja, la misma en la cabeza y en el cuello."""
    p = NUCA_D + [(-a, b) for a, b in NUCA_D[-2:0:-1]]; k = np.where(y < 60, 36 * paso(-z, 152, 172) - 6, 30); d = np.where(z < -128, np.minimum(np.clip(poligono(p, x, y), -30, 30), k), -30.0); return np.maximum(d, np.where((np.abs(x) > 24) & (z < -110), np.clip(poligono(DE_LADO, z, y), -30, 30), -30))


def pintar_cuello(P):
    """Campos de la piel del cuerpo por vértice, los mismos que usa la cara."""
    Q = a_cara(P); x, y, z = Q.T; so = np.where(z > -128, np.clip(poligono(BARBILLA, x, y), -30, 30), -30.0); so = np.maximum(so, np.where((np.abs(x) > 24), np.clip(poligono(DE_LADO, z, y), -30, 30), -30)); so = np.maximum(so, nuca(x, y, z)); n = 0 * x
    return dict(sombra=so, media=n - 30, frontal=n - 30, claro=n, barba=n - 99, pelo=n - 99, giro=RO.giro(x, z), alto=y)


class Cuerpo:
    """Proyecta puntos (x, y) de la cara sobre la piel del escote, vista de frente."""
    def __init__(s, P, F): from mathutils.bvhtree import BVHTree; s.b = BVHTree.FromPolygons([Vector(q) for q in a_cara(P)], F)
    def __call__(s, x, y, sal=1.0):
        h = s.b.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1)))[0]; return np.array((x, y, (h.z if h else -60) + sal))


def lineas_escote(P, F, W, nombres, color):
    """Clavículas y tendones a tinta sobre el escote, con los pesos de la piel que tienen debajo."""
    ca = Cuerpo(P, F); me, su = T.plano("Tinta parda", color, "Sombra", .80), T.plano("Tinta suave", color, "Medio", .96); os_ = []
    for s, la in ((1, "L"), (-1, "R")): os_ += [K.tira(f"Clavícula.{la}", ca, trazo(CLAVICULA, 2.6, 40, "cae", s), me, 2.2, 1), K.tira(f"Tendón del cuello.{la}", ca, trazo(TENDON, 5.0, 30, "llega", s), su, 1.8, 2)]
    from mathutils.kdtree import KDTree; k = KDTree(len(P)); [k.insert(p, i) for i, p in enumerate(P)]; k.balance()
    for o in os_: o.data.transform(Matrix.Translation(MUEVE)); CM.dar_pesos(o, np.array([W[k.find(p)[1]] for p in CM.leer(o)]), nombres)
    return os_


def contorno_cuello(o, tinta):
    """Tinta del borde del cuello, que se apaga donde entra en la nuca."""
    Q = a_cara(CM.leer(o)); g = o.vertex_groups.new(name="Contorno"); w = 1 - paso(-Q[:, 1], -122, -98) * paso(-Q[:, 2], 128, 150)
    for i, k in enumerate(w): g.add([i], float(k), "REPLACE")
    T.linea(o, tinta, .0015, 1, "Contorno").thickness_vertex_group = 0


# ---- montaje --------------------------------------------------------------------------------------------------------------
def colgar(o, r, h="cabeza"):
    """Pegada al hueso y en su sitio: se mueve el objeto y no la malla, porque los materiales de los ojos cuentan píxeles de la cara."""
    b = r.data.bones[h]; o.parent = r; o.parent_type = "BONE"; o.parent_bone = h; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); o.matrix_basis = Matrix.Translation(MUEVE)


def construir(ficha, r, tinta="Tinta oscura"):
    """Cabeza con rasgos, orejas y cejas, colgada del hueso. Devuelve {"cabeza": [objetos], "cejas": [objetos], "cara": diccionario, "piel": material}."""
    c = ficha["colores"]; cara = CARAS[ficha["cara"]]; cara = rapar(cara) if ficha.get("peinado") == "calvo" else cara; D = RO.construir(cara, c["piel"], c["iris"], c["pelo"], c["pelo"], tinta); cab = D["cabeza"]; fuera = [D["cuello"], *[o for o in D["rasgos"] if o.name.startswith("Músculo")]]; ra = [o for o in D["rasgos"] if o not in fuera]
    for o in fuera: bpy.data.objects.remove(o)
    ra += puntas_pestana(cab, cara, bpy.data.materials["Tinta"])
    for o in [cab, *ra]: colgar(o, r)
    Q = CR.a_q(CM.leer(cab)); N = np.empty(len(Q) * 3); cab.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); so = np.empty(len(Q), np.float32); a = cab.data.attributes["sombra"].data; a.foreach_get("value", so); nu = nuca(*Q.T); zq = np.interp(Q[:, 1], np.r_[-30, 60, cara['quijada'][0]], np.r_[-139, -139, cara['quijada'][1]]); so = np.where(Q[:, 2] < -128, np.minimum(nu, 6 * (zq - 1 - Q[:, 2])), so); so = np.where((Q[:, 2] > -48) & (Q[:, 1] > 135) & (N[:, 2] > -.97), -30, so); a.foreach_set("value", so.astype(np.float32)); g = cab.vertex_groups["Contorno"]   # la nuca pasa al cuello sin línea ni cambio de tono
    for i in np.nonzero((Q[:, 2] < -128) & (Q[:, 1] > 58))[0]: g.add([int(i)], float(paso(-Q[i, 1], -72, -60)), "REPLACE")
    RO.controlar(r, [cab, *ra]); ce = [o for o in ra if o.name.startswith("Ceja")]; return dict(cabeza=[cab, *[o for o in ra if o not in ce]], cejas=ce, cara=cara, piel=cab.data.materials[0])
