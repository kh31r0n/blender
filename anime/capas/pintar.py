"""Busto calvo pintado: la malla ajustada de calva.py con el tono y la tinta de los dibujos proyectados desde sus tres cámaras.

    blender -b --factory-startup -P capas/pintar.py -- --malla construido/calva.npz --blend Jesus_calvo.blend

El tono pintado es el del dibujo con su sol. Con otro sol cambia lo que cambia la luz (control «Luz viva» del material). La tinta no cambia.
"""
import json, math, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [AQUI, ANIME, os.path.join(ANIME, "medidas")]
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import cabeza as K, tema_anime as T, calva as CA, comparar_cara as CC
from tema_anime import G

SOL_REF = Vector((-.62, -.66, .52)).normalized()   # de dónde viene la luz del dibujo
PIEL, TINTA = K.PIEL, K.TINTA
CORTE_Z, CORTE_X = 1.30, .30
# el mismo punto de la cara en los tres dibujos: alinea A y B con el de frente
PARES = [((192.4, 296.6), (809.4, 321.4), (1221.6, 292.4)), ((248, 303), (864.4, 320.6), (1260, 304)), ((225, 298), (844, 320), (1243, 299)), ((365.6, 296), (940, 292.4), (1367.6, 303)), ((310, 303), (910, 314), (1312, 307)), ((334, 298), (925, 305), (1333, 304)),
         ((251, 365), (876, 379), None), ((307.6, 365), None, (1302, 366)), ((280, 383), (906, 392.4), (1268, 381)), ((238, 412), (855, 426.4), (1252, 408)), ((322, 411), (917.4, 412.4), (1323.6, 415)), ((281, 413.6), (903, 420), (1274, 413)), ((279, 429), (897, 435), (1279, 428.5)),
         ((261, 581), (848, 574), None), ((263.5, 597.6), (864, 592), (1282, 592)), ((297.5, 595), (882, 586), (1311, 597.6)), ((297, 572), None, (1318.6, 581))]


def busto(ruta):
    """Malla subdividida del busto, en metros."""
    D = np.load(ruta); F = [tuple(int(i) for i in f if i >= 0) for f in D["f"]]; me = bpy.data.meshes.new("Busto"); me.from_pydata(D["v"].tolist(), [], F); bm = bmesh.new(); bm.from_mesh(me)
    for co, no in (((0, 0, CORTE_Z), (0, 0, -1)), ((CORTE_X, 0, 0), (1, 0, 0)), ((-CORTE_X, 0, 0), (-1, 0, 0))): bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=co, plane_no=no, clear_outer=True)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("Busto", me); bpy.context.scene.collection.objects.link(o); q = o.modifiers.new("s", "SUBSURF"); q.levels = 2; dg = bpy.context.evaluated_depsgraph_get(); n = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = n; bpy.data.meshes.remove(me); n.name = "Busto"; n.polygons.foreach_set("use_smooth", [True] * len(n.polygons)); return o


def leer(p): im = bpy.data.images.load(p, check_existing=True); im.alpha_mode = "CHANNEL_PACKED"; im.colorspace_settings.name = "Non-Color"; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return im, a.reshape(h, w, 4)[::-1]


