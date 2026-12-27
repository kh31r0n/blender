"""Mide una mujer ya construida. Sale con error si algo se pasa de su límite.

    blender -b --factory-startup -P comprobar_mujer.py -- Maria.blend [--parte todo|poses|andar] [--mitad 0|1]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hojas as H
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import base as B, cuerpo_mujer as CM, movimientos_mujer as MM, mujer as MU, rostro as RO

mal = []
def mide(n, v, tope, u="mm"): ok = v <= tope; print(f"COMPROBAR {'bien' if ok else 'MAL '} {n}: {v:.2f} {u} (tope {tope} {u})", flush=True); ok or mal.append(n)
def puntos(o, dg): e = o.evaluated_get(dg); V = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], [tuple(p.vertices) for p in e.data.polygons]
def mallas(tipos, *n):
    """Deja solo los modificadores que mueven la tela: ni grosor ni tinta."""
    for o in bpy.data.objects:
        o.hide_viewport = False
        for m in o.modifiers: m.show_viewport = m.type in tipos
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
def arbol(q, f=None): return BVHTree.FromPolygons([Vector(p) for p in q[0]], q[1] if f is None else [c for c, k in zip(q[1], f) if k])


a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d: a[a.index("--" + k) + 1] if "--" + k in a else d; parte, mitad = arg("parte", "todo"), int(arg("mitad", -1)); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); print("COMPROBAR ==", os.path.basename(a[0]), parte, mitad if mitad >= 0 else ""); r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); ob = bpy.data.objects
for o in ob:   # los controladores de visibilidad estorban para medir
    if o.type == "MESH" and o.animation_data:
        for p in ("hide_viewport", "hide_render"): o.driver_remove(p)
dg = mallas({"ARMATURE", "NODES"}); TELA = [n for n in ("Túnica", "Manga.L", "Manga.R", "Manto") if n in ob]
def suelo(): return {la: min(puntos(ob[f"{n}.{la}"], dg)[0][:, 2].min() for n in ("Suela",)) * 1000 for la in "LR"}
# La manga se mide hasta 88 píxeles del eje: más afuera está la orilla del manto (92) y la manga sale por su lado, no a través de él
def asoma(prenda, dentro, vale):
    """Milímetros que lo de dentro queda por fuera de la prenda, visto desde detrás (+Y) o delante (-Y). Más de 12 cm es que el rayo pasó por debajo de la orilla y dio en la otra cara."""
    t, (V, _) = arbol(puntos(ob[prenda], dg)), puntos(ob[dentro], dg); m = 0
    for p in V[vale(V)][::7]:
        for s in (1, -1):
            h = t.ray_cast(Vector((p[0], s * 2, p[2])), Vector((0, -s, 0)))[0]
            if h is not None and 0 < s * (p[1] - h.y) < .12: m = max(m, s * (p[1] - h.y) * 1000)
    return m


if parte in ("todo", "poses"):
    import prendas_mujer as PR
    bpy.data.objects.remove(ob["Cámara de lámina"]) if "Cámara de lámina" in ob else None
    MM.poner(r, "Lámina"); q = {n: puntos(ob[n], dg)[0] for n in TELA}; [setattr(m, "show_viewport", False) for n in TELA for m in ob[n].modifiers if m.type == "NODES"]; bpy.context.view_layer.update(); mide(f"en la lámina, la ropa queda como se midió ({len(q)} prendas)", max(np.abs(q[n] - puntos(ob[n], dg)[0]).max() for n in q) * 1000, 1.0); [setattr(m, "show_viewport", True) for n in TELA for m in ob[n].modifiers if m.type == "NODES"]
    z = [puntos(ob[n], dg)[0][:, 2].max() for n in ("Pelo",)]; mide("estatura frente a la hoja (sin manto)", abs(max(z) - (704 - 119) * H.MM) * 1000, 12)
    for n in MM.POSES:
        MM.poner(r, n); s = suelo(); mide(f"{n}: pies en el suelo", max(abs(v) for v in s.values()), 5); mide(f"{n}: la pantorrilla no asoma por la túnica", asoma("Túnica", "Pies", lambda V: V[:, 2] > .20), 2)
        cab = arbol(puntos(ob["Cabeza"], dg)); 
        if "Manto" in ob: man = {la: puntos(ob[f"Manga.{la}"], dg)[0] for la in "LR"}; t = arbol(puntos(ob["Manto"], dg)); mm_ = [0.0]; [mm_.append((p[1] - h.y) * 1000) for la in "LR" for p in man[la][::11] if .75 < p[2] < 1.15 and p[1] > .03 and abs(p[0]) < 88 * H.MM and (h := t.ray_cast(Vector((p[0], 2, p[2])), Vector((0, -1, 0)))[0]) is not None and p[1] > h.y]; mide(f"{n}: la manga no atraviesa el manto por detrás", max(mm_), 4)
    b = r.pose.bones["cabeza"]; me = ob["Cabeza"]; MM.poner(r, "Lámina"); q = puntos(me, dg)[0]
    for k in RO.EXPRESIONES:
        if k.startswith("mirada") or k in ("entrecejo",): continue
        MU.expresion(r, **{k: 1}); d = max(np.abs(puntos(o, dg)[0] - w).max() if len(puntos(o, dg)[0]) == len(w) else 1 for o, w in ((me, q),)); otros = [o for o in ob if o.type == "MESH" and o.name != "Pelo" and o.data.shape_keys and any(abs(s.value) > .01 for s in o.data.shape_keys.key_blocks[1:])]; ok = d > 1e-4 or otros; print(f"COMPROBAR {'bien' if ok else 'MAL '} control de cara «{k}»"); ok or mal.append(k)
if parte in ("todo", "andar"):
    N = 24; m = MM.medidas(r); bajo, alto, asa, mang = [], [], [], []
    for i in range(N):
        if mitad >= 0 and i % 2 != mitad: continue
        CM.posar(r, MM.paso_caminando(i / N, m)); s = suelo(); bajo.append(min(s.values())); asa.append(asoma("Túnica", "Pies", lambda V: V[:, 2] > .22)); t = arbol(puntos(ob["Manto"], dg)) if "Manto" in ob else None
        if t: mang += [0.0] + [(p[1] - h.y) * 1000 for la in "LR" for p in puntos(ob[f"Manga.{la}"], dg)[0][::11] if .75 < p[2] < 1.15 and p[1] > .03 and abs(p[0]) < 88 * H.MM and (h := t.ray_cast(Vector((p[0], 2, p[2])), Vector((0, -1, 0)))[0]) is not None and p[1] > h.y]
    mide("caminar: ningún pie bajo el suelo", max(0, -min(bajo)), 6); mide("caminar: siempre hay un pie apoyado", max(bajo), 6); mide("caminar: la pantorrilla no asoma por la túnica", max(asa), 4); mang and mide("caminar: la manga no atraviesa el manto por detrás", max(mang), 6)
    Z = MM.ZANCADA * 2; y = [MM._pie(f, m)[0] + Z * f for f in np.linspace(.10, .30, 11)]; mide("caminar: el pie apoyado no patina", (max(y) - min(y)) * 1000, 6)
print("COMPROBAR resultado:", "todo bien" if not mal else f"{len(mal)} fallos: {', '.join(mal)}"); sys.exit(bool(mal))
