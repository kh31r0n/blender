"""Une la cabeza aprobada (Jesus_cabeza_v2.blend) al cuerpo y la ropa de la v3, en un archivo nuevo.

    blender -b --factory-startup -P capas/unir.py -- --blend Jesus_anime_v5.blend [--cuerpo Jesus_anime_v3.blend] [--cabeza Jesus_cabeza_v2.blend]

La cabeza cuelga del hueso «cabeza» sin moverse de su sitio: los ojos y la escala ya coinciden con la imagen de cuerpo entero. El cuello y el escote son los del busto
pintado, amoldados por dentro de la túnica. El nodo «Cuello» los dobla entre la cabeza, el cuello y el pecho, y la mandíbula baja con la boca.
"""
import os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [ANIME, AQUI, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import jesus as J, poses, ropa, cabeza as K
from cabeza import paso, U, OJO_Y, OJO_Z

HUESO, PELO = "cabeza", ("Melena", "Mechones", "Pelo de debajo")
a_q = lambda P: np.stack([P[:, 0] / U, (OJO_Z - P[:, 2]) / U, (OJO_Y - P[:, 1]) / U], 1)   # del mundo a los píxeles del dibujo


def lee(o, clave=None): d = clave.data if clave else o.data.vertices; a = np.empty(len(d) * 3, np.float32); d.foreach_get("co", a); return a.reshape(-1, 3).astype(float)


def escribe(o, D):
    """Suma el desplazamiento D a la malla y a todas sus claves de forma."""
    for k in (o.data.shape_keys.key_blocks if o.data.shape_keys else [None]): (k.data if k else o.data.vertices).foreach_set("co", (lee(o, k) + D).astype(np.float32).ravel())
    if o.data.shape_keys: o.data.vertices.foreach_set("co", lee(o, o.data.shape_keys.key_blocks[0]).astype(np.float32).ravel())
    o.data.update()


# ---- quitar la cabeza vieja y traer la nueva --------------------------------------------------------------------
def traer(r, ruta):
    """Quita todo lo que colgaba de la cabeza de la v3 y trae las piezas nuevas, con sus controles en el esqueleto de Jesús."""
    for o in [o for o in bpy.data.objects if o.parent == r and o.parent_type == "BONE"]: bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    with bpy.data.libraries.load(ruta) as (de, a): a.objects = [n for n in de.objects if n not in ("Sol", "cámara")]
    os_ = [o for o in a.objects if o.type == "MESH"]; viejo = next(o for o in a.objects if o.type == "ARMATURE"); hb, hv = r.pose.bones[HUESO], viejo.pose.bones[HUESO]
    for k in hv.keys(): hb[k] = hv[k]; u = hv.id_properties_ui(k).as_dict(); hb.id_properties_ui(k).update(**{q: u[q] for q in ("min", "max", "soft_min", "soft_max", "description") if q in u})
    for o in os_:
        r.users_collection[0].objects.link(o); colgar(o, r, HUESO)
        for ad in (o.animation_data, o.data.shape_keys.animation_data if o.data.shape_keys else None):
            for d in (ad.drivers if ad else []):
                for v in d.driver.variables:
                    for t in v.targets: t.id = r
    bpy.data.objects.remove(viejo); return {o.name: o for o in os_}


def colgar(o, r, h): b = r.data.bones[h]; o.parent = r; o.parent_type = "BONE"; o.parent_bone = h; o.matrix_basis = Matrix(); o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()   # en reposo, sin mover


# ---- cuello ------------------------------------------------------------------------------------------------------
def pesos(Q):
    """Cuánto sigue cada punto de la piel a la cabeza, al cuello y al pecho. El corte va de la garganta a la nuca, por debajo de la mandíbula."""
    s = Q[:, 1] - (205 + (Q[:, 2] + 60) * .43); ca = 1 - paso(s, -5, 55); pe = paso(s, 30, 110); return ca, np.clip(1 - ca - pe, 0, 1), pe


def grupo_cuello():
    g = bpy.data.node_groups.new("Cuello", "GeometryNodeTree"); g.is_modifier = True; I = g.interface; I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); I.new_socket("Cuello", in_out="INPUT", socket_type="NodeSocketObject"); I.new_socket("Pecho", in_out="INPUT", socket_type="NodeSocketObject")
    n = lambda t, **k: (lambda x: ([setattr(x, a, b) for a, b in k.items()], x)[1])(g.nodes.new(t)); con = g.links.new; e, s, p, sp = n("NodeGroupInput"), n("NodeGroupOutput"), n("GeometryNodeInputPosition"), n("GeometryNodeSetPosition"); con(e.outputs["Geometry"], sp.inputs["Geometry"]); con(sp.outputs[0], s.inputs[0]); suma = None
    for c in ("Cuello", "Pecho"):
        ob = n("GeometryNodeObjectInfo", transform_space="RELATIVE"); con(e.outputs[c], ob.inputs["Object"]); t = n("FunctionNodeTransformPoint"); con(p.outputs[0], t.inputs[0]); con(ob.outputs["Transform"], t.inputs[1]); d = n("ShaderNodeVectorMath", operation="SUBTRACT"); con(t.outputs[0], d.inputs[0]); con(p.outputs[0], d.inputs[1])
        w = n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); w.inputs["Name"].default_value = f"sigue_{c.lower()}"; m = n("ShaderNodeVectorMath", operation="SCALE"); con(d.outputs[0], m.inputs[0]); con(w.outputs["Attribute"], m.inputs["Scale"])
        if suma is None: suma = m
        else: x = n("ShaderNodeVectorMath", operation="ADD"); con(suma.outputs[0], x.inputs[0]); con(m.outputs[0], x.inputs[1]); suma = x
    con(suma.outputs[0], sp.inputs["Offset"]); return g