def proyectar(o, carpeta):
    """UV y pesos de cada dibujo por vértice, y el tono de fondo donde ningún dibujo llega."""
    me = o.data; n = len(me.vertices); P = np.empty(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); N = np.empty(n * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); Q = CA.a_q(P); Nq = np.stack([N[:, 0], -N[:, 2], -N[:, 1]], 1); cam = CA.camaras()
    b = BVHTree.FromPolygons([Vector(p) for p in Q], [tuple(p.vertices) for p in me.polygons]); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); gr = np.bincount(E.ravel(), minlength=n)
    def suave(x, k):
        for _ in range(k): x = .5 * x + .5 * (np.bincount(E[:, 0], x[E[:, 1]], n) + np.bincount(E[:, 1], x[E[:, 0]], n)) / np.maximum(gr, 1)
        return x
    sF, MF, tF = cam["F"]; ancla = []
    for f, *_ in PARES: ro = MF.T @ np.array([(f[0] - tF[0]) / sF, (f[1] - tF[1]) / sF, 500.]); h = b.ray_cast(Vector(ro), Vector(-MF[2]))[0]; ancla.append(np.array(h))
    W, WT, RO, DE, PE, TR, LV, uv, im = {}, {}, {}, {}, {}, {}, {}, {}, {}; borra = (Q[:, 1] < 128) | ((np.abs(Q[:, 0]) < 72) & (Q[:, 1] < 262))
    for j, v in enumerate("FAB"):
        s, M, t = cam[v]; x0, y0, w, h = CC.VISTAS[v]; p = s * Q @ M.T[:, :2] + t; im[v], a = leer(os.path.join(carpeta, f"calva_{v}.png"))
        if v != "F":
            pr = [(q, np.array(c[j]) - (s * M[:2] @ q + t)) for q, c in zip(ancla, PARES) if c[j]]; C2 = np.array([s * M[:2] @ q + t for q, _ in pr]); r = np.array([d for _, d in pr]); print("PINTA", v, "ajuste medio/máximo (px)", np.hypot(*r.T).mean().round(1), np.hypot(*r.T).max().round(1)); k = np.exp(-((p[:, None] - C2[None]) ** 2).sum(2) / (2 * 24 ** 2)); p = p + (k @ r) / (k.sum(1, keepdims=True) + .35)
        fr = Nq @ M[2]; vis = np.array([fr[i] > .02 and b.ray_cast(Vector(Q[i] + Nq[i] * .8 + M[2] * .8), Vector(M[2]), 600)[0] is None for i in range(n)], float); u = np.stack([(p[:, 0] - x0) / w, 1 - (p[:, 1] - y0) / h], 1); uv[v] = u
        H, Wd = a.shape[:2]; ix = np.clip((u[:, 0] * Wd).astype(int), 0, Wd - 1); iy = np.clip(((1 - u[:, 1]) * H).astype(int), 0, H - 1); bajo = CA.paso(Q[:, 1], 130, 160); roce = 1 - CA.paso(fr, .22 + .2 * bajo, .5 + .2 * bajo) * suave(vis, 1); den = (u > .004).all(1) & (u < .996).all(1); LV[v] = a[iy, ix, 0] * 255; WT[v] = suave(vis, 1) * np.clip(fr + .12, .02, 1) ** 4 * den; RO[v] = roce; DE[v] = den; PE[v] = 1 if v == "F" else 1 - CA.paso(Q[:, 1], 225, 250); TR[v] = np.array([-.92 < fr[i] < .35 and b.ray_cast(Vector(Q[i] + Nq[i] * .8 * CA.TRAZO), Vector(-M[2]), 700)[0] is not None for i in range(n)], float) * borra; TR[v] = np.maximum(TR[v], suave(TR[v], 1)); W[v] = suave(np.minimum(vis, suave(vis, 2)), 3) * np.clip(fr, 0, 1) ** 4 * a[iy, ix, 2] * den * (1.35 if v == "F" else 1.0) * (1 - CA.paso(np.abs(u[:, 0] - .5), .36, .44) * CA.paso(Q[:, 1], 150, 190))
    # tono de fondo: el que da de media el dibujo a esa inclinación respecto a su sol
    nl = N @ np.array(SOL_REF); tot = sum(W.values()); L = sum(W[v] * LV[v] for v in "FAB") / np.maximum(tot, 1e-6); bi = np.linspace(-1, 1, 15); med = [np.average(L[k], weights=tot[k]) if (k := (np.abs(nl - c) < .12) & (tot > .2)).sum() > 40 else np.nan for c in bi]; med = np.array(med); med = np.maximum.accumulate(np.interp(bi, bi[~np.isnan(med)], med[~np.isnan(med)])); print("PINTA tono por inclinación", med.round()); fondo = suave(np.interp(nl, bi, med), 6); fijo = CA.paso(tot, .03, .15)
    for _ in range(140): fondo = suave(fondo * (1 - fijo) + L * fijo, 1)   # el tono pintado se extiende hacia la nuca
    X = np.stack([W[v] for v in "FAB"], 1) ** 3; w0 = 3e-5; pes = X * np.stack([PE[v] * np.ones(n) for v in "FAB"], 1); tin, roc, dent = (np.stack([q[v] for v in "FAB"], 1) for q in (WT, RO, DE)); tin = (tin * np.stack([PE[v] * np.ones(n) for v in "FAB"], 1)) ** 2
    li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
    for j, v in enumerate("FAB"):
        me.uv_layers.new(name=f"Dibujo {v}").data.foreach_set("uv", uv[v][li].astype(np.float32).ravel())
    # EEVEE admite pocos atributos por material: van de tres en tres (F, A, B)
    for nom, a in (("peso", pes), ("peso_tinta", tin), ("roce", roc), ("dentro", dent), ("detras", np.stack([TR[v] for v in "FAB"], 1)), ("fondo", np.stack([fondo, np.full(n, w0), np.zeros(n)], 1))): me.attributes.new(nom, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.astype(np.float32).ravel())
    return im


