"""Comprueba el personaje: poses de la biblioteca, IK, expresiones, caída de la ropa y materiales.

    blender -b Jesus_anime.blend --factory-startup -P comprobar.py
"""
import os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI]
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import jesus as J, poses, cabeza as K

r = bpy.data.objects["Esqueleto de Jesús"]; vl = bpy.context.view_layer; mal = []
def di(n, ok, d=""): print(f"{'BIEN' if ok else 'MAL '} {n} {d}"); None if ok else mal.append(n)
def puntos(o): e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", q); return q.reshape(-1, 3)

# las poses guardadas como asset dan lo mismo que las de poses.py
for n, p in poses.POSES.items():
    J.poner(r, n); a = {b.name: b.matrix.copy() for b in r.pose.bones}; J.poner(r, "De pie" if n != "De pie" else "Agachado"); r.pose.apply_pose_from_action(bpy.data.actions[n], evaluation_time=1); r.update_tag(); vl.update(); d = max((r.pose.bones[k].matrix.translation - m.translation).length for k, m in a.items()); di(f"pose «{n}» desde la biblioteca", d < 1e-4, f"desvío {d * 1000:.3f} mm")
# IK: manos y pies llegan a su control
J.poner(r, "Agachado")
for L in "LR":
    for h, c in (("mano", "ctrl mano"), ("pie", "ctrl pie")): d = (r.pose.bones[f"{h}.{L}"].head - r.pose.bones[f"{c}.{L}"].head).length; di(f"IK {h}.{L}", d < .06, f"a {d * 1000:.0f} mm del control")
# la ropa posada llega a su forma prevista (la simulación, alisada y con el manto separado de la túnica)
def malla(o, solo_hueso):
    ms = [m for m in o.modifiers if solo_hueso and m.type != "ARMATURE" and m.show_viewport]
    for m in ms: m.show_viewport = False
    vl.update(); q = puntos(o); [setattr(m, "show_viewport", True) for m in ms]; return q
cu = bpy.data.objects["Cuerpo"]
for n in ("De pie", "Agachado"):
    J.poner(r, n); D = np.load(os.path.join(os.path.dirname(AQUI), "construido", f"tela_{n.replace(' ', '_')}.npz"), allow_pickle=True); q = {}; F = {}; fin = {}
    for o, k in (("Túnica", "tunica"), ("Manto", "manto")):
        F[k] = J.lista(D, k); q[k] = malla(bpy.data.objects[o], True); fin[k] = J.caida(D, k)
        d = np.linalg.norm(q[k] - fin[k], axis=1) * 1000; e = np.linalg.norm(q[k] - D[k + "_pose"], axis=1) * 1000; di(f"{o} en «{n}» llega a su forma", d.max() < 2, f"máx. {d.max():.2f} mm; frente a la simulación sin alisar, p50 {np.median(e):.1f} y p95 {np.percentile(e, 95):.1f} mm")
    falta, sobra = J.revisar_piel(cu, D); gi = cu.vertex_groups["a la vista"].index; vis = {v.index for v in cu.data.vertices if any(x.group == gi and x.weight > .5 for x in v.groups)}
    di(f"sin huecos de piel en «{n}»", not falta, f"{len(falta)} vértices"); di(f"la piel no atraviesa la ropa en «{n}»", not sobra & vis, f"{len(sobra & vis)} vértices")
# expresiones: cada propiedad mueve algo
hb = r.pose.bones["cabeza"]; cara = [o for o in bpy.data.objects if o.data and getattr(o.data, "shape_keys", None) and o.parent_type == "BONE"]; J.poner(r, "De pie"); base = {o.name: puntos(o) for o in cara}
for k in K.EXPRESIONES:
    hb[k] = 1.0; r.update_tag(); vl.update(); m = max(np.abs(puntos(o) - base[o.name]).max() for o in cara) if not k.startswith("mirada") else abs(bpy.data.objects["Ojo.L"].evaluated_get(bpy.context.evaluated_depsgraph_get())[k]); hb[k] = 0.0; di(f"expresión {k}", m > .0005, f"{m * 1000:.1f}")
# colores: todos los materiales vienen de la gama
gm = set(__import__("gama").GAMA); us = {m.name: m.get("gama") for m in bpy.data.materials if m.users and not m.name.startswith("Dots")}; di("materiales con colores de la gama", all(v and all(c.strip() in gm for c in v.split(",")) for v in us.values()), f"{len(us)} materiales; {[n for n, v in us.items() if not v]}")
print("RESULTADO", "todo bien" if not mal else f"{len(mal)} fallos: {mal}")
