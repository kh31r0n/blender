"""Mide un personaje ya construido. Sale con error si algo se pasa de su límite.

    blender -b --factory-startup -P comprobar_personaje.py -- Antagonista.blend [Otro.blend …]
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import base as B, traje as TR, calzado as CZ, movimientos as MV

mal = []
def mide(n, v, tope, u="mm"): ok = v <= tope; print(f"COMPROBAR {'bien' if ok else 'MAL '} {n}: {v:.2f} {u} (tope {tope} {u})"); ok or mal.append(n)
def puntos(o, dg): e = o.evaluated_get(dg); me = e.to_mesh(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); M = np.array(o.matrix_world); F = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], F
def solo(tipos):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport = m.type in tipos
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()


def uno(ruta):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ruta)); print("COMPROBAR ==", os.path.basename(ruta)); r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); ob = bpy.data.objects
    MV.poner(r, "Lámina"); J = B.articulaciones(r); dg = solo({"ARMATURE"}); d = [np.abs(puntos(ob[p.nombre], dg)[0] - p.V).max() * 1000 for p in TR.construir() + CZ.construir(J) if p.nombre in ob]; mide(f"la ropa vuelve a la lámina ({len(d)} piezas)", max(d), .1)
    zap = [o for o in ob if o.name.startswith(("Suela", "Zapato"))]; suelo = lambda: {la: min(puntos(o, dg)[0][:, 2].min() for o in zap if o.name.endswith(la)) * 1000 for la in "LR"}
    for n in MV.POSES: MV.poner(r, n); s = suelo(); mide(f"{n}: pies en el suelo", max(abs(v) for v in s.values()), 5)
    def hundida(las="LR"):
        """Caras visibles de las manos que cruzan el pantalón o la chaqueta."""
        ma = ob["Manos"]; gi = ma.vertex_groups["a la vista"].index; ve = np.array([any(g.group == gi for g in v.groups) for v in ma.data.vertices]); V, F = puntos(ma, dg); tela = {n: puntos(ob[n], dg) for n in ("Pantalón", "Chaqueta")}; de = np.zeros(len(V), bool)
        for la in las: h = r.pose.bones[f"mano.{la}"]; m, b = (np.array(r.matrix_world @ q) for q in (h.head, h.tail)); e = (b - m) / np.linalg.norm(b - m); de |= (np.linalg.norm(V - m, axis=1) < .22) & ((V - m) @ e > .015) & (V[:, 0] * (1 if la == "L" else -1) > 0)
        a = BVHTree.FromPolygons([Vector(p) for p in V], [f for f in F if all(ve[i] and de[i] for i in f)]); return sum(len({q[0] for q in a.overlap(BVHTree.FromPolygons([Vector(p) for p in tela[n][0]], tela[n][1]))}) for n in tela)
    for n in ("Lámina", "De pie", "Señalar"): MV.poner(r, n); mide(f"{n}: manos fuera de la ropa", hundida(), 0, "caras")
    alto, hu, N = [], [], 24; ap = []
    for i in range(N):
        B.posar(r, MV.paso_caminando(i / N)); s = suelo(); alto.append(min(s.values())); ap.append(s); hu.append(hundida()) if i % 2 == 0 else None
    mide("caminar: ningún pie bajo el suelo", max(0, -min(alto)), 6); mide("caminar: siempre hay un pie apoyado", max(alto), 6); mide("caminar: manos fuera de la ropa", max(hu), 0, "caras")
    Z = MV.ZANCADA * 2; y = [MV._pie(f)[0] + Z * f for f in np.linspace(.12, .30, 10)]; mide("caminar: el pie apoyado no patina", (max(y) - min(y)) * 1000, 6)
    return sorted(b.name for b in r.data.bones), {o.name for o in ob if o.type == "MESH"}


F = sys.argv[sys.argv.index("--") + 1:]; X = [uno(f) for f in F]
for f, x in zip(F[1:], X[1:]): igual = x[0] == X[0][0]; print(f"COMPROBAR {'bien' if igual else 'MAL '} {os.path.basename(f)}: mismo esqueleto; {len(x[1] & X[0][1])} piezas con el mismo nombre"); igual or mal.append("esqueleto")
print("COMPROBAR resultado:", "todo bien" if not mal else f"{len(mal)} fallos: {', '.join(mal)}"); sys.exit(bool(mal))