def rampa_piel(g, L):
    """Luminosidad del dibujo -> color de la gama."""
    a_s = lambda c: [12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c[:3]]; a_l = lambda c: [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]; lum = lambda c: 255 * (np.array(a_s(c)) @ [.3, .59, .11]); par = [T.tono(PIEL, "Sombra", .93), T.tono(PIEL, "Sombra"), T.tono(PIEL, "Medio"), T.tono(PIEL), T.tono(PIEL, "Claro"), [x + (y - x) * .4 for x, y in zip(T.tono(PIEL, "Claro", 1.12), T.tono("Crema cálida"))]]; pts = []
    for a, b in zip(par, par[1:]):
        for k in ((0, .33, .67) if lum(b) - lum(a) > 30 else (0,)): c = [x + (y - x) * k for x, y in zip(a_s(a), a_s(b))]; pts.append((float(np.array(c) @ [.3, .59, .11]), (*a_l(c), 1)))
    pts.append((lum(par[-1]) / 255, (*par[-1][:3], 1))); r = g.n("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < len(pts): e.new(.5)
    for q, (x, c) in zip(e, pts): q.position = x; q.color = c
    g.con(L, r.inputs[0]); return r.outputs[0]


def material(im):
    m = bpy.data.materials.new("Piel pintada"); g = G(arbol=m.node_tree); at = {n: dict(zip("FAB", g.xyz(g.n("ShaderNodeAttribute", attribute_name=n).outputs["Vector"]))) for n in ("peso", "peso_tinta", "roce", "dentro", "fondo")}; vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); eje = {v: CA.camaras()[v][1][2] for v in "FAB"}
    # manda el dibujo más parecido a la vista: mucho en la tinta (45), poco en el tono (14)
    cos = {v: g.vm("DOT_PRODUCT", vt.outputs[0], (e[0], -e[2], -e[1])) for v, e in eje.items()}; may = g.m("MAXIMUM", g.m("MAXIMUM", cos["F"], cos["A"]), cos["B"]); f0 = at["fondo"]["A"]; L, dl, tin, den = g.por(g.por(at["fondo"]["F"], 1 / 255), f0), f0, 0, 1e-9
    for v in "FAB":
        t = g.n("ShaderNodeTexImage", image=im[v], extension="EXTEND", interpolation="Cubic"); g.con(g.n("ShaderNodeUVMap", uv_map=f"Dibujo {v}").outputs[0], t.inputs[0]); r, ve, _ = g.rgb(t.outputs[0]); d = g.resta(cos[v], may)
        ce = g.rampa(cos[v], .985, .9975)   # cerca de la cámara del dibujo la proyección es exacta: vale en todo lo que se ve
        k = g.por(g.mezcla(ce, at["peso"][v], at["dentro"][v]), g.m("EXPONENT", g.por(d, 14))); L, dl = g.suma(L, g.por(r, k)), g.suma(dl, k)
        k = g.por(g.mezcla(ce, at["peso_tinta"][v], at["dentro"][v]), g.m("EXPONENT", g.por(d, 45))); tin, den = g.suma(tin, g.por(g.suma(g.por(ve, g.resta(1, g.por(at["roce"][v], g.resta(1, ce)))), g.por(t.outputs[1], ce)), k)), g.suma(den, k)
    L = g.m("DIVIDE", L, dl)
    c = g.n("ShaderNodeValue", name="Luz viva", label="Luz viva"); c.outputs[0].default_value = 1.0; d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); viva = g.rgb(s.outputs[0])[0]; nor = g.n("ShaderNodeNewGeometry").outputs["Normal"]
    ref = g.por(g.m("MAXIMUM", g.vm("DOT_PRODUCT", nor, tuple(SOL_REF)), 0), T.SOL / math.pi); dif = g.resta(g.m("MINIMUM", viva, 1), g.m("MINIMUM", ref, 1)); L = g.m("MINIMUM", g.m("MAXIMUM", g.suma(L, g.por(g.por(dif, c.outputs[0]), .22)), .41), .87)
    piel = rampa_piel(g, L); fu = g.n("ShaderNodeValue", name="Tinta", label="Tinta"); fu.outputs[0].default_value = 1.0; tin = g.por(g.m("DIVIDE", tin, den), fu.outputs[0]); piel = g.mezcla(g.rampa(tin, .02, .42), piel, T.tono(PIEL, "Sombra", .62)); T._sale(g, g.mezcla(g.rampa(tin, .30, .85), piel, LINEA())); m["gama"] = f"{PIEL}, {TINTA}"; m.diffuse_color = T.lin_de(PIEL); return m


