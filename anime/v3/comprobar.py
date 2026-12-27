"""Comprueba el personaje: poses de la biblioteca, IK, ropa, piel, expresiones, materiales y parecido de la cabeza con el dibujo.

    blender -b Jesus_anime_v3.blend --factory-startup -P comprobar.py
"""
import os, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, "medidas")]
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import jesus as J, poses, ropa, cabeza as K

r = bpy.data.objects["Esqueleto de Jesús"]; vl = bpy.context.view_layer; mal = []; ob = bpy.data.objects
def di(n, ok, d=""): print(f"{'BIEN' if ok else 'MAL '} {n} {d}"); None if ok else mal.append(n)
def puntos(o): e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", q); return q.reshape(-1, 3).astype(float)
def solo_huesos(o):
    ms = [m for m in o.modifiers if m.type != "ARMATURE" and m.show_viewport]
    for m in ms: m.show_viewport = False
    vl.update(); q = puntos(o); [setattr(m, "show_viewport", True) for m in ms]; return q

def comprobar_agarre(pose):
    """Cruces del puño cerrado con las dos prendas, incluido el grosor real, sin el contorno de tinta."""
    prendas = [ob["Manto"], ob["Túnica"]]
    lineas = [o.modifiers["Línea"] for o in [cu, *prendas] if o.modifiers["Línea"].show_viewport]
    try:
        for m in lineas:
            m.show_viewport = False
        vl.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cuerpo = cu.evaluated_get(dg)
        piel, caras = ropa.datos(cuerpo)
        grupos = {g.index for g in cuerpo.vertex_groups if g.name.endswith(".L") and g.name[-3].isdigit()}
        dedos = {v.index for v in cuerpo.data.vertices if sum(g.weight for g in v.groups if g.group in grupos) > .2}
        mano = BVHTree.FromPolygons([Vector(p) for p in piel], [f for f in caras if dedos.intersection(f)])
        telas = []
        for o in prendas:
            v, f = ropa.datos(o.evaluated_get(dg))
            b = BVHTree.FromPolygons([Vector(p) for p in v], f)
            telas.append(b)
            cruces = len(mano.overlap(b))
            di(f"dedos y {o.name} en «{pose}»", bool(dedos) and not cruces, f"{cruces} cruces")
        # Piel visible hasta donde la tapa el puño de la túnica, en la cámara del cuerpo.
        xy = ropa.ver(piel)
        x, y = xy.T
        zona = np.where((x > 380) & (x < 575) & (y > 400) & (y < 530) & (piel[:, 1] < -.15))[0]
        visibles = [i for i in zona if not any((q := ropa.rayo(b, *xy[i])[0]) and q.y < piel[i, 1] for b in telas)]
        caja = np.r_[xy[visibles].min(0), xy[visibles].max(0)]
        di(f"mano del manto en «{pose}»", np.max(np.abs(caja - [420, 431, 517, 495])) <= 4, f"{caja.round(1)} px")
    finally:
        for m in lineas:
            m.show_viewport = True
        vl.update()


# las poses guardadas como asset dan lo mismo que las de poses.py
nom = list(poses.POSES)
for n in nom:
    J.poner(r, n); a = {b.name: b.matrix.copy() for b in r.pose.bones}; J.poner(r, nom[(nom.index(n) + 1) % len(nom)]); r.pose.apply_pose_from_action(bpy.data.actions[n], evaluation_time=1); r.update_tag(); vl.update(); d = max((r.pose.bones[k].matrix.translation - m.translation).length for k, m in a.items()); di(f"pose «{n}» desde la biblioteca", d < 1e-4, f"desvío {d * 1000:.3f} mm")
# IK: manos y pies llegan a su control
J.poner(r, "Saludo")
for L in "LR":
    for h, c in (("mano", "ctrl mano"), ("pie", "ctrl pie")): d = (r.pose.bones[f"{h}.{L}"].head - r.pose.bones[f"{c}.{L}"].head).length; di(f"IK {h}.{L}", d < .02, f"a {d * 1000:.0f} mm del control")
