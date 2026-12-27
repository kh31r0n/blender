"""Caída de la falda al sentarse, arrodillarse y agacharse, y de las mangas con los brazos en alto: simula la tela una vez y la guarda en reposo, en construido/caidas_*.npz. Vale para todas las fichas, porque la túnica es la misma.

    blender -b Pescador.blend -P caidas.py -- "Sentado"        (las formas están en FORMAS)

aplicar() las convierte en formas de la túnica y de los cabos de la faja, gobernadas por propiedades del hueso «raiz»: raiz["caida Sentado"] = 1.
"""
import os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import papel as L, cuerpo_robusto as CU
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
import base as B
from cabeza import paso

CONS = os.path.join(AQUI, "construido"); F_ = ("Túnica",)
FORMAS = {"Sentado": ("Sentado", F_), "De rodillas": ("Rezar de rodillas", F_), "Rodilla en tierra": ("Remendar la red", F_), "Agachado": ("Agachado", F_), "Manga alzada.L": ("Echar la red", ("Manga.L",)), "Manga alzada.R": ("Echar la red", ("Manga.R",))}   # forma: (pose con la que se simula, telas)
CORTE, FIN = 404, 56   # altura (papel) desde la que se simula y último fotograma
ruta = lambda n: os.path.join(CONS, f"caidas_{n.replace(' ', '_')}.npz")


def leer(o, evaluado=False):
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if evaluado else o.data; P = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", P); return P.reshape(-1, 3)


def solo(o, tipos):
    """Copia del objeto con solo esos modificadores."""
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    for m in list(c.modifiers):
        if m.type not in tipos: c.modifiers.remove(m)
    if c.data.shape_keys: c.shape_key_clear()
    return c


def pesos_de(o):
    n = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(n)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    k = [i for i, g in enumerate(n) if g in B_HUESOS]; W = W[:, k]; return W / np.maximum(W.sum(1, keepdims=True), 1e-9), [n[i] for i in k]


def suavizar(o, D, fija, n):
    """Quita las arrugas menudas del desplazamiento, por las aristas de la malla."""
    e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T; g = np.bincount(np.r_[a, b], minlength=len(D))[:, None]
    for _ in range(n): S = np.zeros_like(D); np.add.at(S, a, D[b]); np.add.at(S, b, D[a]); D = np.where(fija[:, None] > .999, D, .4 * D + .6 * S / np.maximum(g, 1))
    return D