def doblar(o, g, guias, cu, pe):
    """Pone el nodo «Cuello» justo después de las claves de forma, con los pesos en atributos."""
    for n, w in (("sigue_cuello", cu), ("sigue_pecho", pe)): o.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(w, np.float32))
    m = o.modifiers.new("Cuello", "NODES"); m.node_group = g
    for s in g.interface.items_tree:
        if s.in_out == "INPUT" and s.name in guias: getattr(m.properties.inputs, s.identifier).value = guias[s.name]
    o.modifiers.move(len(o.modifiers) - 1, 0); o.update_tag()


def amoldar(bu, cuerpo, Vt, Ft):
    """Baja las clavículas a su sitio de la imagen, asienta el pecho y los hombros sobre el cuerpo y los mete por dentro de la túnica. La cabeza no se toca."""
    P = lee(bu); F = [tuple(p.vertices) for p in bu.data.polygons]; ve = ropa.Vecinos(len(P), F); Q = a_q(P); ca, _, _ = pesos(Q); no = 1 - ca; z = P[:, 2]; ax = np.abs(P[:, 0]); X = P.copy()
    cae = np.where(P[:, 0] < 0, .042, .024)   # en la imagen, el hombro derecho está más caído que el del manto
    X[:, 2] -= no * np.maximum(.015 * paso(z, 1.435, 1.385), cae * paso(ax, .048, .095) * paso(z, 1.49, 1.45)) + no * np.clip(1.372 - z, 0, None) * .42   # el tramo liso bajo las clavículas se alarga hasta el fondo del escote
    V, Fc = ropa.datos(cuerpo); b = BVHTree.FromPolygons([Vector(v) for v in V], Fc); w = no * paso(X[:, 2], 1.425, 1.375) * (1 - paso(ax, .065, .10)); Y = X.copy()
    for i in np.nonzero(w > .001)[0]:
        q = b.find_nearest(Vector(X[i]))[0]
        if q is not None: Y[i] = X[i] + w[i] * (np.array(q) - X[i])
    D = ve.suave(Y - P, 25, .5); X = P + D * np.clip(no * 3, 0, 1)[:, None]; dentro = [f[::-1] for f in Ft]; zona = np.nonzero((no > .02) & (X[:, 2] < 1.46))[0]
    for _ in range(4): Y = X.copy(); Y[zona] = ropa.separar(X[zona], Vt, dentro, .0045, 1, .05, canto=False); X = P + ve.suave(Y - P, 6, .5) * np.clip(no * 3, 0, 1)[:, None]
    X[zona] = ropa.separar(X[zona], Vt, dentro, .0035, 1, .05, canto=False); escribe(bu, X - P); bu.data.attributes.new("sigue_0", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack(pesos(Q), 1).astype(np.float32).ravel()); return X


