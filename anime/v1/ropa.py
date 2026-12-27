"""Túnica y manto: patrones alrededor del cuerpo en reposo y caída con la simulación de tela de Blender.

    blender -b construido/cuerpo.blend --factory-startup -P ropa.py -- --pose Agachado --salida construido/tela_Agachado.npz [--fino .015] [--solo-manto]

Cada pose se simula aparte (el cuerpo pasa del reposo a la pose y la tela se asienta). jesus.py convierte los resultados en claves de forma.
"""
import math, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI] if AQUI not in sys.path else []
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import poses

R = math.radians
CINTURA = (1.010, 1.040)   # franja del cíngulo, fija al cuerpo


def _anillos(bm, an, n=48, pliegue=None):
    """Cuerpo cerrado por secciones: lista de (centro, eje u, eje v, ru, rv). pliegue(z, ángulo) ondula el radio."""
    fil = []
    for c, u, v, a, b in an: k = [1 + (pliegue(c[2], 2 * math.pi * j / n) if pliegue else 0) for j in range(n)]; fil.append([bm.verts.new(Vector(c) + Vector(u) * (a * k[j] * math.cos(2 * math.pi * j / n)) + Vector(v) * (b * k[j] * math.sin(2 * math.pi * j / n))) for j in range(n)])
    for p, q in zip(fil, fil[1:]):
        for j in range(n): bm.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j]))
    bm.faces.new(fil[0][::-1]); bm.faces.new(fil[-1])


def brazo(r, L): b = r.data.bones; return b[f"brazo.{L}"].head_local.copy(), b[f"antebrazo.{L}"].head_local.copy(), b[f"mano.{L}"].head_local.copy()


def solido(cuerpo, r, sobra=.012, voxel=.012, manga=(.080, .092, .118)):
    """Volumen del vestido en reposo: cuerpo engordado + falda + mangas anchas, unido con un remallado."""
    bm = bmesh.new(); bm.from_mesh(cuerpo.data); bm.normal_update()
    for v in bm.verts: v.co += v.normal * sobra
    mu = {L: brazo(r, L)[2] for L in "LR"}; q = [v for v in bm.verts if any((v.co - m).dot((m - brazo(r, L)[1]).normalized()) > -.02 and (v.co.x > 0) == (L == "L") and abs(v.co.x) > .25 for L, m in mu.items()) or v.co.z < .10]; bmesh.ops.delete(bm, geom=q, context="VERTS"); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    _anillos(bm, [((0, y, z), X, Y, a, b) for z, y, a, b in ((.02, .012, .350, .300), (.25, .012, .308, .265), (.50, .012, .265, .228), (.70, .012, .232, .195), (.85, .010, .205, .168), (.95, .006, .180, .143), (1.025, .004, .163, .124), (1.10, .006, .176, .136), (1.20, .010, .188, .145), (1.30, .015, .186, .138), (1.36, .020, .150, .110))], 220, lambda z, a: float(np.interp(z, (.02, .50, .92), (.085, .060, 0))) * (math.sin(13 * a + .9 * math.sin(2 * a)) + .45 * math.sin(7 * a + 1)))
    for L in "LR":
        h, c, m = brazo(r, L); d1, d2 = (c - h).normalized(), (m - c).normalized(); an = []
        for p, d, ru, rv, baja in ((h - d1 * .07, d1, .060, .070, 0), (h + d1 * .02, d1, manga[0] * .92, manga[0], .004), (h.lerp(c, .5), d1, manga[0] * .92, manga[0] * 1.05, .012), (c, (d1 + d2).normalized(), manga[1] * .86, manga[1] * 1.10, .026), (c.lerp(m, .55), d2, manga[1] * .90, manga[1] * 1.28, .046), (m + d2 * .03, d2, manga[2] * .82, manga[2] * 1.36, .070)):
            v = Vector((0, 1, 0)); u = v.cross(d).normalized(); v = d.cross(u).normalized(); an.append((p - Vector((0, 0, 1)) * baja * abs(d.x), u, v, ru, rv))
        _anillos(bm, an, 36)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("Vestido"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("Vestido", me); bpy.context.scene.collection.objects.link(o)
    return remalla(o, voxel, 6)


def aplica(o):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); v = o.data; o.data = me; bpy.data.meshes.remove(v); return o


def remalla(o, voxel, suave):
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True; m = o.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = suave; bpy.context.view_layer.update(); return aplica(o)