LINEA = lambda: T.tono(TINTA, "Medio", .72)   # la línea del dibujo mide 56-74 / 18-43 / 3-29


def pestana(sup, k=1.0):
    """Pestaña con el rabillo en punta y la cuña gruesa de fuera, medida en el dibujo de frente."""
    x, y = np.array(sup).T; g = K.curva(K._PES, x) * k; a, b = list(zip(x, y - g)), list(zip(x, y + .5)); k_ = int((x < 81.2).sum()); z = y[-1]   # el gancho de abajo vuelve hacia dentro antes del rabillo
    return [(30.0, y[0] + 1.2)] + a[:k_] + [(82.0, z - 6.9), (84.0, z - 5.6), (86.4, z - 4.0), (88.6, z - 2.4)], [(30.2, y[0] + 2.0)] + b[:k_] + [(80.1, z + 3.4), (82.6, z + 1.5), (85.6, z - .5), (88.7, z - 2.0)]


def pliegues(o, os_):
    """El pliegue del párpado, medido en el dibujo: sigue de cerca a la pestaña y acaba en punta a los dos lados."""
    cara = K.Cara(o); quita = [q for q in os_ if q.name.startswith("Pliegue")]; mat = quita[0].data.materials[0]; ojo = {"Base": K._parpado(), "parpadeo": K._parpado(cierra=1), "ojos_alegres": K._parpado(alegre=1), "ojos_abiertos": K._parpado(abre=1)}; os_ = [q for q in os_ if q not in quita]; X, Y = np.array([(29.2, -8.9), (33.2, -11.1), (39.7, -13.5), (47.8, -15.5), (58.3, -16.5), (68, -16.1), (76.1, -14.3), (82.6, -11.5)]).T
    for q in quita: bpy.data.objects.remove(q)
    def f(v, s): q = np.array(v[0]); return tuple([(s * a, b) for a, b in l] for l in K.trazo(list(zip(X, Y + .55 * (np.interp(X, *q.T) - np.interp(X, q[:, 0], K.curva(K._SUP, q[:, 0]))))), 1.35, 48))
    for L, s in (("L", 1), ("R", -1)): os_.append(K.tira(f"Pliegue del ojo.{L}", cara, f(ojo["Base"], s), mat, 1.6, 1, {k: f(v, s) for k, v in ojo.items() if k != "Base"}))
    return os_


