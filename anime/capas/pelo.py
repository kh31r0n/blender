"""Pelo, barba y cejas sobre la cabeza calva, cada cosa en su objeto, pintados con los seis dibujos.

    blender -b --factory-startup -P capas/pelo.py -- --calva Jesus_calvo.blend --melena construido/melena.npz --blend Jesus_cabeza.blend

El tono pintado es el del dibujo con su sol, igual que en la piel. La línea de cada mechón es de la malla.
"""
import json, math, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [AQUI, ANIME, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
from mathutils import Vector
import cabeza as K, tema_anime as T, calva as CA, pintar as PI, vistas as V, peinar as PE, barba as BA, melena as ME, imagen as I
from tema_anime import G

VISTAS = "FABCND"; LINEA = lambda: T.tono(PI.TINTA, "Sombra", .95); paso = CA.paso


def rejilla(Q, cierra=True):
    """Caras de una pieza de secciones cerradas."""
    a, s = Q.shape[:2]; i = np.arange(a - 1)[:, None] * s + np.arange(s); j = np.arange(a - 1)[:, None] * s + (np.arange(s) + 1) % s; return np.stack([i, j, j + s, i + s], -1).reshape(-1, 4).tolist() + [list(range(s))[::-1], list(range((a - 1) * s, a * s))]


class Pieza:
    """Una malla en los ejes del dibujo, con lo que hace falta para pintarla."""
    def __init__(s, nombre, P, F, base, tinta=1.0, linea=1.0): s.nombre, s.P, s.F = nombre, np.asarray(P, float), [tuple(int(i) for i in f) for f in F]; n = len(s.P); s.base, s.tinta, s.linea = (np.broadcast_to(np.asarray(x, float), n).copy() for x in (base, tinta, linea))


def capa_(capa):
    O, D, uv = PE.capa_cerrada(capa); nu, nv = O.shape[:2]; f = ME.caras(nu, nv); k = nu * nv; bo = list(np.r_[np.arange(nv)[::-1], np.arange(1, nu) * nv, (nu - 1) * nv + np.arange(1, nv), np.arange(nu - 2, 0, -1) * nv + nv - 1]); F = f.tolist() + (f[:, ::-1] + k).tolist() + [(a, b, b + k, a + k) for a, b in zip(bo, bo[1:] + bo[:1])]; fino = 1 - paso(uv[..., 1], .72, .86).ravel(); return Pieza("Melena", np.r_[O.reshape(-1, 3), D.reshape(-1, 3)], F, np.r_[np.full(k, 1.0), np.full(k, .92)], 1.0, np.r_[fino, fino] * np.tile(.12 + .88 * paso(uv[..., 1], .01, .06).ravel(), 2))   # en la raya la sombra la pone la pintura


def vetas(Q, uv, tono, i):
    """Tono propio de un mechón suelto (0-255): claro al centro, vetas a lo largo, brillo a media caída y punta oscura, como en el dibujo."""
    n, m = Q.shape[:2]; c, t = uv[..., 0], uv[..., 1]; an = 2 * np.pi * np.arange(m) / m; cen = 1 - np.abs(2 * c - 1); f = i * 2.399; veta = lambda k, g: .5 + .5 * np.sin(2 * np.pi * k * c + f * g + 2.2 * t * (1 if i % 2 else -1)); banda = np.exp(-((t - .60 - .05 * np.sin(f)) / .15) ** 2)
    L = 50 + 48 * tono + 10 * cen - 10 * paso(cen, .45, .05) + 40 * banda * paso(veta(2.6, 1), .55, .85) * paso(cen, .1, .5) - 15 * paso(veta(1.9, 1.7), .70, .92) - 13 * paso(t, .80, 1); return np.where(np.sin(an)[None] < -.05, L - 14, L).ravel()


def mechones(capa, piel):
    """Todos los mechones en una malla."""
    P, F, b, l, k, L, pe = [], [], [], [], 0, [], []
    for nom, Q, uv, w, tono, li in PE.piezas(capa, piel):
        f = rejilla(Q); F += [tuple(i + k for i in c) for c in f]; n = Q.shape[0] * Q.shape[1]; P.append(Q.reshape(-1, 3)); k += n; L.append(vetas(Q, uv, tono, len(L))); pe.append(np.repeat(li, Q.shape[1]) * (.25 if nom.split(".")[0] in ("nuca", "nuca corta", "espalda", "esquina") else 1.6)); b.append(np.full(n, .80 if tono < .36 else 1.0)); l.append(np.clip(np.repeat(w / max(w.max(), 1e-6), Q.shape[1]) * 2.4, .35, 1) * np.repeat(li, Q.shape[1]))
    pz = Pieza("Mechones", np.concatenate(P), F, np.concatenate(b), .0, np.concatenate(l)); pz.propio = np.concatenate(L), np.concatenate(pe); return pz


def casquete(Q, N, caras, laminas):
    """El pelo pegado al cráneo que se ve en sombra bajo la raya, detrás de las orejas y en la nuca."""
    dF, dA, dB = (BA.distancia(laminas, v, Q, 2) for v in "FAB"); k = paso(np.abs(Q[:, 0]), 40, 85); lado = np.where(Q[:, 0] < 0, dA, dB); d = dF * (1 - k) + np.minimum(dF, lado) * k; d = np.where(Q[:, 1] < -170, 21, d - 2.5 * paso(Q[:, 1], -128, -110)); a, b, c, e = OREJA; r = np.hypot((Q[:, 2] - a) / c, (Q[:, 1] - b) / e); atras = np.minimum(118 + 22 * paso(Q[:, 2], -150, -215) - Q[:, 1], (r - 1.12) * 25); m = paso(Q[:, 2], -100, -118); d = d * (1 - m) + atras * m; d = np.where((Q[:, 1] > -20) & (Q[:, 2] > -112), -9, d); util = (Q[:, 1] < 150) & (np.abs(Q[:, 0]) < 150)
    F = np.array([c for c in caras if len(c) == 4 and util[list(c)].all()]); (P, n, dd), f = BA.recorta(Q + N * 1.6, d, [N, d], F); return Pieza("Pelo de debajo", P - n * (1.4 * (1 - paso(dd, 0, 5)))[:, None], f, .62 + .38 * paso(P[:, 2], -110, -60), 1.0, 0.0)


def pintar(pz, o, laminas, tapa, solo=None, tope=1.0):
    """Atributos de cada vértice: en qué punto de cada dibujo cae, cuánto pesa y el tono donde ningún dibujo llega."""
    me = o.data; n = len(me.vertices); Q = pz.P; N = np.empty(n * 3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); Nq = np.stack([N[:, 0], -N[:, 2], -N[:, 1]], 1); cam = V.camaras(); E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); gr = np.maximum(np.bincount(E.ravel(), minlength=n), 1)
    def suave(x, k):
        for _ in range(k): x = .5 * x + .5 * (np.bincount(E[:, 0], x[E[:, 1]], n) + np.bincount(E[:, 1], x[E[:, 0]], n)) / gr
        return x
    can = 3 if pz.nombre.startswith(("Barba", "Ceja")) else 2; W, TI, UV, LV = {}, {}, {}, {}
    for v in VISTAS:
        s, M, t = cam[v]; x0, y0, w, h = V.HOJA[v][1]; p = (s * Q @ M.T[:, :2] + t - [x0, y0]) / [w, h]; UV[v] = np.stack([p[:, 0], 1 - p[:, 1]], 1); den = (p > .003).all(1) & (p < .997).all(1); fr = Nq @ M[2]
        if can == 3 and v in "CND": W[v] = TI[v] = np.zeros(n); LV[v] = np.zeros(n); continue
        vis = np.array([fr[i] > .0 and tapa.ray_cast(Vector(Q[i] + Nq[i] * 1.0 + M[2] * 1.5), Vector(M[2]), 700)[0] is None for i in range(n)], float); a = laminas[v]; d = BA.distancia(laminas, v, Q, can); LV[v] = I.muestrea(a[..., 0], p[:, 0] * w * 4 + 1.5, p[:, 1] * h * 4 + 1.5) * 255; W[v] = suave(vis, 2) * np.clip(fr + .1, 0, 1) ** 3 * den * paso(d, -3, 2.5) * (.8 if v in "CND" else 1); TI[v] = suave(vis, 1) * np.clip(fr + .1, 0, 1) ** 4 * den * (paso(d, -1.5, 0) if pz.nombre.startswith("Ceja") else (paso(d, 5, 9) if pz.nombre == "Barba" else paso(d, 4.0, 7.5))) * pz.tinta
    tot = sum(W.values()); L = sum(W[v] * LV[v] for v in VISTAS) / np.maximum(tot, 1e-6); fijo = paso(tot, .01, .08); fondo = np.where(fijo > .5, L, 62.0)
    for _ in range(90): fondo = suave(fondo * (1 - fijo) + L * fijo, 1)
    X = np.stack([W[v] for v in VISTAS], 1) ** 2; Y = np.stack([TI[v] for v in VISTAS], 1) ** 2; pon = lambda nom, a: me.attributes.new(nom, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.astype(np.float32).ravel())
    for j, v in enumerate(VISTAS): pon(f"dibujo_{v}", np.c_[UV[v], X[:, j]])
    pon("tinta_1", Y[:, :3]); pon("tinta_2", Y[:, 3:]); propio, pf = getattr(pz, "propio", (fondo, np.zeros(n))); pf = np.clip(pf, 0, 1.6); q = np.clip(pf * 4, 0, 1); pon("fondo", np.c_[fondo * (1 - q) + propio * q, pz.base, pf]); print("PELO", pz.nombre, n, "vértices; con dibujo", round(float((tot > .05).mean()), 2))