def cortar(o, campo):
    """Quita la zona donde campo(v) > 0 con un borde limpio: parte las aristas justo donde el campo vale 0."""
    bm = bmesh.new(); bm.from_mesh(o.data); f = {v: campo(v.co) for v in bm.verts}
    for v in f:
        if abs(f[v]) < 1e-5: f[v] = -1e-5
    nuevos = set()
    for e in [e for e in bm.edges if f[e.verts[0]] * f[e.verts[1]] < 0]:
        a, b = e.verts; t = f[a] / (f[a] - f[b]); _, n = bmesh.utils.edge_split(e, a, min(.98, max(.02, t))); f[n] = 0.0; nuevos.add(n)
    for c in list(bm.faces):
        q = [v for v in c.verts if v in nuevos]
        if len(q) == 2 and not bm.edges.get(q):
            try: bmesh.utils.face_split(c, *q)
            except ValueError: pass
        elif len(q) == 4: 
            i = list(c.verts); k = sorted(i.index(v) for v in q); bmesh.utils.face_split(c, i[k[0]], i[k[1]]) if not bm.edges.get((i[k[0]], i[k[1]])) else None
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if f.get(v, 0) > 0], context="VERTS"); bmesh.ops.dissolve_degenerate(bm, dist=.0012, edges=bm.edges)
    islas = _islas(bm); [bmesh.ops.delete(bm, geom=i, context="VERTS") for i in islas[1:] if len(i) < .2 * len(islas[0])]; bm.to_mesh(o.data); bm.free(); return o


def _islas(bm):
    vis = set(); out = []
    for v in bm.verts:
        if v in vis: continue
        pila = [v]; vis.add(v); isla = []
        while pila:
            q = pila.pop(); isla.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in vis: vis.add(w); pila.append(w)
        out.append(isla)
    return sorted(out, key=len, reverse=True)


def _brazo_s(r):
    """Distancia a lo largo del brazo desde el hombro (metros), o -1 en el tronco y la falda: los separa una línea por la axila."""
    q = {L: brazo(r, L) for L in "LR"}; lin = ((.40, 1.0), (.62, .275), (.80, .266), (.87, .256), (.95, .232), (1.06, .205), (1.15, .200), (1.42, .166))
    def s(p):
        if abs(p.x) < float(np.interp(p.z, [a for a, _ in lin], [b for _, b in lin])): return -1.0
        h, c, m = q["L" if p.x > 0 else "R"]; d1, d2 = (c - h).normalized(), (m - c).normalized(); a = (p - h).dot(d1); l1 = (c - h).length; return a if a < l1 else l1 + max(0, (p - c).dot(d2))
    return s


def tunica(cuerpo, r, voxel):
    o = solido(cuerpo, r, .012, voxel); o.name = o.data.name = "Túnica"; s = _brazo_s(r); L = sum((b - a).length for a, b in zip(brazo(r, "L"), brazo(r, "L")[1:]))
    def campo(p):
        f = [.135 + .035 * float(np.interp(p.y, (-.32, .05), (1, 0))) - p.z]   # bajo por los tobillos, algo más corto delante
        if s(p) > .2: f.append(s(p) - (L - .035))                    # puños
        pico = min(p.z - (1.250 + abs(p.x) / .078 * .150), .03 - p.y, .105 - abs(p.x)); f.append(max(pico, min((1 - math.hypot(p.x / .094, (p.y - .022) / .092)) * .09, p.z - float(np.interp(p.y, (.0, .06), (1.33, 1.395))))))   # escote en pico y cuello redondo
        return max(f)
    return cortar(o, campo)


def manto(cuerpo, r, voxel):
    """Himatión: cubre los hombros y la espalda, cae en banda por la derecha y cruza el pecho desde la izquierda."""
    o = solido(cuerpo, r, .024, voxel, (.094, .082, .070)); o.name = o.data.name = "Manto"; m = o.modifiers.new("d", "DISPLACE"); m.strength = .010; m.mid_level = 0; aplica(o); s = _brazo_s(r); it = lambda x, *t: float(np.interp(x, [a for a, _ in t], [b for _, b in t]))
    def campo(p):
        br = s(p); f = br - (.215 if p.x > 0 else .150); an = abs(math.atan2(p.x, -(p.y - .01))); z = p.z   # an: 0 = frente
        if br > .06: return f
        f = max(f, min((1 - math.hypot(p.x / .104, (p.y - .026) / .104)) * .10, z - it(p.y, (.0, 1.30), (.06, 1.385))))
        espalda = max(it(p.x, (-.16, .76), (.0, .66), (.16, .50)) - z, (1.75 - an) * .16); banda = max(.85 - z, p.x - it(z, (.7, -.085), (1.0, -.085), (1.25, -.072), (1.42, -.062)), (an - 1.95) * .16)   # espalda y banda de la derecha
        pecho = max(it(z, (.95, -.13), (1.04, -.085), (1.14, -.028), (1.26, .030), (1.42, .066)) - p.x, it(p.x, (-.12, .965), (.05, .92), (.13, .78), (.22, .52)) - z, (an - 1.95) * .16)
        return max(f, min(espalda, banda, pecho))
    return cortar(o, campo)