def recortar(bu, X, Vt, Ft, borde):
    """Quita los hombros y el pecho del busto que van tapados: lo que tiene túnica por encima a más de 14 mm del borde del escote."""
    import bmesh; N = np.array([v.normal for v in bu.data.vertices]); b = BVHTree.FromPolygons([Vector(v) for v in Vt], Ft); fuera = X[:, 2] < 1.245
    for i in np.nonzero(X[:, 2] < 1.46)[0]:
        p = Vector(X[i]); q, n, _, l = b.find_nearest(p, .02); encima = q is not None and (p - q).dot(n) < -.7 * l   # hay tela justo encima; en el escote, lo más cercano es el borde y queda de lado
        if np.linalg.norm(borde - X[i], axis=1).min() > .014 and (encima or b.ray_cast(p, Vector(N[i]), .06)[0] is not None): fuera[i] = True
    fuera &= ropa.Vecinos(len(X), [tuple(f.vertices) for f in bu.data.polygons]).suave(fuera.astype(float), 14) > .93   # solo zonas amplias: ni puntos sueltos ni la orilla
    b = bmesh.new(); b.from_mesh(bu.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if fuera[v.index]], context="VERTS"); b.to_mesh(bu.data); b.free()


def sin_cuello(cu):
    """El cuello y el escote del cuerpo de la v3 dejan de verse: ahora son los del busto."""
    P = lee(cu); g = cu.vertex_groups["a la vista"]; q = [i for i, p in enumerate(P) if p[2] > 1.23 and abs(p[0]) < .17]; g.remove(q); return len(q)


def sin_tinta_cuello(o):
    """Quita las rayas de tinta del cuello de la v3; quedan las de las manos."""
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); q = [v for v in b.verts if v.co.z > 1.25]; n = len(q); bmesh.ops.delete(b, geom=q, context="VERTS"); b.to_mesh(o.data); b.free(); return n


# ---- escote de la túnica -----------------------------------------------------------------------------------------
# Borde del escote en píxeles de la imagen de cuerpo entero, del fondo de la abertura al hombro: el de la v3 y el del dibujo. Cada fila: (de aquí, a aquí)
ESCOTE = {-1: [((427, 320), (416, 320)), ((421, 299), (411, 299)), ((415.5, 275), (408, 278)), ((396, 262), (390, 269)), ((382, 249), (380, 262)), ((373, 247), (377, 254)), ((360, 246.5), (375, 246))],
          1: [((427, 320), (416, 320)), ((432, 299), (427, 299)), ((439, 273), (434, 279)), ((465, 265), (459, 268)), ((483, 250), (480, 259)), ((491, 246), (489, 249))]}


def escote(P, F, piel):
    """Lleva el escote de la túnica al del dibujo: el hombro derecho queda cubierto y el borde se apoya en la piel. Devuelve la función que mueve cualquier punto cercano y el borde."""
    B = np.array(sorted(i for i in ropa.bordes(F) if P[i, 2] > 1.23 and abs(P[i, 0]) < .16)); q = ropa.ver(P[B]); D = np.zeros((len(B), 3)); b = BVHTree.FromPolygons([Vector(v) for v in piel[0]], piel[1])
    for lado, filas in ESCOTE.items():
        a, c = (np.array([f[k] for f in filas], float) for k in (0, 1)); la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]; t = np.linspace(0, la[-1], 400); pa, pc = (np.stack([np.interp(t, la, x[:, k]) for k in (0, 1)], 1) for x in (a, c))
        yo = np.nonzero((q[:, 0] - 427) * lado > 0)[0]; hombro = P[B[yo[np.argmax(np.abs(P[B[yo], 0]))]], 1]   # hasta la punta del hombro manda el dibujo; por detrás, el tirón se apaga
        for j in yo:
            y = P[B[j], 1]; i = np.linalg.norm(pa - q[j], axis=1).argmin(); d = pc[i] - q[j] if y <= hombro else pc[-1] - pa[-1]; f = 1.0 if y <= hombro else float(1 - paso(y, hombro, hombro + .075)); f *= 1 if lado < 0 else float(1 - paso(q[j, 0], 480, 496)); D[j] = (d[0] * ropa.MM * f, 0, -d[1] * ropa.MM * f)
    w = np.exp(-(np.linalg.norm(P[B][:, None] - P[B][None], axis=2) / .0035) ** 2); D = (w @ D) / w.sum(1, keepdims=True)
    for j in range(len(B)):   # el borde, apoyado en la piel
        p = P[B[j]] + D[j]; h, n, _, _ = b.find_nearest(Vector(p), .05); f = min(1, np.linalg.norm(D[j]) / .004)
        if h is not None: D[j] += f * (np.array(h + n * .0045) - p)
    def mueve(X, alcance=.085):
        Y = X.copy(); d = np.linalg.norm(X[:, None, :] - P[B][None], axis=2) if len(X) * len(B) < 6e7 else None; m = d.min(1); i = np.nonzero(m < alcance)[0]; w = np.exp(-(d[i] - m[i, None]) / .006); w /= w.sum(1, keepdims=True); Y[i] += (w @ D) * (1 - paso(m[i], 0, alcance))[:, None]; return Y
    return mueve, P[B] + D