def rampa(g, L):
    """Luminosidad del dibujo -> castaño de la gama (los mismos valores medidos en el dibujo)."""
    a_s = lambda c: [12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c[:3]]; a_l = lambda c: [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]; P = K.PELO; par = [T.tono(P, "Sombra", .5), T.tono(P, "Sombra", .7), T.tono(P, "Sombra"), T.tono(P, "Medio"), T.tono(P, "Sol"), T.tono(P, "Claro"), T.tono(P, "Claro", 1.35)]; S = [a_s(c) for c in par]; S.insert(4, [(x + y) / 2 for x, y in zip(S[3], S[4])]); r = g.n("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < len(S): e.new(.5)
    for q, c in zip(e, S): q.position = float(np.array(c) @ [.3, .59, .11]); q.color = (*a_l(c), 1)
    g.con(L, r.inputs[0]); return r.outputs[0]


def material(im, nombre, luz=.20, tinta=(.25, .8)):
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); at = lambda n: g.xyz(g.n("ShaderNodeAttribute", attribute_name=n).outputs["Vector"]); vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); nor = g.n("ShaderNodeNewGeometry"); g.con(nor.outputs["Incoming"], vt.inputs[0]); cam = V.camaras(); eje = {v: cam[v][1][2] for v in VISTAS}; cos = {v: g.vm("DOT_PRODUCT", vt.outputs[0], (e[0], -e[2], -e[1])) for v, e in eje.items()}; may = cos["F"]
    for v in VISTAS[1:]: may = g.m("MAXIMUM", may, cos[v])
    fon, base, pf = at("fondo"); f0 = g.suma(pf, 4e-5); L, dl, tin, den = g.por(g.por(fon, 1 / 255), f0), f0, 0, 1e-5; ti = dict(zip(VISTAS, (*at("tinta_1"), *at("tinta_2"))))
    for v in VISTAS:
        x, y, w = at(f"dibujo_{v}"); t = g.n("ShaderNodeTexImage", image=im[v], extension="EXTEND", interpolation="Cubic"); g.con(g.vec(x, y, 0), t.inputs[0]); r, ve, _ = g.rgb(t.outputs[0]); d = g.resta(cos[v], may); k = g.por(w, g.m("EXPONENT", g.por(d, 12))); L, dl = g.suma(L, g.por(r, k)), g.suma(dl, k); k = g.por(ti[v], g.m("EXPONENT", g.por(d, 40))); tin, den = g.suma(tin, g.por(ve, k)), g.suma(den, k)
    L = g.por(g.m("DIVIDE", L, dl), base); c = g.n("ShaderNodeValue", name="Luz viva", label="Luz viva"); c.outputs[0].default_value = 1.0; d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); viva = g.rgb(s.outputs[0])[0]
    ref = g.por(g.m("MAXIMUM", g.vm("DOT_PRODUCT", nor.outputs["Normal"], tuple(PI.SOL_REF)), 0), T.SOL / math.pi); dif = g.resta(g.m("MINIMUM", viva, 1), g.m("MINIMUM", ref, 1)); L = g.m("MINIMUM", g.m("MAXIMUM", g.suma(L, g.por(g.por(dif, c.outputs[0]), luz)), .09), .60); col = rampa(g, L); fu = g.n("ShaderNodeValue", name="Tinta", label="Tinta"); fu.outputs[0].default_value = 1.0; T._sale(g, g.mezcla(g.rampa(g.por(g.m("DIVIDE", tin, den), fu.outputs[0]), *tinta), col, LINEA())); m["gama"] = f"{K.PELO}, {PI.TINTA}"; m.diffuse_color = T.lin_de(K.PELO); return m