def pesos(o, cuerpo, r, suaves=6):
    """Copia los pesos del cuerpo a la tela y los suaviza."""
    for g in cuerpo.vertex_groups:
        if g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    m = o.modifiers.new("p", "DATA_TRANSFER"); m.object = cuerpo; m.use_vert_data = True; m.data_types_verts = {"VGROUP_WEIGHTS"}; m.vert_mapping = "POLYINTERP_NEAREST"; m.layers_vgroup_select_src = "ALL"; m.layers_vgroup_select_dst = "NAME"
    vl = bpy.context.view_layer; bpy.ops.object.select_all(action="DESELECT"); vl.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier="p")
    # matriz densa, suavizado por vecinos y normalización
    nv, gs = len(o.data.vertices), [g.name for g in o.vertex_groups]; W = np.zeros((nv, len(gs)), np.float32)
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    for j, n in enumerate(gs):   # pies y manos no mandan en la ropa: su peso pasa a la pierna y al antebrazo
        b, L = n.split(".") if "." in n else (n, ""); d = "pierna" if b in ("pie", "dedos") else "antebrazo" if b == "mano" or b[-1].isdigit() else None
        if d: W[:, gs.index(f"{d}.{L}")] += W[:, j]; W[:, j] = 0
    ed = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); gr = np.bincount(ed.ravel(), minlength=nv)[:, None]
    for _ in range(suaves * 4): S = np.zeros_like(W); np.add.at(S, ed[:, 0], W[ed[:, 1]]); np.add.at(S, ed[:, 1], W[ed[:, 0]]); W = .5 * W + .5 * S / np.maximum(gr, 1)
    assert W.sum(1).min() > .3, "vértices de tela sin peso"; W[W < .004] = 0; W /= np.maximum(W.sum(1, keepdims=True), 1e-6); return poner_pesos(o, gs, W)


def poner_pesos(o, gs, W):
    o.vertex_groups.clear()
    for j, n in enumerate(gs):
        g = o.vertex_groups.new(name=n)
        for i in np.nonzero(W[:, j])[0]: g.add([int(i)], float(W[i, j]), "REPLACE")
    return gs, W


def tela(o, r, fija, masa=.25, dobla=2.0, calidad=8, propia=True):
    g = o.vertex_groups.new(name="fija")
    for v in o.data.vertices:
        w = fija(v.co)
        if w > 0: g.add([v.index], w, "REPLACE")
    a = o.modifiers.new("Esqueleto", "ARMATURE"); a.object = r; c = o.modifiers.new("Tela", "CLOTH"); s, q = c.settings, c.collision_settings
    s.quality = calidad; s.mass = masa; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = dobla; s.tension_damping = s.compression_damping = s.shear_damping = 8; s.bending_damping = 1.2; s.air_damping = 3.0; s.vertex_group_mass = "fija"; s.pin_stiffness = 1
    q.use_collision = True; q.collision_quality = 4; q.distance_min = .004; q.use_self_collision = propia; q.self_distance_min = .004; q.self_friction = 2; q.friction = 8; return c


def choque(o, grueso=.004, roce=12): m = o.modifiers.new("Choque", "COLLISION"); o.collision.thickness_outer = grueso; o.collision.thickness_inner = .05; o.collision.cloth_friction = roce; o.collision.damping = .5