def surcos(me):
    """1 en el fondo de los pliegues de la malla, donde el contorno asomaría en picos."""
    n = len(me.vertices); P = np.empty(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); N = np.empty(n * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", E); a, b = E.reshape(-1, 2).T; gr = np.bincount(E, minlength=n); l = np.linalg.norm(P[a] - P[b], axis=1); su = lambda x, y: np.bincount(a, x, n) + np.bincount(b, y, n)
    L = np.stack([su(P[b, k], P[a, k]) for k in range(3)], 1) / gr[:, None] - P; c = (L * N).sum(1) / (su(l, l) / gr); return CA.paso((c + su(c[b], c[a]) / gr) / 2, .10, .22)


def medidas_del_ojo():
    t = K._t; K._SUP = t((31.5, 4), (34, .8), (37, -2.4), (40, -4.6), (45, -6), (55, -6.6), (66, -7), (72, -6.2), (78, -4.1), (84, -.4)); K._INF = t((31.5, 4.4), (36, 8.2), (42, 10.3), (54, 10.6), (66, 10.6), (72, 8.8), (78, 5.2), (84, .2)); K._PES = t((31.5, 1.2), (34, 2.6), (37, 3.8), (42, 4.6), (55, 4.9), (66, 4.3), (72, 4.5), (84, 4.9)); K._pestana = pestana; K.material_ojo = material_ojo


def material_ojo(lado, iris=K.IRIS):
    """Blanco limpio con la sombra suave del párpado, e iris castaño oscuro que aclara hacia abajo."""
    U = K.U; m = bpy.data.materials.new(f"Ojo {'L' if lado > 0 else 'R'}"); g = G(arbol=m.node_tree); x, _, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); ob = lambda n: g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"]; px = 1 / U
    ex, ey = g.resta(g.por(x, px), g.suma(lado * K.OJO, g.por(ob("mirada_x"), 11))), g.resta(g.por(g.resta(K.OJO_Z, z), px), g.por(ob("mirada_y"), -7)); v = g.por(g.resta(1, g.xyz(g.n("ShaderNodeUVMap").outputs[0])[1]), g.n("ShaderNodeAttribute", attribute_name="grueso").outputs["Fac"])
    r = lambda cx, cy, rx, ry: g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(ex, cx), rx), g.m("DIVIDE", g.resta(ey, cy), ry), 0)); dentro = lambda q, b=.05: g.rampa(q, 1 + b, 1 - b); tinta = T.tono(TINTA, "Sombra", .55); t = lambda c, o: T.tono(iris, c, o)
    c = g.mezcla(g.por(g.rampa(v, 5.0, 3.6), .8), g.mezcla(.6, T.tono("Crema cálida"), T.tono("Nieve lila")), g.mezcla(.25, T.tono("Gris piedra"), T.tono(PIEL, "Medio"))); q = r(0, 0, K.RIX, K.RIY)
    ir = g.mezcla(g.rampa(ey, -3, 8), t("Medio", .30), t("Sol", .62)); ir = g.mezcla(g.por(dentro(r(.5, 7.0, 6.2, 3.4), .5), .7), ir, t("Sol", .92)); ir = g.mezcla(g.por(g.rampa(g.ruido(g.vec(g.por(g.m("ARCTAN2", ex, ey), 6), 0, lado), 1), .5, .68), .2), ir, t("Medio", .6)); ir = g.mezcla(g.rampa(v, 6.5, 2.5), ir, t("Sombra", .7)); ir = g.mezcla(g.rampa(q, .80, .95), ir, tinta); ir = g.mezcla(dentro(r(0, -1.4, 4.6, 5.0), .12), ir, tinta)
    c = g.mezcla(dentro(q, .04), c, ir); c = g.mezcla(dentro(r(-5.6, -3.6, 3.0, 2.5), .14), c, T.tono("Nieve lila")); c = g.mezcla(g.por(dentro(r(4.2, 5.2, 1.5, 1.3), .4), .35), c, T.tono("Durazno")); T._sale(g, c); m["gama"] = f"Crema cálida, Gris piedra, {PIEL}, {iris}, {TINTA}, Nieve lila, Durazno"; return m