def objeto(pz, mat, grosor=1.0, fuera=None):
    me = bpy.data.meshes.new(pz.nombre); me.from_pydata(K.mundo(pz.P).tolist(), [], pz.F); me.polygons.foreach_set("use_smooth", [True] * len(pz.F)); me.update(); o = bpy.data.objects.new(pz.nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    if fuera is None:
        import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    else:   # superficie abierta: las normales miran hacia donde se pide
        N = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("normal", N); q = np.array([f.vertices[0] for f in me.polygons]); W = np.stack([fuera[:, 0], -fuera[:, 2], -fuera[:, 1]], 1)[q]
        if (N.reshape(-1, 3) * W).sum(1).mean() < 0: me.flip_normals()
    if grosor:
        g = o.vertex_groups.new(name="Contorno")
        for i, w in enumerate(pz.linea): g.add([i], float(np.clip(w, 0, 1)), "REPLACE")
        T.linea(o, PI.TINTA, CA.TRAZO * K.U * 1.12 * grosor, 1, "Contorno").thickness_vertex_group = .02; me.materials[-1] = linea_pelo()
    return o


def linea_pelo():
    """La línea del pelo, aparte de la de la piel."""
    m = bpy.data.materials.get("Línea del pelo")
    if m: return m
    m = bpy.data.materials.new("Línea del pelo"); g = G(arbol=m.node_tree); T._sale(g, LINEA()); m["gama"] = PI.TINTA; m.diffuse_color = LINEA(); m.use_backface_culling = m.use_backface_culling_shadow = m.use_backface_culling_lightprobe_volume = True; return m


# expresiones de las cejas en píxeles del dibujo: (x, y) -> (x, y), con x hacia la sien
MUEVE = {"cejas_arriba": lambda x, y: (x, y - 7 - 2 * paso(x, 40, 80)), "cejas_compasion": lambda x, y: (x + 1.0, y - 8 * (1 - paso(x, 20, 70)) + 2.0 * paso(x, 60, 100)), "cejas_firmes": lambda x, y: (x - 2.5 * (1 - paso(x, 20, 60)), y + 6 * (1 - paso(x, 20, 75)) - 1.5 * paso(x, 70, 100))}


def cejas(b, laminas, mat, tapa, r):
    os_ = []
    for lado, L in ((-1, "R"), (1, "L")):
        P, N, d, F, cl = BA.ceja(b, laminas, lado, MUEVE); pz = Pieza(f"Ceja.{L}", P, F, 1.0, 1.0, paso(d, -.5, 3)); o = objeto(pz, mat, 0, N); pintar(pz, o, laminas, tapa); o.shape_key_add(name="Base")
        for n, q in cl.items(): k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", K.mundo(q).astype(np.float32).ravel()); k.value = 0
        os_.append(o)
    return os_


FRENTE = "pelo_en_frente"; BAJA, CIERRA = 17.0, 8.0   # px del dibujo que baja la línea del pelo y que se cierran las cortinas con el control a 1


def tapa_frente(os_, b, r, piel, valor=1.0):
    """Clave de forma que baja el pelo sobre la frente. La pintura se mueve con él; la coronilla, el contorno de fuera y la cara no cambian. 0 = como en el dibujo."""
    hb = r.pose.bones["cabeza"]; hb[FRENTE] = valor; hb.id_properties_ui(FRENTE).update(min=0.0, max=1.5, soft_min=0.0, soft_max=1.5, description="Cuánto baja el pelo sobre la frente (0 = como en el dibujo)")
    def fondo(x, y): h = b.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)), 400)[0]; return np.nan if h is None else h[2]
    for o in os_:
        Q = CA.a_q(np.array([v.co for v in o.data.vertices])); x, y, z = Q.T; a = np.abs(x); d = paso(z, -100, -50)
        l = paso(a, 50, 80); dy = BAJA * d * paso(y, -198, -148) * (1 - paso(y, -75 - 27 * l, 5 - 42 * l)) * (1 - paso(a, 92, 135));   # a los lados se para antes de la ceja
        dx = -np.sign(x) * CIERRA * (1 - (o.name == "Pelo de debajo") * paso(y, -85, -60)) * d * paso(a, 42, 72) * (1 - paso(a, 105, 145)) * paso(y, -150, -108) * (1 - paso(y, -60, 0)); q = Q + np.stack([dx, dy, 0 * x], 1)
        pegado = o.name == "Pelo de debajo"
        for i in np.where(np.hypot(dx, dy) > .05)[0]:   # sigue el relieve de la frente
            c = fondo(*q[i, :2]) - fondo(*Q[i, :2])
            if c == c: li = 12 + 28 * pegado * (1 - paso(y[i], -105, -85)); q[i, 2] += np.clip(c, -li, li) * (1 - (not pegado) * .6 * paso(a[i], 48, 74) * (1 - paso(y[i], -100, -78)))   # arriba, las cortinas no se despegan de la frente
        if not pegado: m = np.where((np.hypot(dx, dy) > .05) & (np.abs(piel(Q, 2.0)).sum(1) == 0))[0]; q[m] += piel(q[m], 2.0)   # lo que estaba fuera de la piel sigue fuera
        if not o.data.shape_keys: o.shape_key_add(name="Base")
        k = o.shape_key_add(name=FRENTE, from_mix=False); k.slider_max = 1.5; k.data.foreach_set("co", K.mundo(q).astype(np.float32).ravel()); dr = k.driver_add("value").driver; dr.type = "SCRIPTED"; v = dr.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["cabeza"]["{FRENTE}"]'; dr.expression = "v"


