"""Pelo corto de los romanos: una cáscara con el volumen de la hoja de pelo, recortada por el propio dibujo (flequillo, patilla, arco de la oreja y nuca), y puntas que rompen el contorno.

Un peinado es un diccionario como CENTURION: radios por ángulo desde la coronilla (frente, lado y atrás), y cómo son las puntas. El color lo pone la ficha.
"""
import math, random
import papel as L, colores_romanos
import bpy
import numpy as np
from mathutils import Vector
import acabado as A, cabeza as K, cabeza_romana as CA, craneo as CR, pintar as P, tema_anime as T, calcar as C
from craneo import t_
from cabeza import catmull, curva, paso
from filtros import gauss, muestra, rellena
from tema_anime import G

CENTRO = np.array([0, -60, -120.0]); R_ = np.radians
CORTO = dict(   # radios medidos en la hoja, sin contar las puntas
    frente=t_((0, 157), (16, 161), (24, 162), (32, 165), (40, 172), (48, 175), (56, 177), (64, 176), (72, 170), (80, 164), (95, 155), (180, 150)), lado=t_((0, 157), (16, 160), (32, 163), (48, 162), (56, 160), (64, 158), (72, 156), (80, 152), (88, 151), (96, 149), (104, 149), (112, 150), (120, 152), (128, 160), (136, 168), (144, 179), (152, 193), (180, 220)),
    atras=t_((0, 157), (16, 160), (32, 161), (40, 165), (48, 170), (56, 174), (64, 175), (72, 178), (80, 180), (88, 182), (96, 183), (104, 186), (112, 189), (120, 194), (128, 202), (136, 215), (144, 229), (152, 245), (180, 270)),
    hileras=((9, 96, 20), (27, 52, 0), (45, 36, 14), (62, 30, 4), (78, 30, 18), (93, 30, 6)), largo=(22, 32), ancho=(17, 25), alza=(10, 19), semilla=9)
RAPADO = None
PEINADOS = {"corto": CORTO, "rapado": RAPADO}


def direccion(fi, th): return np.stack([np.sin(R_(th)) * np.sin(R_(fi)), -np.cos(R_(th)), np.sin(R_(th)) * np.cos(R_(fi))], -1)
def radio(e, th, fi): f, l, a = curva(e["frente"], th), curva(e["lado"], th), curva(e["atras"], th); c, s = np.cos(R_(fi)), np.sin(R_(fi)); m = np.where(c > 0, f, a); return 1 / np.sqrt((c / m) ** 2 + (s / l) ** 2)


_hecho = {}
def laminas():
    """La hoja de pelo por vistas: tono, tinta y hasta dónde llega (con su línea de fuera)."""
    if _hecho: return _hecho
    D = P.Dibujo("pelo", L.PELO, "FPD"); e = P.lum("pelo")
    for v in D.v:
        d = np.load(L.os.path.join(L.CONS, f"hoja_pelo_{v}.npz")); de = d["dentro"].astype(float); to, ti = d["tono"] / 255., d["tinta"] / 255.; h, w = to.shape; x, y = CA._cara_de(v, h, w, L.PELO); w_ = (C.disco(de, 6, np.minimum) > .5) * paso(-ti, -.35, -.1); t = rellena(np.interp(to, e, P.RAMPA), w_, .62); ti = np.maximum(ti * 1.1, 1 - C.disco(de, 4, np.minimum)); m = gauss(de, .8)
        _hecho[v] = dict(tam=(w, h), pelo=P.imagen(f"Pelo {v}", np.dstack([t, np.clip(gauss(ti, .5), 0, 1), m])[::-1]), dentro=gauss(de, 9.0))
    return _hecho


def _capa(Lm, Q, w, cual):
    """Valor de una capa de la hoja en puntos de la cara, con el reparto w entre vistas."""
    s = np.zeros(len(Q))
    for i, v in enumerate(CA.DIR): x, y = CA.pixel(Q, v, L.PELO); a = Lm[v][cual]; s += w[:, i] * muestra(a, x - L.PELO.caja[v][0] - .5, y - L.PELO.caja[v][1] - .5)
    return s


