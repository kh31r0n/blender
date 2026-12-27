"""Comprueba Jesus_anime_v5.blend: la cabeza es la aprobada, el cuerpo es el de la v3 y nada atraviesa la ropa.

    blender -b --factory-startup -P capas/comprobar_union.py -- Jesus_anime_v5.blend [cabeza|cuerpo|poses1|poses2|expresiones]
"""
import math, os, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [ANIME, AQUI, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree
import jesus as J, poses, ropa, cabeza as K, vistas as V

A = sys.argv[sys.argv.index("--") + 1:]; RUTA = os.path.abspath(A[0]); PARTE = A[1] if len(A) > 1 else None; mal = []; ESQ = "Esqueleto de Jesús"
def di(n, ok, d=""): print(f"{'BIEN' if ok else 'MAL '} {n} {d}"); None if ok else mal.append(n)
def abre(f): bpy.ops.wm.open_mainfile(filepath=f); return bpy.data.objects.get(ESQ) or bpy.data.objects["Control"]


def malla(n, solo_huesos=False):
    o = bpy.data.objects[n]; ms = [m for m in o.modifiers if m.show_viewport and (m.type == "SOLIDIFY" and "nea" in m.name or solo_huesos and m.type not in ("ARMATURE", "NODES"))]
    for m in ms: m.show_viewport = False
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); M = np.array(e.matrix_world); P, F = ropa.datos(e); P = P @ M[:3, :3].T + M[:3, 3]
    for m in ms: m.show_viewport = True
    return P, F


def cabeza():
    """La cara y el pelo, desde las cámaras de los dibujos, contra el archivo aprobado: hasta la barba tienen que salir iguales."""
    im = {}
    with tempfile.TemporaryDirectory() as t:
        for f in (os.path.join(ANIME, "Jesus_cabeza_v2.blend"), RUTA):
            r = abre(f); sc = bpy.context.scene; sc.render.film_transparent = True; sc.eevee.taa_render_samples = 16; b = r.pose.bones["cabeza"]; bpy.context.view_layer.update(); G = b.matrix @ b.bone.matrix_local.inverted()
            for v in "FAB":
                V.camara(v, 1); bpy.context.view_layer.update(); sc.camera.matrix_world = G @ sc.camera.matrix_world; sc.render.filepath = os.path.join(t, "x.png"); bpy.ops.render.render(write_still=True); q = bpy.data.images.load(sc.render.filepath, check_existing=False); w, h = q.size; a = np.empty(w * h * 4, np.float32); q.pixels.foreach_get(a); im.setdefault(v, []).append(a.reshape(h, w, 4)[::-1])
    for v, y in (("F", 440), ("A", 420), ("B", 420)): d = np.abs(im[v][0][:y] - im[v][1][:y]).max(2); di(f"cabeza igual a la aprobada, vista {v}", (d > .1).mean() < .001, f"{(d > .1).sum()} píxeles distintos de {d.size}")


def cuerpo():
    """Manto, manos, pies, cíngulo y sandalias en las dos poses: los mismos puntos que en la v3. La túnica solo cambia junto al cuello."""
    N = ("Manto", "Cíngulo", "Correas.L", "Correas.R", "Suela.L", "Suela.R", "Tinta del manto", "Túnica"); X = []
    for f in (os.path.join(ANIME, "Jesus_anime_v3.blend"), RUTA): r = abre(f); X.append({(p, n): (J.poner(r, p), malla(n, True)[0])[1] for p in poses.POSES for n in N})
    for p in poses.POSES:
        d = max(np.abs(X[0][p, n] - X[1][p, n]).max() for n in N[:-1]); di(f"cuerpo y manto como en la v3 en «{p}»", d < 1e-5, f"máx. {d * 1000:.3f} mm"); a, b = X[0][p, "Túnica"], X[1][p, "Túnica"]; m = np.linalg.norm(a - b, axis=1) > 2e-4; di(f"la túnica solo cambia en el escote en «{p}»", a[m, 2].min() > 1.18, f"{m.sum()} puntos, por encima de z = {a[m, 2].min():.2f} m")


def girar(r, g):
    for h, f in (("cuello", .35), ("cabeza", .65)): m = r.data.bones[h].matrix_local.to_quaternion(); q = Quaternion().slerp(Euler([math.radians(a) for a in g]).to_quaternion(), f); r.pose.bones[h].rotation_quaternion = m.inverted() @ q @ m
    r.update_tag(); bpy.context.view_layer.update()


def hundido(P, telas, hondo=.05):
    """Cuánto se mete cada punto por debajo de la tela, medida sin su grosor: así la cara de dentro no engaña (lo que cae dentro del escote no cuenta)."""
    out = np.zeros(len(P))
    for b, bo in telas:
        for i, p in enumerate(P):
            q, n, _, l = b.find_nearest(Vector(p), hondo)
            if q is not None and (s := (Vector(p) - q).dot(n)) < 0 and abs(s) > .7 * l and np.linalg.norm(bo - p, axis=1).min() > .012: out[i] = max(out[i], -s)
    return out