D = J.cargar(); cu = ob["Cuerpo"]; F = {k: J.caras(D, k) for k in ("tunica", "manto")}
# la ropa en reposo, con los huesos, vuelve a la forma dibujada
J.poner(r, ropa.POSE)
for k, n in J.PIEZAS: d = np.linalg.norm(solo_huesos(ob[n]) - D[k + "_v"], axis=1) * 1000; di(f"{n} llega a su forma", d.max() < 1, f"máx. {d.max():.2f} mm")
# en cada pose, la piel que se ve no atraviesa la ropa y el manto queda por fuera de la túnica
for n in nom:
    J.poner(r, n); comprobar_agarre(n); P = {k: solo_huesos(ob[o]) for k, o in J.PIEZAS[:2]}; bv = {k: BVHTree.FromPolygons([Vector(v) for v in P[k]], F[k]) for k in P}; su = [m for m in cu.modifiers if m.type in ("SUBSURF", "SOLIDIFY")]; [setattr(m, "show_viewport", False) for m in su]; vl.update(); piel = puntos(cu); [setattr(m, "show_viewport", True) for m in su]; sale = 0
    # En el saludo, un resto del puño con pesos de pierna podría estirarse sin cruzar la piel.
    bordes = np.array([(a, b) for f in F["tunica"] for a, b in zip(f, f[1:] + f[:1])])
    largo = np.linalg.norm(P["tunica"][bordes[:, 0]] - P["tunica"][bordes[:, 1]], axis=1)
    di(f"túnica sin picos en «{n}»", largo.max() < .025, f"arista máxima {largo.max() * 1000:.1f} mm")
    for k in P:
        bo = np.array(sorted(ropa.bordes(F[k]))); B = P[k][bo]
        for p in piel:
            q, no, _, l = bv[k].find_nearest(Vector(p), .03)
            if q is not None and (Vector(p) - q).dot(no) > .001 and (Vector(p) - q).normalized().dot(no) > .7 and np.linalg.norm(B - p, axis=1).min() > .03 and not any((r.pose.bones[h].head - Vector(p)).length < .20 for h in ("mano.L", "mano.R")): sale += 1; print("     ", k, p.round(3))
    di(f"la piel no atraviesa la ropa en «{n}»", sale == 0, f"{sale} vértices")
    g = [(lambda t: (Vector(p) - t[0]).dot(t[1]) if t[0] is not None else 1)(bv["tunica"].find_nearest(Vector(p), .03)) for p in P["manto"][::4]]; m = np.mean(np.array(g) < -.001); di(f"el manto no se mete en la túnica en «{n}»", m < .02, f"{m * 100:.1f} % de los puntos")
# expresiones: cada propiedad mueve algo
hb = r.pose.bones["cabeza"]; cara = [o for o in ob if o.data and getattr(o.data, "shape_keys", None) and o.parent_type == "BONE"]; J.poner(r, ropa.POSE); base = {o.name: puntos(o) for o in cara}
for k in K.EXPRESIONES:
    hb[k] = 1.0; r.update_tag(); vl.update(); m = max(np.abs(puntos(o) - base[o.name]).max() for o in cara) if not k.startswith("mirada") else abs(ob["Ojo.L"].evaluated_get(bpy.context.evaluated_depsgraph_get())[k]); hb[k] = 0.0; di(f"expresión {k}", m > .0005, f"{m * 1000:.1f}")
r.update_tag(); vl.update()
# colores: todos los materiales vienen de la gama
gm = set(__import__("gama").GAMA); us = {m.name: m.get("gama") for m in bpy.data.materials if m.users and not m.name.startswith("Dots")}; di("materiales con colores de la gama", all(v and all(c.strip() in gm for c in v.split(",")) for v in us.values()), f"{len(us)} materiales; {[n for n, v in us.items() if not v]}")
# parecido: silueta de la cabeza (pelo, cara y barba) contra el dibujo, de la coronilla a la barba, con las cámaras de las tres vistas
import comparar_cara as CC, tema_anime as T
sc = bpy.context.scene; T.render(sc, 100, 100, 8); sc.render.film_transparent = True; ref = CC.lee(os.path.join(AQUI, "referencia/jesus_cara_tres_vistas.jpg")); G = hb.matrix @ hb.bone.matrix_local.inverted()
with tempfile.TemporaryDirectory() as t:
    for v, hasta in (("F", 470), ("A", 440), ("B", 450)):
        CC.camara(v, 1); vl.update(); sc.camera.matrix_world = G @ sc.camera.matrix_world; sc.render.filepath = os.path.join(t, v + ".png"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(sc.render.filepath); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1][:hasta, :, 3] > .5; x0, y0, rw, rh = CC.VISTAS[v]; q = ref[y0:y0 + hasta, x0:x0 + rw]; b = q[..., 2] < q[..., 0] + .02; u = (a & b).sum() / (a | b).sum(); di(f"silueta de la cabeza, vista {v}", u >= {"F": .937, "A": .956, "B": .952}[v], f"coincide el {u * 100:.1f} %")
print("RESULTADO", "todo bien" if not mal else f"{len(mal)} fallos: {mal}")
