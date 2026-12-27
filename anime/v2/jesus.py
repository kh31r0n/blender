"""Jesús en el tema anime a tinta: cuerpo, cabeza, túnica, manto, cíngulo y sandalias con esqueleto, expresiones y poses.

    blender -b --factory-startup -P jesus.py -- --blend Jesus_anime_v2.blend

Necesita construido/ropa.npz (lo hace ropa.py, con el cuerpo en la pose «Con el manto»).
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI] if AQUI not in sys.path else []
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import tema_anime as T, cuerpo as C, cabeza as K, poses, ropa

R = math.radians
PIEL, PELO, TUNICA, MANTO, CUERDA, CUERO, TINTA = "Piel trigueña", "Castaño", "Lino crudo", "Manto teja", "Cuerda de yute", "Cuero curtido", "Tinta sepia"
PIEZAS = (("tunica", "Túnica"), ("manto", "Manto"), ("cuerda", "Cíngulo"), ("tunica_tinta", "Tinta de la túnica"), ("manto_tinta", "Tinta del manto"), ("cuello_tinta", "Tinta del cuello"))


def matrices(r, gs):
    """Transformación de cada hueso desde el reposo, como la usa el modificador Armature."""
    bpy.context.view_layer.update(); e = r.evaluated_get(bpy.context.evaluated_depsgraph_get()); return np.array([np.array(e.pose.bones[g].matrix @ r.data.bones[g].matrix_local.inverted()) for g in gs])


def desposar(P, W, M):
    """Posición en reposo que, con esos pesos y huesos, acaba en P."""
    A = np.einsum("ij,jkl->ikl", W, M); h = np.concatenate([P, np.ones((len(P), 1))], 1)[..., None]; return np.linalg.solve(A, h)[:, :3, 0]


def huesos(o, r): o.parent = r; a = o.modifiers.new("Esqueleto", "ARMATURE"); a.object = r; return a


def poner_pesos(o, gs, W):
    for j, n in enumerate(gs):
        i = np.nonzero(W[:, j])[0]
        if len(i):
            g = o.vertex_groups.new(name=n)
            for k in i: g.add([int(k)], float(W[k, j]), "REPLACE")


def cargar(): d = np.load(os.path.join(AQUI, "construido", "ropa.npz")); return {k: d[k] for k in d.files}
def caras(D, k): return [tuple(int(i) for i in f if i >= 0) for f in D[k + "_f"]]


def prenda(D, k, nombre, r, mat, grosor=0.0, contorno=0.0, reves=None):
    """Malla de la ropa en reposo, con huesos, los campos del sombreador, grosor y línea."""
    gs = [str(g) for g in D["huesos"]]; W = D[k + "_w"].astype(float); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); poses.aplicar(r, poses.POSES[ropa.POSE]); V = desposar(D[k + "_v"].astype(float), W, matrices(r, gs)); F = caras(D, k)
    me = bpy.data.meshes.new(nombre); me.from_pydata(V.tolist(), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); poner_pesos(o, gs, W); me.materials.append(mat)
    for a in ("sombra", "hilo_u", "hilo_v"):
        if f"{k}_{a}" in D: me.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", D[f"{k}_{a}"])
    huesos(o, r)
    if grosor: m = o.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = grosor; m.offset = 1
    if reves: me.materials.append(reves); m.material_offset = 1; m.material_offset_rim = 0
    if contorno: T.linea(o, TINTA, contorno, 1)
    return o


def sandalias(cu, r):
    """Suela y correas de la imagen: tira ancha en los dedos, otra en el empeine, tobillera y una correa que las une por el centro."""
    out = []; cuero = T.figura("Cuero", CUERO, Escala=30.0, Contacto=.3, Radio=.01, Rebote=0.0); suela = T.figura("Suela", CUERO, Escala=30.0, Umbral=.45, Contacto=.3, Radio=.01, Rebote=0.0)
    for L in "LR":
        b = r.data.bones; to, bo, pu = b[f"pie.{L}"].head_local, b[f"dedos.{L}"].head_local, b[f"dedos.{L}"].tail_local; e = Vector((pu.x - to.x, pu.y - to.y, 0)).normalized(); la = Vector((-e.y, e.x, 0)); s = 1 if L == "L" else -1; talon = min((v.co - to).dot(e) for v in cu.data.vertices if v.co.z < .05 and v.co.x * s > 0); largo = max((v.co - to).dot(e) for v in cu.data.vertices if v.co.z < .05 and v.co.x * s > 0) - talon
        pie = [((v.co - to).dot(e) - talon, (v.co - to).dot(la)) for v in cu.data.vertices if v.co.z < .035 and v.co.x * s > 0]; n = 22; izq, der = [], []
        for i in range(n + 1):
            x = largo * i / n; q = [y for a, y in pie if abs(a - x) < largo / n * 1.1]; izq.append(max(q)); der.append(min(q))
        izq, der = (np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid") for v in (izq, der)); con = [(largo * i / n, izq[i] + .006) for i in range(1, n)]; con += [(largo + .012, izq[-1] * .5 + der[-1] * .5 + .022), (largo + .012, izq[-1] * .5 + der[-1] * .5 - .022)]; con += [(largo * i / n, der[i] - .006) for i in range(n - 1, 0, -1)]; con += [(-.010, der[0] * .6 + izq[0] * .4 - .010), (-.010, izq[0] * .6 + der[0] * .4 + .010)]
        for _ in range(3): con = [(a[0] * f + b_[0] * (1 - f), a[1] * f + b_[1] * (1 - f)) for a, b_ in zip(con, con[1:] + con[:1]) for f in (.75, .25)]   # contorno redondeado
        bm = bmesh.new(); z0 = min(v.co.z for v in cu.data.vertices); W = lambda q, z: Vector((to.x, to.y, 0)) + e * (q[0] + talon) + la * q[1] + Vector((0, 0, z)); a = [bm.verts.new(W(q, z0 - .011)) for q in con]; c = [bm.verts.new(W(q, z0 + .003)) for q in con]; k = len(con)
        for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], c[(i + 1) % k], c[i]))
        bm.faces.new(a[::-1]); bm.faces.new(c); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(f"Suela.{L}"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(suela)
        for h, w in ((f"pie.{L}", lambda t: 1 - t), (f"dedos.{L}", lambda t: t)):
            g = o.vertex_groups.new(name=h); lim = (bo - to).dot(e) - talon
            for v in me.vertices: x = (v.co - to).dot(e) - talon; t = float(K.paso(x, lim - .02, lim + .02)); g.add([v.index], w(t), "REPLACE")
        huesos(o, r); bi = o.modifiers.new("Bisel", "BEVEL"); bi.width = .0025; bi.segments = 2; T.linea(o, TINTA, .0019, 1); out.append(o)
        co = cu.copy(); co.data = cu.data.copy(); co.name = co.data.name = f"Correas.{L}"; bpy.context.scene.collection.objects.link(co); co.modifiers.clear(); co.data.materials.clear(); ej = lambda p: (p - to).dot(e) - talon
        sub = co.modifiers.new("d", "SUBSURF"); sub.levels = 2; bpy.context.view_layer.update(); ropa.aplica(co)
        def campo(p):
            if p.x * s < 0 or p.z > .175: return 1.0
            x = ej(p) / largo; y = (p - to).dot(la) * s; dedos = (abs(x - .705 - y * .55) - .052) * largo; empeine = (abs(x - .405 - p.z * 1.55) - .052) * largo; centro = max(abs(y + .004) - .0055, .40 - x if p.z < .07 else -1, x - .70)
            tob = abs(p.z - .117) - .0085; subida = max(abs(y + .004) - .0055, .24 - x, .055 - p.z, p.z - .117); lado = max((abs(p.z - .117 + (x - .16) * .42) - .0065) * .85, x - .44, .10 - x); return max(min(dedos, empeine, centro, tob, subida, lado), .003 - p.z)
        ropa.cortar(co, campo); bm = bmesh.new(); bm.from_mesh(co.data); bm.normal_update()
        for v in bm.verts: v.co += v.normal * .0014
        bm.to_mesh(co.data); bm.free(); co.data.materials.append(cuero); huesos(co, r); m = co.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = .0030; m.offset = 1; T.linea(co, TINTA, .0016, 1); out.append(co)
    return out


# ---- piel bajo la ropa ------------------------------------------------------------------------------------------
DIRS = [Vector((math.cos(t * math.pi / 8) * math.cos(e), math.sin(t * math.pi / 8) * math.cos(e), math.sin(e))) for e in (0, .35, .8) for t in range(16)]


def escote(p): return p.z > 1.335 and abs(p.x) < .14 or p.z > 1.25 and abs(p.x + .004) < .05


def tapado(cu, r, D):
    """Oculta la piel que no se ve desde fuera con la ropa puesta, y la que la atravesaría. Se decide en la pose de la ropa; manos, pies y cuello siempre se ven."""
    poses.aplicar(r, poses.POSES[ropa.POSE]); vs = cu.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices; c = [v.co.copy() for v in vs]; N = [v.normal.copy() for v in vs]; gn = {g.index: g.name for g in cu.vertex_groups}; ts = [BVHTree.FromPolygons([Vector(v) for v in D[k + "_v"].astype(float)], caras(D, k)) for k in ("tunica", "manto")]; yo = BVHTree.FromPolygons(c, [tuple(p.vertices) for p in cu.data.polygons]); ver = set(); mu = [r.pose.bones[f"mano.{L}"].head.copy() for L in "LR"]
    for v in cu.data.vertices:
        i, p = v.index, c[v.index]; h = max(v.groups, key=lambda g: g.weight, default=None); h = gn[h.group].split(".")[0] if h else ""
        if h in ("mano", "pie", "dedos", "cuello", "cabeza") or h[-1:].isdigit() or h == "antebrazo" and min((p - m).length for m in mu) < .12: ver.add(i); continue
        if not (h == "pierna" or escote(p)): continue   # lo demás va siempre cubierto
        if any((x := t.ray_cast(p, -N[i], .05))[0] is not None and x[1].dot(N[i]) > .3 and x[3] > .003 for t in ts): continue
        if any(all(t.ray_cast(p + u * .003, u)[0] is None for t in ts) and yo.ray_cast(p + u * .003, u)[0] is None for u in DIRS if u.dot(N[i]) > -.2): ver.add(i)
    ve = {i: set() for i in range(len(c))}
    for e in cu.data.edges: a, b = e.vertices; ve[a].add(b); ve[b].add(a)
    borde = {b for a in ver for b in ve[a]} - ver - {v.index for v in cu.data.vertices if (c[v.index].z > .5 and not escote(c[v.index]) and min((c[v.index] - m).length for m in mu) > .125)}; g = cu.vertex_groups.new(name="a la vista"); g.add(sorted(ver | borde), 1.0, "REPLACE"); m = cu.modifiers.new("Bajo la ropa", "MASK"); m.vertex_group = g.name; poses.aplicar(r, poses.NEUTRA); return len(ver)


def pelo_apoyado(r, o, D):
    """El pelo cuelga de la cabeza, pero descansa sobre los hombros vestidos."""
    me = o.data; n = len(me.vertices); base, F = ropa.datos(o); poses.aplicar(r, poses.POSES[ropa.POSE]); M = np.array(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world); P = base @ M[:3, :3].T + M[:3, 3]; V, Ft = ropa.junta([(D["tunica_v"].astype(float), caras(D, "tunica")), (D["manto_v"].astype(float), caras(D, "manto"))]); alto = V[:, 2] > 1.25; Ft = [f for f in Ft if all(alto[i] for i in f)]; ve = ropa.Vecinos(n, F); X = P.copy(); baja = P[:, 2] < 1.46
    for _ in range(4): Y = X.copy(); Y[baja] = ropa.separar(X[baja], V, Ft, .0085, 1, .06); X = P + ve.suave(Y - P, 14, .55)
    me.vertices.foreach_set("co", ((X - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T).astype(np.float32).ravel()); me.update(); poses.aplicar(r, poses.NEUTRA)


def construir():
    sc = bpy.context.scene; cu, r = C.construir(); r.name = "Esqueleto de Jesús"; D = cargar(); cu.data.materials.clear(); cu.data.materials.append(T.figura("Piel", PIEL, **K.AJ_PIEL)); tinta = T.plano("Tinta", TINTA, "Sombra")
    tu = prenda(D, "tunica", "Túnica", r, T.tela("Lino", TUNICA, .0026, .11, claro=(.55, 1.12), blando=.20, Umbral=.20, Suavidad=.03, Pincel=.05, Escala=7.0, Contacto=.35, Radio=.03, Rebote=.03, Brillo_alto=1.05, Fuerza_del_brillo=.55), .0030, .0024); ma = prenda(D, "manto", "Manto", r, T.tela("Lana", MANTO, .0024, .13, Umbral=.22, Suavidad=.03, Pincel=.05, Escala=7.0, Contacto=.55, Radio=.05, Rebote=.03, Brillo_alto=1.02, Fuerza_del_brillo=.5), .0042, .0026, T.tela("Revés de la lana", MANTO, .0024, .13, dentro=.62))
    ci = prenda(D, "cuerda", "Cíngulo", r, T.tela("Cuerda", CUERDA, .0016, .10, tinta="Cuero curtido", Umbral=.42, Suavidad=.05, Pincel=.05, Contacto=.8, Radio=.007, Rebote=0.0, Brillo_alto=1.0, Fuerza_del_brillo=.15, Escala=60.0), 0, .0019); li = [prenda(D, k, n, r, tinta) for k, n in PIEZAS[3:]]
    for o in li: o.visible_shadow = False
    sa = sandalias(cu, r); print("piel a la vista:", tapado(cu, r, D)); m = cu.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; T.linea(cu, TINTA, .0015, 1); ca = K.construir(r); pelo_apoyado(r, ca[1], D); poses.aplicar(r, poses.NEUTRA); todo = [r, cu, tu, ma, ci, *li, *sa, *ca]
    col = bpy.data.collections.new("Jesús"); sc.collection.children.link(col)
    for o in todo:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    r.data.display_type = "STICK"; r.show_in_front = True
    for n, f in (("Controles", lambda b: "ctrl" in b.name or b.name == "raiz"), ("Cuerpo", lambda b: "ctrl" not in b.name and not any(k in b.name for k in C.NOMBRES)), ("Dedos", lambda b: any(k in b.name for k in C.NOMBRES))):
        c = r.data.collections.new(n)
        for b in r.data.bones:
            if f(b): c.assign(b)
    return col, r


def poner(r, pose, **cara):
    """Pose y expresión de una vez: poner(r, "Con el manto", sonrisa=.5, mirada_x=-.4)."""
    poses.aplicar(r, poses.POSES[pose]); b = r.pose.bones["cabeza"]
    for k in K.EXPRESIONES: b[k] = float(cara.get(k, 0))
    r.update_tag(); bpy.context.view_layer.update()


def biblioteca(r):
    """Una acción de un fotograma por pose, marcada como asset."""
    for n in poses.POSES:
        r.animation_data_create(); a = bpy.data.actions.new(n); r.animation_data.action = a; poses.aplicar(r, poses.POSES[n], clave=1); a.asset_mark(); a.asset_data.description = f"Pose de Jesús: {n}"; a.use_fake_user = True; r.animation_data.action = None


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A[A.index("--" + k) + 1] if "--" + k in A else d
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; col, r = construir(); biblioteca(r); poner(r, ropa.POSE); T.sol((-.62, -.66, .52)); T.render(bpy.context.scene); col.asset_mark(); col.asset_data.description = "Jesús, tema anime a tinta. Expresiones en el hueso «cabeza»; IK en «raiz»"; bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend", "Jesus_anime_v2.blend")), compress=True); print("JESÚS", sum(len(o.data.vertices) for o in col.objects if o.type == "MESH"), "vértices en", len(col.objects), "objetos")


if __name__ == "__main__": main()