def reposo(o, D, k, r, X, borde):
    """Guarda en reposo una prenda que en la pose de la ropa tiene la forma X. La orilla del escote sigue solo al pecho: con el peso del brazo se hundía en la piel al levantarlo."""
    gs = [str(g) for g in D["huesos"]]; W = D[k + "_w"].astype(float); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); f = 1 - paso(np.array([np.linalg.norm(borde - p, axis=1).min() for p in X]), .025, .10); W *= 1 - f[:, None]; W[:, gs.index("pecho")] += f
    for j, n in enumerate(gs):
        g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
        for i in np.nonzero(f > 0)[0]: g.add([int(i)], float(W[i, j]), "REPLACE") if W[i, j] > 1e-4 else g.remove([int(i)])
    o.data.vertices.foreach_set("co", J.desposar(X, W, J.matrices(r, gs)).astype(np.float32).ravel()); o.data.update()


def sombra(r):
    """Volumen que no se ve y solo da sombra: la cara y el pelo llevan la luz pintada y no la proyectan, y sin él el sol se cuela por el cuello hasta la espalda."""
    import bmesh; me = bpy.data.meshes.new("Sombra de la cabeza"); b = bmesh.new()
    for c, e in (((0, .010, 1.585), (.064, .078, .082)), ((0, .018, 1.47), (.050, .046, .085)), ((0, .020, 1.41), (.080, .040, .035))): bmesh.ops.create_icosphere(b, subdivisions=3, radius=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*e, 1)))
    b.to_mesh(me); b.free(); o = bpy.data.objects.new(me.name, me); r.users_collection[0].objects.link(o); colgar(o, r, HUESO)
    for a in ("camera", "diffuse", "glossy", "transmission", "volume_scatter"): setattr(o, "visible_" + a, False)
    m = bpy.data.materials.new("Solo sombra"); m["gama"] = "Tinta sepia"; me.materials.append(m); o.display_type = "BOUNDS"; o.hide_select = True; return o


# ---- mandíbula ---------------------------------------------------------------------------------------------------
def mandibula(o, w):
    """Claves de forma que bajan la mandíbula con boca_A, boca_E y boca_O. w: cuánto sigue cada punto a la cabeza."""
    if not o.data.shape_keys: o.shape_key_add(name="Base")
    P = lee(o); r = o.parent
    for n, baja in K.JAW.items():
        Q = a_q(P); D = K.mandibula(Q, baja) - Q; k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", (P + np.stack([D[:, 0], -D[:, 2], -D[:, 1]], 1) * U * np.asarray(w).reshape(-1, 1)).astype(np.float32).ravel()); k.value = 0
        d = k.driver_add("value").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["{HUESO}"]["{n}"]'; d.expression = "v"


# ---- pelo sobre la ropa ------------------------------------------------------------------------------------------
def apoyar(o, piel, telas, G):
    """El pelo descansa sobre la piel y la ropa en la pose de la ropa (G: de reposo a esa pose, que en la cabeza es solo un traslado)."""
    P = lee(o); F = [tuple(p.vertices) for p in o.data.polygons]; ve = ropa.Vecinos(len(P), F); X = P + G; baja = X[:, 2] < 1.455; X0 = X.copy()
    for _ in range(4):
        Y = X.copy(); Y[baja] = ropa.separar(ropa.separar(X[baja], piel[0], piel[1], .003, 1, .05, canto=False), telas[0], telas[1], .0075, 1, .06, canto=False); X = X0 + ve.suave(Y - X0, 10, .55)
    D = X - X0; escribe(o, D); return np.linalg.norm(D, axis=1).max()