def poses_de(r, MITAD=slice(None)):
    ob = bpy.data.objects
    for n, p, g in (("Con el manto", "Con el manto", (0, 0, 0)), ("Saludo", "Saludo", None), ("cabeza 30° a su izquierda", "Con el manto", (0, 0, 30)), ("cabeza 30° a su derecha", "Con el manto", (0, 0, -30)), ("mirando abajo 18°", "Con el manto", (18, 0, 0)), ("mirando arriba 15°", "Con el manto", (-15, 0, 0)))[MITAD]:
        J.poner(r, p); girar(r, g) if g else None; te = []
        for t in ("Túnica", "Manto"): P, F = malla(t, True); te.append((BVHTree.FromPolygons([Vector(x) for x in P], F), P[sorted(ropa.bordes(F))]))
        P = malla("Mechones")[0]; P = P[P[:, 2] < 1.46]; h = hundido(P, te); di(f"el pelo no se hunde en la ropa: {n}", (h > .004).mean() < .02, f"{(h > .004).sum()} de {len(P)} puntos a más de 4 mm; máx. {h.max() * 1000:.1f} mm")
        B, Fb = malla("Busto"); fuera = 0
        for x in B[(B[:, 2] < 1.42)]:
            q, no, _, l = te[0][0].find_nearest(Vector(x), .03)
            if q is not None and (s := (Vector(x) - q).dot(no)) > .001 and s > .7 * l and np.linalg.norm(te[0][1] - x, axis=1).min() > .015: fuera += 1
        di(f"la piel no atraviesa la túnica: {n}", fuera == 0, f"{fuera} puntos")
        bt = BVHTree.FromPolygons([Vector(x) for x in B], Fb); es = [x for x in te[0][1] if x[2] > 1.23 and abs(x[0]) < .16]; hu = max((bt.find_nearest(Vector(x), .2)[3] or .2) for x in es)
        # por dentro del escote no puede faltar piel: cada orilla del busto tiene que quedar bajo la túnica
        ori = B[sorted(ropa.bordes(Fb))]; vis = [x for x in ori if x[2] > 1.2 and (h := te[0][0].find_nearest(Vector(x), .06))[0] is not None and (Vector(x) - h[0]).dot(h[1]) > -.3 * h[3] and h[3] > .002]; di(f"la piel llega al borde del escote: {n}", hu < .017 and not vis, f"a {hu * 1000:.1f} mm como mucho; {len(vis)} orillas a la vista")


def expresiones(r):
    ob = bpy.data.objects; hb = r.pose.bones["cabeza"]; J.poner(r, ropa.POSE); cara = [o for o in ob if o.type == "MESH" and o.data.shape_keys and o.parent_type == "BONE"]; base = {o.name: malla(o.name)[0] for o in cara}
    for k in K.EXPRESIONES:
        hb[k] = 1.0; r.update_tag(); bpy.context.view_layer.update(); m = abs(ob["Ojo.L"].evaluated_get(bpy.context.evaluated_depsgraph_get())[k]) if k.startswith("mirada") else max(np.abs(malla(o.name)[0] - base[o.name]).max() for o in cara); hb[k] = 0.0; di(f"expresión {k}", m > .0005, f"{m:.4f}")
    hb["boca_A"] = 1.0; r.update_tag(); bpy.context.view_layer.update(); D = malla("Barba")[0] - base["Barba"]; di("la mandíbula baja con la boca", -D[:, 2].min() > .004, f"{-D[:, 2].min() * 1000:.1f} mm")
    gm = set(__import__("gama").GAMA); us = {m.name: m.get("gama") for m in bpy.data.materials if m.users and not m.name.startswith("Dots")}; di("materiales con colores de la gama", all(v and all(c.strip() in gm for c in v.split(",")) for v in us.values()), f"{len(us)}; fuera: {[k for k, v in us.items() if not v]}"); di("imágenes dentro del archivo", all(i.packed_file for i in bpy.data.images if i.source == "FILE")); di("sin bibliotecas enlazadas", not bpy.data.libraries)


for n, f in (("cabeza", cabeza), ("cuerpo", cuerpo), ("poses1", lambda: poses_de(abre(RUTA), slice(0, 3))), ("poses2", lambda: poses_de(abre(RUTA), slice(3, 6))), ("expresiones", lambda: expresiones(abre(RUTA)))):
    if PARTE in (None, n): f()
print("RESULTADO", PARTE or "", "todo bien" if not mal else f"{len(mal)} fallos: {mal}")