def simular(nombre):
    """La tela sale ya en la postura, deformada por el esqueleto, pero con el largo que tiene de pie: se encoge a su medida, cae y se apoya en el cuerpo."""
    global B_HUESOS
    import faenas as FA
    pose_, telas = FORMAS[nombre]; sc = bpy.context.scene; r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); r.delta_location.z = 0; B_HUESOS = {b.name for b in r.data.bones}; ob = {o.name: o for o in bpy.data.objects}; cu, tu = ob["Cuerpo"], ob["Túnica"]; t = time.time(); r.animation_data_clear(); falda = "Túnica" in telas
    for k in [k for k in r.pose.bones["raiz"].keys() if k.startswith("caida ")]: r.pose.bones["raiz"][k] = 0.0
    B.posar(r, CU.HOJA); H = {n: leer(solo(ob[n], {"ARMATURE"}), True) for n in telas}; B.posar(r, FA.POSES[pose_]); sc.frame_start, sc.frame_end = 1, FIN
    c = solo(cu, {"ARMATURE"})
    if falda:   # las manos apoyadas en los muslos no empujan la falda: quedan encima
        import bmesh; n = [g.name for g in c.vertex_groups]; br = {i for i, g in enumerate(n) if g.split(".")[0].rstrip("123") in ("brazo", "antebrazo", "mano", "pulgar", "indice", "corazon", "anular", "menique")}; q = [v.index for v in c.data.vertices if sum(g.weight for g in v.groups if g.group in br) > .5]; bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in q], context="VERTS"); bm.to_mesh(c.data); bm.free()
    ch = [c, *([solo(ob[f"Calzón.{la}"], {"ARMATURE"}) for la in "LR"] if falda else [])]; P = np.concatenate([leer(c, True) for c in ch]); hip = B.articulaciones(r)["muslo.L"][0]
    if falda:
        bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); ch.append(bpy.context.object); q = P[(np.abs(P[:, 1] - hip[1] - .02) < .06) & (np.abs(P[:, 0]) < .16) & (P[:, 2] > hip[2] - .20)]; asiento = float(q[:, 2].min()) - .010
        if nombre == "Sentado":
            print("CAIDA asiento", round(asiento, 3)); bpy.ops.mesh.primitive_cube_add(size=1, location=(0, hip[1] + .037, asiento - .03)); a = bpy.context.object; a.scale = (.9, .265, .06); ch.append(a); z = a.location.z
            for f, d in ((1, .16), (26, 0)): a.location.z = z - d; a.keyframe_insert("location", frame=f)
    for c in ch: c.modifiers.new("Choque", "COLLISION"); c.collision.thickness_outer = .004; c.collision.thickness_inner = .03; c.collision.cloth_friction = 20
    sim = []
    for n in telas:
        o = ob[n]; te = solo(o, {"ARMATURE"}); y = L.alto(H[n][:, 2]); nv = 80
        fija = 1 - paso(y, 432, 456) if n == "Túnica" else 1 - paso(np.arange(len(y)) // nv, 1, 7); borra = (y < CORTE) if n == "Túnica" else np.zeros(len(y), bool)   # la falda cuelga de la faja; la manga, de su costura
        te.shape_key_add(name="Basis", from_mix=False); k = te.shape_key_add(name="De pie", from_mix=False); k.data.foreach_set("co", H[n].astype(np.float32).ravel()); import bmesh; bm = bmesh.new(); bm.from_mesh(te.data); bm.verts.ensure_lookup_table(); ori = bm.verts.layers.int.new("ori")
        for v in bm.verts: v[ori] = v.index
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if borra[v.index]], context="VERTS"); idx = np.array([v[ori] for v in bm.verts]); bm.to_mesh(te.data); bm.free(); g = te.vertex_groups.new(name="fija")
        for i, w in enumerate(fija[idx]): g.add([i], float(w), "REPLACE")
        m = te.modifiers.new("Tela", "CLOTH"); s = m.settings; s.quality = 9; s.mass = .30; s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 8; s.bending_stiffness = 4; s.tension_damping = s.compression_damping = 18; s.shear_damping = 14; s.bending_damping = 2; s.air_damping = 4; s.vertex_group_mass = "fija"; s.rest_shape_key = te.data.shape_keys.key_blocks["De pie"]; m.collision_settings.use_collision = True; m.collision_settings.collision_quality = 3; m.collision_settings.distance_min = .003; m.collision_settings.use_self_collision = False; m.point_cache.frame_start, m.point_cache.frame_end = 1, FIN; sim.append((o, te, idx, fija))
    for f in range(1, FIN + 1): sc.frame_set(f)
    sal = {}
    for o, te, idx, fija in sim:
        S = leer(te, True); P0 = leer(solo(o, {"ARMATURE"}), True); D = np.zeros_like(P0); D[idx] = (S - P0[idx]) * (1 - fija[idx])[:, None]; assert np.isfinite(D).all() and np.abs(D).max() < .8, "la tela se ha disparado"; D = suavizar(o, D, fija, 10) * (1 if falda else .55); W, n = pesos_de(o); M = B.matrices(r, n); sal[o.name] = (B.desposar(P0 + D, W, M) - B.desposar(P0, W, M)).astype(np.float32); print(f"CAIDA {nombre} / {o.name}: media {np.linalg.norm(D[idx], axis=1).mean() * 1000:.0f} mm, máxima {np.linalg.norm(D, axis=1).max() * 1000:.0f} mm, {time.time() - t:.0f} s", flush=True)
        if o is tu:   # los cabos de la faja van con la tela que tienen debajo
            k = KDTree(len(H["Túnica"])); [k.insert(p, i) for i, p in enumerate(H["Túnica"])]; k.balance(); D_ = D
            for c in [ob[q] for q in ob if q.startswith("Cabo de la faja")]:
                P1 = leer(solo(c, {"ARMATURE"}), True); B.posar(r, CU.HOJA); C0 = leer(solo(c, {"ARMATURE"}), True); B.posar(r, FA.POSES[pose_]); q = [k.find_n(v, 6) for v in C0]; I = np.array([[a[1] for a in f] for f in q]); w = 1 / (np.array([[a[2] for a in f] for f in q]) + 1e-4); w /= w.sum(1, keepdims=True); d = (D_[I] * w[..., None]).sum(1); W, n = pesos_de(c); M = B.matrices(r, n); sal[c.name] = (B.desposar(P1 + d, W, M) - B.desposar(P1, W, M)).astype(np.float32)
    np.savez_compressed(ruta(nombre), **sal)


def aplicar(r, objetos):
    """Formas en la túnica y los cabos, con un controlador en «raiz» por cada caída guardada."""
    ra = r.pose.bones["raiz"]
    for n in FORMAS:
        if not os.path.exists(ruta(n)): continue
        z = np.load(ruta(n)); ra[f"caida {n}"] = 0.0; ra.id_properties_ui(f"caida {n}").update(min=0, max=1, description=f"Falda: {n}")
        for o in objetos:
            if o.name not in z.files or len(z[o.name]) != len(o.data.vertices): continue
            if not o.data.shape_keys: o.shape_key_add(name="Reposo", from_mix=False)
            k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", (leer(o) + z[o.name]).astype(np.float32).ravel()); d = k.driver_add("value").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["raiz"]["caida {n}"]'; d.expression = "v"


if __name__ == "__main__": simular(sys.argv[sys.argv.index("--") + 1])