def cascara(e, cara, Lm):
    """El volumen del pelo, pegado a la piel en sus bordes."""
    Q, F = CA.cabeza(cara); CR.columna = CA.columna; Qc, Fc, _ = CR.cuello(); b = CR.arbol(np.concatenate([Q, Qc]), list(F) + [tuple(i + len(Q) for i in f) for f in Fc]); nt, nf = 110, 180; th = np.linspace(0, 158, nt); fi = np.arange(nf) * 360 / nf - 180; TH, FI = np.meshgrid(th, fi, indexing="ij"); d = direccion(FI, TH).reshape(-1, 3); r0 = np.array([(lambda h: (h - Vector(CENTRO)).length if h else 100.0)(b.ray_cast(Vector(CENTRO + u * 420), Vector(-u))[0]) for u in d]); R = np.maximum(radio(e, TH, FI).ravel(), r0 + 5); q = CENTRO + d * R[:, None]
    n = d * [1, .35, 1]; n /= np.linalg.norm(n, axis=1, keepdims=True); f = np.stack([np.maximum(n[:, 2], 0) * 1.12, np.abs(n[:, 0]), np.maximum(-n[:, 2], 0)], 1); w = np.maximum(f, .02) ** 12; w /= w.sum(1, keepdims=True); g = _capa(Lm, q, w, "dentro"); k = paso(g, .42, .97) ** .7; q = CENTRO + d * (r0 + 2.2 + (R - r0 - 2.2) * k)[:, None]; g = _capa(Lm, q, w, "dentro")
    i = np.arange(nt * nf).reshape(nt, nf); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); F = [tuple(int(k) for k in c) for c in F if g[c].max() > .06]; us = np.unique(np.concatenate([np.array(c) for c in F])); ix = np.full(len(q), -1); ix[us] = np.arange(len(us)); V = CR.mundo(q[us]); me = bpy.data.meshes.new("Pelo"); me.from_pydata(V.tolist(), [], [tuple(int(ix[k]) for k in c) for c in F]); o = bpy.data.objects.new("Pelo", me); bpy.context.scene.collection.objects.link(o); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
    nor = np.empty(len(V) * 3); me.vertex_normals.foreach_get("vector", nor)
    if (nor.reshape(-1, 3) * (V - CR.mundo(CENTRO[None])[0])).sum() < 0: me.flip_normals()
    return o, w[us]


def atributos(o, w, Lm, tinta=1.0):
    """Sitio de cada vértice en las tres vistas de la hoja de pelo y reparto entre ellas."""
    n = len(o.data.vertices); V = np.empty(n * 3); o.data.vertices.foreach_get("co", V); Q = CR.a_q(V.reshape(-1, 3)); at = lambda k, t, c, a: o.data.attributes.new(k, t, "POINT").data.foreach_set(c, np.asarray(a, np.float32).ravel()); H = L.PELO
    for v in CA.DIR: x, y = CA.pixel(Q, v, H); W, h = Lm[v]["tam"]; at("h" + v, "FLOAT_VECTOR", "vector", np.stack([(x - H.caja[v][0]) / W, 1 - (y - H.caja[v][1]) / h, 0 * x], 1))
    at("hW", "FLOAT_VECTOR", "vector", w); at("hT", "FLOAT", "value", paso(w.max(1), .55, .85) * tinta)