def construir(cuerpo, cabeza):
    t = time.time(); bpy.ops.wm.open_mainfile(filepath=cuerpo); r = bpy.data.objects["Esqueleto de Jesús"]; ob = bpy.data.objects; d = np.load(os.path.join(ANIME, "construido/ropa_v3.npz")); D = {k: d[k] for k in d.files}; pz = traer(r, cabeza); bu = pz["Busto"]; poses.aplicar(r, poses.NEUTRA); bpy.context.view_layer.update()
    poses.aplicar(r, poses.POSES[ropa.POSE]); bpy.context.view_layer.update(); b = r.pose.bones[HUESO]; M = b.matrix @ b.bone.matrix_local.inverted(); G = np.array(M.translation); assert np.allclose(np.array(M.to_3x3()), np.eye(3), atol=1e-4), "la cabeza gira en la pose de la ropa"
    # escote: la piel se amolda dos veces, antes y después de mover la túnica
    Ft = J.caras(D, "tunica"); Vt = D["tunica_v"].astype(float); caras = [tuple(p.vertices) for p in bu.data.polygons]; base = lee(bu); poses.aplicar(r, poses.NEUTRA); bpy.context.view_layer.update(); cu = ob["Cuerpo"]; X = amoldar(bu, cu, Vt + [0, 0, 9], Ft)   # sin túnica: la forma libre
    mueve, borde = escote(Vt, Ft, (X + G, [f for f in caras if all(base[i, 2] < 1.47 for i in f)])); Vt = mueve(Vt); w = 1 - paso(np.linalg.norm(Vt - [.005, .103, 1.36], axis=1), .025, .06); Vt += w[:, None] * (ropa.Vecinos(len(Vt), Ft).suave(Vt, 120, .5) - Vt)   # un bulto de la tela en la nuca cogía sol y dejaba una mota clara
    bu.data.vertices.foreach_set("co", base.astype(np.float32).ravel()); bu.data.attributes.remove(bu.data.attributes["sigue_0"]); X = amoldar(bu, cu, Vt - G, Ft)
    poses.aplicar(r, poses.POSES[ropa.POSE]); bpy.context.view_layer.update(); reposo(ob["Túnica"], D, "tunica", r, Vt, borde)
    reposo(ob["Tinta de la túnica"], D, "tunica_tinta", r, mueve(D["tunica_tinta_v"].astype(float)), borde); print("UNE piel del cuerpo que tapa el busto:", sin_cuello(cu), "| tinta del cuello quitada:", sin_tinta_cuello(ob["Tinta del cuello"])); recortar(bu, X, Vt - G, Ft, borde - G)
    P = lee(bu); ca, cw, pe = pesos_de(bu); g = grupo_cuello(); guias = {}; sombra(r)
    for h in ("cuello", "pecho"): e = bpy.data.objects.new(f"Guía del {h}", None); r.users_collection[0].objects.link(e); colgar(e, r, h); e.empty_display_size = .01; e.hide_render = True; e.hide_set(True); guias[h.capitalize()] = e
    mandibula(bu, ca); mandibula(pz["Barba"], 1.0); doblar(bu, g, guias, cw, pe)
    telas = ropa.junta([(Vt, Ft), (D["manto_v"].astype(float), J.caras(D, "manto"))]); telas = (telas[0], [f for f in telas[1] if all(telas[0][i, 2] > 1.22 for i in f)]); Pb = P + G; piel = (Pb, [tuple(p.vertices) for p in bu.data.polygons if all(Pb[i, 2] < 1.45 for i in p.vertices)])
    for n in PELO:
        o = pz[n]; y = a_q(lee(o))[:, 1]; print(f"UNE {n}: se aparta {apoyar(o, piel, telas, G) * 1000:.1f} mm como máximo")
        if n != "Pelo de debajo": w = .9 * paso(y, 160, 275); doblar(o, g, guias, 0 * w, w)
    print("UNE montado en", round(time.time() - t, 1), "s"); return r


def pesos_de(bu): d = bu.data.attributes["sigue_0"]; w = np.empty(len(d.data) * 3, np.float32); d.data.foreach_get("vector", w); w = w.reshape(-1, 3); bu.data.attributes.remove(d); return w.T


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; op = lambda n, d: os.path.abspath(A[A.index(n) + 1]) if n in A else os.path.join(ANIME, d); r = construir(op("--cuerpo", "Jesus_anime_v3.blend"), op("--cabeza", "Jesus_cabeza_v2.blend")); J.poner(r, ropa.POSE); bpy.data.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0
    sal = op("--blend", "Jesus_anime_v5.blend"); bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("UNE guardado", sal)
