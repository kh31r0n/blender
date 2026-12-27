"""Jesús en el tema anime: cuerpo, cabeza, túnica, manto y sandalias con esqueleto, expresiones y poses.

    blender -b --factory-startup -P jesus.py -- --blend Jesus_anime.blend [--hoja jesus_hoja.png]

Necesita construido/tela_*.npz (los hace ropa.py). La ropa tiene una forma base (la caída de pie) y otra por pose agachada.
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI] if AQUI not in sys.path else []
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import tema_anime as T, cuerpo as C, cabeza as K, poses, ropa

R = math.radians
PIEL, PELO, TUNICA, MANTO, CUERO = "Durazno", "Caoba", "Crema casa", "Tronco rojizo", "Barro viejo"


def matrices(r, gs):
    """Transformación de cada hueso desde el reposo, como la usa el modificador Armature."""
    bpy.context.view_layer.update(); e = r.evaluated_get(bpy.context.evaluated_depsgraph_get()); return np.array([np.array(e.pose.bones[g].matrix @ r.data.bones[g].matrix_local.inverted()) for g in gs])


def desposar(P, W, M):
    """Posición en reposo que, con esos pesos y huesos, acaba en P."""
    A = np.einsum("ij,jkl->ikl", W, M); h = np.concatenate([P, np.ones((len(P), 1))], 1)[..., None]; return np.linalg.solve(A, h)[:, :3, 0]


def alisar(P, caras, n):
    e = np.array(sorted({tuple(sorted((c[i], c[(i + 1) % len(c)]))) for c in caras for i in range(len(c))})); veces = {}
    for c in caras:
        for i in range(len(c)): k = tuple(sorted((c[i], c[(i + 1) % len(c)]))); veces[k] = veces.get(k, 0) + 1
    borde = np.zeros(len(P), bool)
    for (a, b), v in veces.items():
        if v == 1: borde[a] = borde[b] = True
    eb = e[np.array([veces[tuple(x)] == 1 for x in e])]   # el borde solo se alisa a lo largo del borde
    for _ in range(n):
        for ar, mk in ((e, ~borde), (eb, borde)):
            S, c = np.zeros_like(P), np.zeros(len(P)); np.add.at(S, ar[:, 0], P[ar[:, 1]]); np.add.at(S, ar[:, 1], P[ar[:, 0]]); np.add.at(c, ar.ravel(), 1); P = np.where(mk[:, None], .5 * P + .5 * S / np.maximum(c, 1)[:, None], P)
    return P


def separar(P, V, F, d, pasadas=4, hondo=.022):
    """Saca los puntos P que tocan o atraviesan la superficie (V, F): quedan al menos a «d» por fuera."""
    b = BVHTree.FromPolygons([Vector(v) for v in V], F); P = P.copy()
    for _ in range(pasadas):
        for i, p in enumerate(P):
            q, n, _, l = b.find_nearest(Vector(p), .05)
            if q is not None:
                s = (Vector(p) - q).dot(n)
                if s < d and (s > 0 or l < hondo): P[i] = p + np.array(n) * (d - s) * .8
    return P


def lista(d, k): return [list(map(int, c)) for c in d[k + "_caras"]]


def caida(d, k):
    """Forma final de una prenda en una pose: la simulación, alisada (más en el bajo, donde se arruga contra el suelo); el manto, además, separado de la túnica."""
    F = lista(d, k); P = alisar(d[k + "_pose"].astype(float), F, 5)
    if k == "manto": return alisar(separar(P, caida(d, "tunica"), lista(d, "tunica"), .0085), F, 1)
    if P[:, 2].min() < .03: w = K.paso(-P[:, 2], -.13, -.05)[:, None]; P = P * (1 - w) + alisar(P, F, 40) * w
    return P


def pelo_apoyado(r, o, D):
    """El pelo cuelga de la cabeza, pero descansa sobre el manto: una clave de forma por caída de la ropa."""
    me = o.data; n = len(me.vertices); base = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", base); base = base.reshape(-1, 3).astype(float); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); c = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; forma = {}
    for pose, d in D.items():
        poses.aplicar(r, poses.POSES[pose]); bpy.context.view_layer.update(); M = np.array(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world); P = base @ M[:3, :3].T + M[:3, 3]; V, F = caida(d, "manto"), lista(d, "manto"); X = P.copy()
        for _ in range(4):   # empuja y reparte el empuje por el mechón, para que se doble entero
            X = separar(X, V, F, .0095, 2, .05); q = X - P
            for _ in range(12): S = np.zeros_like(q); np.add.at(S, e[:, 0], q[e[:, 1]]); np.add.at(S, e[:, 1], q[e[:, 0]]); q = .4 * q + .6 * S / c
            X = P + q
        forma[pose] = (X - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
    claves(o, r, forma)


def claves(o, r, forma):
    o.data.vertices.foreach_set("co", forma["De pie"].astype(np.float32).ravel()); o.shape_key_add(name="De pie"); q = o.shape_key_add(name="Agachado"); q.data.foreach_set("co", forma["Agachado"].astype(np.float32).ravel()); q.value = 0; dr = q.driver_add("value").driver; dr.type = "SCRIPTED"; v = dr.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = 'pose.bones["raiz"]["ropa_agachado"]'; dr.expression = "v"


def prenda(nombre, r, D, mat, grosor):
    """Prenda con huesos y la forma de cada pose. D: {pose: npz}."""
    k = {"Túnica": "tunica", "Manto": "manto"}[nombre]; d0 = D["De pie"]; caras = [list(map(int, c)) for c in d0[k + "_caras"]]; W = d0[k + "_W"].astype(float); gs = [str(g) for g in d0[k + "_g"]]; W /= W.sum(1, keepdims=True); forma = {}
    for n, d in D.items(): P = caida(d, k); poses.aplicar(r, poses.POSES[n]); forma[n] = desposar(P, W, matrices(r, gs))
    me = bpy.data.meshes.new(nombre); me.from_pydata(forma["De pie"].tolist(), [], caras); me.polygons.foreach_set("use_smooth", [True] * len(caras)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); ropa.poner_pesos(o, gs, W.astype(np.float32)); me.materials.append(mat)
    claves(o, r, forma)
    huesos(o, r); m = o.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; m = o.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = grosor; m.offset = 1; return o


def huesos(o, r): o.parent = r; a = o.modifiers.new("Esqueleto", "ARMATURE"); a.object = r; return a


def sandalias(cu, r):
    """Suela y correas: trozos de la superficie del pie, separados unos milímetros y con sus mismos pesos."""
    out = []; cuero = T.figura("Cuero", CUERO, Escala=30.0, Radio=.03); suela = T.figura("Suela", "Madera de portón", Escala=30.0, Radio=.03)
    for L in "LR":
        b = r.data.bones; to, bo, pu = b[f"pie.{L}"].head_local, b[f"dedos.{L}"].head_local, b[f"dedos.{L}"].tail_local; e = Vector((pu.x - to.x, pu.y - to.y, 0)).normalized(); la = Vector((-e.y, e.x, 0)); s = 1 if L == "L" else -1; talon = min((v.co - to).dot(e) for v in cu.data.vertices if v.co.z < .05 and v.co.x * s > 0); largo = max((v.co - to).dot(e) for v in cu.data.vertices if v.co.z < .05 and v.co.x * s > 0) - talon
        pie = [((v.co - to).dot(e) - talon, (v.co - to).dot(la)) for v in cu.data.vertices if v.co.z < .035 and v.co.x * s > 0]; n = 22; izq, der = [], []
        for i in range(n + 1):
            x = largo * i / n; q = [y for a, y in pie if abs(a - x) < largo / n * 1.1]; izq.append(max(q)); der.append(min(q))
        izq, der = (np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid") for v in (izq, der)); con = [(largo * i / n, izq[i] + .006) for i in range(1, n)]; con += [(largo + .008, izq[-1] * .5 + der[-1] * .5 + .018), (largo + .008, izq[-1] * .5 + der[-1] * .5 - .018)]; con += [(largo * i / n, der[i] - .006) for i in range(n - 1, 0, -1)]; con += [(-.008, der[0] * .6 + izq[0] * .4 - .010), (-.008, izq[0] * .6 + der[0] * .4 + .010)]
        for _ in range(2): con = [(a[0] * f + b[0] * (1 - f), a[1] * f + b[1] * (1 - f)) for a, b in zip(con, con[1:] + con[:1]) for f in (.75, .25)]   # contorno redondeado
        bm = bmesh.new(); z0 = min(v.co.z for v in cu.data.vertices); W = lambda q, z: Vector((to.x, to.y, 0)) + e * (q[0] + talon) + la * q[1] + Vector((0, 0, z)); a = [bm.verts.new(W(q, z0 - .012)) for q in con]; c = [bm.verts.new(W(q, z0 + .003)) for q in con]; k = len(con)
        for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], c[(i + 1) % k], c[i]))
        bm.faces.new(a[::-1]); bm.faces.new(c); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(f"Suela.{L}"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(suela)
        for h, w in ((f"pie.{L}", lambda t: 1 - t), (f"dedos.{L}", lambda t: t)):
            g = o.vertex_groups.new(name=h); lim = (bo - to).dot(e) - talon
            for v in me.vertices: x = (v.co - to).dot(e) - talon; t = float(K.paso(x, lim - .02, lim + .02)); g.add([v.index], w(t), "REPLACE")
        huesos(o, r); bi = o.modifiers.new("Bisel", "BEVEL"); bi.width = .003; bi.segments = 2; T.linea(o, "Caoba", .0013, .7); out.append(o)
        # correas: bandas de la piel del pie
        co = cu.copy(); co.data = cu.data.copy(); co.name = co.data.name = f"Correas.{L}"; bpy.context.scene.collection.objects.link(co); co.modifiers.clear(); co.data.materials.clear(); ej = lambda p: (p - to).dot(e) - talon
        sub = co.modifiers.new("d", "SUBSURF"); sub.levels = 2; bpy.context.view_layer.update(); ropa.aplica(co)
        def campo(p):
            if p.x * s < 0 or p.z > .16: return 1.0
            x = ej(p) / largo; y = (p - to).dot(la) * s; f = min(abs(x - .70 - y * .8) - .040, abs(x - .50 + (p.z - .05) * 1.2) - .036) * largo; arr = min(abs(p.z - .098 - (x - .25) * .10) - .0075, 9); return max(min(f, arr), .004 - p.z)
        ropa.cortar(co, campo); bm = bmesh.new(); bm.from_mesh(co.data); bm.normal_update()
        for v in bm.verts: v.co += v.normal * .0012
        bm.to_mesh(co.data); bm.free(); co.data.materials.append(cuero); huesos(co, r); m = co.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = .0025; m.offset = 1; T.linea(co, "Caoba", .0011, .7); out.append(co)
    return out


def tapado(cu, r):
    """Oculta la piel que siempre va bajo la ropa."""
    g = cu.vertex_groups.new(name="a la vista"); codo = {L: ropa.brazo(r, L) for L in "LR"}
    for v in cu.data.vertices:
        p = v.co; h, c, m = codo["L" if p.x > 0 else "R"]; ab = abs(p.x) > .20 and (p - c).dot((m - c).normalized()) > -.15 and p.z > .6
        if ab or p.z < .48 or (p.z > 1.20 and abs(p.x) < .115 and p.y < .05) or p.z > 1.36 and abs(p.x) < .11: g.add([v.index], 1, "REPLACE")
    m = cu.modifiers.new("Bajo la ropa", "MASK"); m.vertex_group = g.name; return m


DIRS = [Vector((math.cos(t * math.pi / 8) * math.cos(e), math.sin(t * math.pi / 8) * math.cos(e), math.sin(e))) for e in (0, .35, .8) for t in range(16)]
BAJO_ROPA = ("brazo", "muslo", "pierna", "pelvis", "columna", "pecho", "clavicula")


def revisar_piel(cu, d):
    """Compara la piel con la ropa en la pose actual. Devuelve los vértices que hacen falta (ocultos que dejarían un hueco desde fuera) y los que sobran (atraviesan la ropa), estos con independencia de si ahora se ven."""
    ms = [m for m in cu.modifiers if m.type != "ARMATURE" and m.show_viewport]; gi = cu.vertex_groups["a la vista"].index; nom = {g.index: g.name for g in cu.vertex_groups}
    for m in ms: m.show_viewport = False
    bpy.context.view_layer.update(); vs = cu.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices; c = [v.co.copy() for v in vs]; N = [v.normal.copy() for v in vs]
    for m in ms: m.show_viewport = True
    T = [BVHTree.FromPolygons([Vector(v) for v in caida(d, k)], lista(d, k)) for k in ("tunica", "manto")]; T.append(BVHTree.FromPolygons(c, [tuple(x.vertices) for x in cu.data.polygons])); falta, sobra = set(), set()
    for v in cu.data.vertices:
        i, p, w = v.index, c[v.index], {nom[x.group]: x.weight for x in v.groups}; h = max((k for k in w if k != "a la vista"), key=w.get, default="").split(".")[0]
        hasta = .05 if h in ("brazo", "pierna") else .12   # más allá, en un brazo, ya es la tela del torso
        if h in BAJO_ROPA and any((x := t.ray_cast(p, -N[i], hasta))[0] is not None and x[1].dot(N[i]) > .3 and x[3] > .0045 for t in T[:2]): sobra.add(i); continue   # tela de frente hacia dentro, más allá de su grosor
        if w.get("a la vista", 0) > .5: continue
        for u in DIRS:   # nada delante, ni nada de frente a menos de 12 cm por detrás, que sería lo que se ve en su lugar
            if all(t.ray_cast(p + u * .004, u)[0] is None for t in T) and not any((x := t.ray_cast(p + u * .004, -u, .124))[0] is not None and x[1].dot(u) > 0 for t in T): falta.add(i); break
    return falta, sobra


def ajustar_piel(cu, r, D):
    """Enseña la piel que haría falta en alguna caída de la ropa, con sus vecinos, y oculta la que atravesaría la tela."""
    g = cu.vertex_groups["a la vista"]; ve = {}
    for e in cu.data.edges: a, b = e.vertices; ve.setdefault(a, set()).add(b); ve.setdefault(b, set()).add(a)
    falta, sobra = set(), set()
    for pose, d in D.items(): poses.aplicar(r, poses.POSES[pose]); f, s = revisar_piel(cu, d); falta |= f; sobra |= s
    g.add(sorted((falta | {b for a in falta for b in ve[a]}) - sobra), 1.0, "REPLACE"); g.remove(sorted(sobra)); poses.aplicar(r, poses.NEUTRA)


def construir():
    sc = bpy.context.scene; cu, r = C.construir(); r.name = "Esqueleto de Jesús"; ra = r.pose.bones["raiz"]; ra["ropa_agachado"] = 0.0; ra.id_properties_ui("ropa_agachado").update(min=0, max=1, description="0: caída de pie; 1: caída con la rodilla en tierra")
    cu.data.materials.clear(); cu.data.materials.append(T.figura("Piel", PIEL, **K.AJ_PIEL)); D = {n: np.load(os.path.join(os.path.dirname(AQUI), "construido", f"tela_{n.replace(' ', '_')}.npz"), allow_pickle=True) for n in ("De pie", "Agachado")}
    tu = prenda("Túnica", r, D, T.figura("Lino", TUNICA, Escala=7.0, Fuerza_del_brillo=.45), .0035); ma = prenda("Manto", r, D, T.figura("Lana", MANTO, Escala=7.0, Fuerza_del_brillo=.30, Mancha=.09), .005); poses.aplicar(r, poses.NEUTRA); sa = sandalias(cu, r); tapado(cu, r); ajustar_piel(cu, r, D)
    m = cu.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; T.linea(cu, "Tronco rojizo", .0013, .7); T.linea(tu, "Caoba", .0016, .75); T.linea(ma, "Caoba", .0017, .6); ca = K.construir(r, PIEL, PELO); pelo_apoyado(r, ca[1], D); poses.aplicar(r, poses.NEUTRA); todo = [r, cu, tu, ma, *sa, *ca]
    col = bpy.data.collections.new("Jesús"); sc.collection.children.link(col)
    for o in todo:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    r.data.display_type = "STICK"; r.show_in_front = True; bc = {}
    for n, f in (("Controles", lambda b: "ctrl" in b.name or b.name == "raiz"), ("Cuerpo", lambda b: "ctrl" not in b.name and not any(k in b.name for k in C.NOMBRES)), ("Dedos", lambda b: any(k in b.name for k in C.NOMBRES))):
        c = r.data.collections.new(n)
        for b in r.data.bones:
            if f(b): c.assign(b)
    return col, r


def poner(r, pose, **cara):
    """Pose y expresión de una vez: poner(r, "Agachado", sonrisa=.5, mirada_x=-.4)."""
    poses.aplicar(r, poses.POSES[pose]); b = r.pose.bones["cabeza"]
    for k in K.EXPRESIONES: b[k] = float(cara.get(k, 0))
    r.update_tag(); bpy.context.view_layer.update()


def biblioteca(r):
    """Una acción de un fotograma por pose, marcada como asset."""
    for n in poses.POSES:
        r.animation_data_create(); a = bpy.data.actions.new(n); r.animation_data.action = a; poses.aplicar(r, poses.POSES[n], clave=1); a.asset_mark(); a.asset_data.description = f"Pose de Jesús: {n}"; a.use_fake_user = True; r.animation_data.action = None


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A[A.index("--" + k) + 1] if "--" + k in A else d
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; col, r = construir(); biblioteca(r); poner(r, "De pie", sonrisa=.35, cejas_compasion=.25); T.sol((-.62, -.66, .52)); T.render(bpy.context.scene); col.asset_mark(); col.asset_data.description = "Jesús, tema anime. Expresiones en el hueso «cabeza»; IK y caída de la ropa, en «raiz»"; bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend", "Jesus_anime.blend")), compress=True); print("JESÚS", sum(len(o.data.vertices) for o in col.objects if o.type == "MESH"), "vértices en", len(col.objects), "objetos")


if __name__ == "__main__": main()