def material(Lm, color, linea=False):
    """Pelo dibujado, transparente fuera del dibujo. linea: el casco de contorno, con el mismo recorte."""
    m = bpy.data.materials.new("Línea del pelo" if linea else "Pelo dibujado"); g = G(arbol=m.node_tree); to, ti, pe, _ = CA.mezcla_vistas(g, Lm, "pelo"); c = T.tono(P.TINTA, "Sombra") if linea else g.mezcla(g.por(ti, .92), A.rampa(g, g.suma(to, g.por(A.luz_viva(g, .26), .7)), color, P.RAMPA), T.tono(P.TINTA, "Sombra"))
    T._sale(g, c); sa = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); de = sa.inputs[0].links[0].from_socket; mx = g.n("ShaderNodeMixShader"); g.con(g.rampa(pe, .80, .90) if linea else g.rampa(pe, .42, .55), mx.inputs[0]); g.con(g.n("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1]); g.con(de, mx.inputs[2]); g.con(mx.outputs[0], sa.inputs[0])
    if linea: m.use_backface_culling = m.use_backface_culling_shadow = m.use_backface_culling_lightprobe_volume = True
    m["gama"] = P.TINTA if linea else color; m.diffuse_color = T.lin_de(color); return m


def puntas(e, casco, color):
    """Puntas cortas que se levantan de la cáscara, de la coronilla hacia fuera."""
    P_ = np.empty(len(casco.data.vertices) * 3); casco.data.vertices.foreach_get("co", P_); b = CR.arbol(CR.a_q(P_.reshape(-1, 3)), [tuple(f.vertices) for f in casco.data.polygons]); rr = random.Random(e["semilla"]); r = rr.uniform; M = K.Mechones(); n = 22; t = np.linspace(0, 1, n)
    for th, sep, des in e["hileras"]:
        for k in range(int(360 / sep)):
            fi = (des + k * sep + r(-6, 6) + 180) % 360 - 180; h = th + r(-5, 5)
            if abs(fi) < 74 and h > 36 or 74 <= abs(fi) < 118 and h > 66: continue   # la frente y la oreja: ahí manda el dibujo
            la, an, al = r(*e["largo"]), r(*e["ancho"]), r(*e["alza"]); s = rr.choice((-1, 1)); ab = 1 / max(math.sin(R_(h + la * .5)), .3); c = catmull(np.stack([fi + s * ab * la * np.array([-.10, 0, .10, .30]), h + la * np.array([-.40, .10, .55, .90])], 1), n - 1); N = direccion(c[:, 0], c[:, 1]); q = CENTRO + N * radio(e, c[:, 1], c[:, 0])[:, None]; q = np.array([b.find_nearest(Vector(p))[0] for p in q]); w = an / 2 * np.maximum((.30 + .70 * paso(t, 0, .25)) * (1 - np.clip((t - .30) / .70, 0, 1) ** 1.1), .02); q = q + N * (-6 * (1 - paso(t, 0, .4)) + 1.6 + al * np.clip((t - .35) / .65, 0, 1) ** 1.5)[:, None]; M.pon(q, N, w, .34 * w + .2, .5, 10, np.clip(w / an * 3, .12, 1))
    m = bpy.data.materials.new("Puntas del pelo"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); to = g.suma(g.suma(.62, g.por(g.rampa(v, .45, .0), -.0)), g.por(A.luz_viva(g, .26), .7)); T._sale(g, A.rampa(g, to, color, P.RAMPA)); m["gama"] = color; m.diffuse_color = T.lin_de(color); o = M.hecho("Puntas del pelo", m); T.linea(o, P.TINTA, .0024, 1, "linea").thickness_vertex_group = .05; return o


def construir(peinado, cara, r, color):
    """Objetos del pelo, colgados del hueso de la cabeza."""
    e = PEINADOS[peinado]
    if not e: return []
    Lm = laminas(); o, w = cascara(e, cara, Lm); atributos(o, w, Lm); o.data.materials.append(material(Lm, color)); T.linea(o, P.TINTA, .0026, 1); o.data.materials[1] = material(Lm, color, True); os_ = [o, puntas(e, o, color)]
    for q in os_: q.visible_shadow = False; CA.al_cuerpo(q, r)
    return os_