def corre(o, ini, fin, sc):
    c = next(m for m in o.modifiers if m.type == "CLOTH").point_cache; c.frame_start, c.frame_end = ini, fin; out = []; t = time.time()
    for f in range(ini, fin + 1):
        sc.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; q = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", q); out.append(q.reshape(-1, 3))
    m = np.abs(out[-1] - out[-2]).max(); print(f"TELA {o.name}: {len(out[-1])} vértices, {fin - ini + 1} fotogramas en {time.time() - t:.0f} s, último movimiento {m * 1000:.1f} mm, z {out[-1][:, 2].min():.3f} a {out[-1][:, 2].max():.3f}", flush=True); return np.stack(out)


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A[A.index("--" + k) + 1] if "--" + k in A else d
    n = arg("pose", "Agachado"); vx = float(arg("fino", ".015")); mueve, asienta = int(arg("mueve", "46")), int(arg("asienta", "40")); sc = bpy.context.scene; r, cu = bpy.data.objects["Esqueleto"], bpy.data.objects["Cuerpo"]; P = poses.POSES[n]
    for f in range(0, mueve + 1, 2): poses.aplicar(r, P, f / mueve, clave=1 + f, camino=True)
    ult = 1 + mueve + asienta; sc.frame_start, sc.frame_end = 1, ult; sc.frame_set(1)
    # el choque es una copia del cuerpo sin lo que pellizca la tela: con la rodilla en tierra, la pantorrilla doblada bajo el muslo
    ch = cu.copy(); ch.data = cu.data.copy(); ch.name = "Cuerpo de choque"; sc.collection.objects.link(ch); quita = P.get("sin_choque", ()); hu = r.data.bones; bm = bmesh.new(); bm.from_mesh(ch.data); cu.hide_viewport = cu.hide_render = True
    if quita: bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.x > 0) == (quita == "L") and v.co.z < hu[f"pierna.{quita}"].head_local.z - .09], context="VERTS")
    bm.to_mesh(ch.data); bm.free(); choque(ch); bpy.ops.mesh.primitive_plane_add(size=6); su = bpy.context.object; su.name = "Suelo"; choque(su, .004, 20)
    tu = tunica(cu, r, vx); gt, Wt = pesos(tu, cu, r); base_t = np.array([v.co for v in tu.data.vertices], np.float32); a, b = CINTURA; fr = [tuple(p.vertices) for p in tu.data.polygons]
    sb = _brazo_s(r); alto = lambda q: .9 * (1 - max(0, min(1, (q - .13) / .15))) if q > .03 else 0.0   # la parte alta de la manga (bajo el manto) va con el brazo, que así no la atraviesa
    tela(tu, r, lambda p: 1.0 if a < p.z < b and abs(p.x) < .19 else alto(sb(p)), .25, .9); print("túnica", len(base_t), flush=True); cache = arg("salida").replace(".npz", "_tunica.npy")
    if "--solo-manto" in A and os.path.exists(cache) and np.load(cache, mmap_mode="r").shape == (ult, len(base_t), 3): Qt = np.load(cache)   # el manto se repite sin volver a simular la túnica
    else: Qt = corre(tu, 1, ult, sc); np.save(cache, Qt)
    # la túnica ya simulada hace de cuerpo para el manto: una malla con sus fotogramas como claves de forma
    for m in list(tu.modifiers): tu.modifiers.remove(m)
    tu.shape_key_add(name="Base"); ks = []
    for f in range(0, len(Qt), 2):
        k = tu.shape_key_add(name=f"f{f}"); k.data.foreach_set("co", Qt[f].ravel()); k.value = 0; ks.append((f + 1, k))
    for i, (f, k) in enumerate(ks):
        for ff, v in ((f - 2, 0.0), (f, 1.0), (f + 2, 0.0)):
            if (i or v == 1 or ff > f) and (i < len(ks) - 1 or ff <= f): k.value = v; k.keyframe_insert("value", frame=ff)
        import bpy_extras.anim_utils as au
    for fc in au.action_ensure_channelbag_for_slot(tu.data.shape_keys.animation_data.action, tu.data.shape_keys.animation_data.action_slot).fcurves:
        for q in fc.keyframe_points: q.interpolation = "LINEAR"
    sc.frame_set(1); choque(tu, .005, 14)
    if "--sin-manto" in A: np.savez_compressed(arg("salida"), tunica=base_t, tunica_pose=Qt[-1], tunica_caras=np.array(fr, dtype=object)); return
    ma = manto(cu, r, vx * 1.1); gm, Wm = pesos(ma, cu, r); base_m = np.array([v.co for v in ma.data.vertices], np.float32); fm = [tuple(p.vertices) for p in ma.data.polygons]
    hom = lambda p: .9 if p.z > 1.362 and .07 < abs(p.x) < .17 else 0.0
    tela(ma, r, hom, .30, 1.8); print("manto", len(base_m), flush=True); Qm = corre(ma, 1, ult, sc)
    np.savez_compressed(arg("salida"), tunica=base_t, tunica_pose=Qt[-1], tunica_caras=np.array(fr, dtype=object), tunica_W=Wt, tunica_g=gt, manto=base_m, manto_pose=Qm[-1], manto_caras=np.array(fm, dtype=object), manto_W=Wm, manto_g=gm); print("GUARDADO", arg("salida"))


if __name__ == "__main__": main()