def contorno(m):
    """Línea de la malla. Desde la cámara de un dibujo solo deja la silueta: las líneas interiores las pone su lámina."""
    m.node_tree.nodes.clear(); g = G(arbol=m.node_tree); e = g.n("ShaderNodeEmission"); e.inputs[0].default_value = LINEA(); sal = g.n("ShaderNodeOutputMaterial"); at = g.xyz(g.n("ShaderNodeAttribute", attribute_name="detras").outputs["Vector"]); vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); q = 0
    for j, v in enumerate("FAB"): a = CA.camaras()[v][1][2]; q = g.m("MAXIMUM", q, g.por(g.rampa(g.vm("DOT_PRODUCT", vt.outputs[0], (a[0], -a[2], -a[1])), .985, .9975), g.rampa(at[j], .10, .35)))
    mx = g.n("ShaderNodeMixShader"); g.con(q, mx.inputs[0]); g.con(e.outputs[0], mx.inputs[1]); g.con(g.n("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[2]); g.con(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "DITHERED"; m["gama"] = TINTA


def hueso():
    """Un hueso «cabeza» en el sitio del esqueleto, para las expresiones."""
    a = bpy.data.armatures.new("Control"); r = bpy.data.objects.new("Control", a); bpy.context.scene.collection.objects.link(r); bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); e = a.edit_bones.new("cabeza"); e.head, e.tail = (0, .008, 1.468), (0, .008, 1.72); bpy.ops.object.mode_set(mode="OBJECT"); r.hide_render = True; return r


def construir(malla, carpeta):
    global OREJA; o = busto(malla); q = np.load(malla); k = (np.abs(q["v0"][:, 0]) > .0795) & (q["v0"][:, 2] > 1.50) & (q["v0"][:, 2] < 1.60); e = q["v"][k]; a, b = e.min(0), e.max(0); OREJA = ((a[1] + b[1]) / 2, (a[2] + b[2]) / 2, (b[1] - a[1]) / 2, (b[2] - a[2]) / 2); print("PINTA oreja", np.round(OREJA, 4)); im = proyectar(o, carpeta); o.data.materials.append(material(im)); o.visible_shadow = False   # las sombras del rostro ya están pintadas
    gr = o.vertex_groups.new(name="Contorno"); P = np.array([v.co for v in o.data.vertices]); Q = CA.a_q(P); boca = CA.paso(np.hypot(Q[:, 0] / 58, (Q[:, 1] - 116) / 17), 1.15, .9) * (Q[:, 2] > -30); ab = np.array([v.normal[2] for v in o.data.vertices]); nar = CA.paso(np.hypot((np.abs(Q[:, 0]) - 20) / 15, (Q[:, 1] - 84) / 14), 1.15, .55) * CA.paso(Q[:, 2], -25, 0); r_ = np.hypot((P[:, 1] - OREJA[0]) / OREJA[2] / (1 - .4 * CA.paso(OREJA[1] - P[:, 2], .0, OREJA[3])), (P[:, 2] - OREJA[1]) / OREJA[3]); ore = CA.paso(r_, .66, .50) * (np.abs(Q[:, 0]) > 112); lob = CA.paso(np.sqrt(((np.abs(Q[:, 0]) - 105) / 8) ** 2 + ((Q[:, 1] - 45) / 16) ** 2 + ((Q[:, 2] + 104) / 8) ** 2), 1.2, .8); ojo = np.exp(-(((np.abs(Q[:, 0]) - 57) / 38) ** 2 + ((Q[:, 1]) / 20) ** 2) ** 2) * (Q[:, 2] > -40) * (np.abs(Q[:, 0]) < 84); w = np.clip(1 - np.maximum.reduce([ojo, ore, nar, lob, surcos(o.data)]), .0, 1)
    for i, x in enumerate(w): gr.add([i], float(x), "REPLACE")
    T.linea(o, TINTA, CA.TRAZO * K.U, 1, "Contorno").thickness_vertex_group = .02; contorno(o.data.materials[-1]); medidas_del_ojo(); tz, K.TRAZOS = K.TRAZOS, (); os_ = K.rasgos(o); K.TRAZOS = tz; os_ = pliegues(o, os_)
    for q in [q for q in os_ if q.name.startswith(("Ceja", "Labio"))]: os_.remove(q); bpy.data.objects.remove(q)
    fina = bpy.data.materials.new("Línea del párpado"); gg = G(arbol=fina.node_tree); T._sale(gg, LINEA()); fina["gama"] = TINTA; fina.diffuse_color = LINEA()
    for q in os_:
        if q.name.startswith(("Pliegue", "Párpado")): q.data.materials[0] = fina
    r = hueso(); K.controlar(r, os_); return o, os_, r


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; op = lambda n, d: os.path.abspath(A[A.index(n) + 1]) if n in A else d; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); construir(op("--malla", os.path.join(ANIME, "construido/calva.npz")), op("--laminas", os.path.join(AQUI, "laminas"))); T.sol(SOL_REF); sc = bpy.context.scene; T.render(sc, 1080, 1350, 32); CC.camara("F", 2); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=op("--blend", None), compress=True); print("PINTA guardado", round(time.time() - t, 1), "s")