def construir(calva, melena):
    global OREJA; t = time.time(); bpy.ops.wm.open_mainfile(filepath=calva); o = bpy.data.objects["Busto"]; r = bpy.data.objects["Control"]; me = o.data; Q = CA.a_q(np.array([v.co for v in me.vertices])); N = np.array([v.normal for v in me.vertices]); Nq = np.stack([N[:, 0], -N[:, 2], -N[:, 1]], 1); caras = [tuple(p.vertices) for p in me.polygons]; b = BA.bvh(Q, caras); im, lam = {}, {}
    for v in VISTAS: im[v], lam[v] = PI.leer(os.path.join(AQUI, "laminas", f"pelo_{v}.png"))
    ore = Q[(np.abs(Q[:, 0]) > 118) & (Q[:, 1] > -45) & (Q[:, 1] < 60)]; a, c = ore.min(0), ore.max(0); OREJA = ((a[2] + c[2]) / 2, (a[1] + c[1]) / 2, (c[2] - a[2]) / 2, (c[1] - a[1]) / 2); print("PELO oreja", np.round(OREJA)); capa = PE.Capa(melena); piel = PE.piel(os.path.join(ANIME, "construido/calva.npz")); pz = [capa_(capa), mechones(capa, piel), casquete(Q, Nq, caras, lam)]
    P, Nb, d, F = BA.barba(b, lam); pz.append(Pieza("Barba", P, F, 1.0, 1.0, .25 + .75 * paso(P[:, 1], 128, 160))); Nf = {"Barba": Nb, "Pelo de debajo": None}; todo, cc, k = [Q], list(caras), len(Q)
    for q in pz: todo.append(q.P); cc += [tuple(i + k for i in f) for f in q.F]; k += len(q.P)
    tapa = BA.bvh(np.concatenate(todo), cc); m = material(im, "Pelo pintado"); mb = material(im, "Barba pintada", .12, (.08, .55)); os_ = []
    for q in pz: x = objeto(q, mb if q.nombre == "Barba" else m, 0 if q.nombre == "Pelo de debajo" else 1.0, Nb if q.nombre == "Barba" else (q.P - [0, 0, -110] if q.nombre == "Pelo de debajo" else None)); pintar(q, x, lam, tapa); os_.append(x)
    ce = cejas(b, lam, mb, tapa, r); K.controlar(r, ce); tapa_frente([x for x in os_ if x.name != "Barba"], b, r, piel)
    for x in bpy.context.scene.objects:   # el busto y todas sus piezas cuelgan del mismo sitio: al mover o girar Control va todo junto
        if x.type == "MESH" and x.parent is None: x.parent = r; x.matrix_parent_inverse = r.matrix_world.inverted()
    for x in os_ + ce: x.visible_shadow = False
    print("PELO montado en", round(time.time() - t, 1), "s"); return os_ + ce


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; op = lambda n, d: os.path.abspath(A[A.index(n) + 1]) if n in A else os.path.join(ANIME, d); construir(op("--calva", "Jesus_calvo.blend"), op("--melena", "construido/melena.npz")); sal = op("--blend", "Jesus_cabeza_v2.blend"); [m.pack() for m in bpy.data.images if m.source == "FILE" and not m.packed_file]; bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True, relative_remap=True); print("PELO guardado", sal)
