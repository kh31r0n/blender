"""Mide un hombre del pueblo ya construido. Sale con error si algo se pasa de su límite.

    blender -b --factory-startup -P comprobar_aldeano.py -- Pescador.blend [Otro.blend …]
"""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import papel as L, cuerpo_robusto as CU
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import base as B, prendas as PR, faenas as FA, utensilios as UT

mal = []
def mide(n, v, tope, u="mm", menor=True): ok = v <= tope if menor else v >= tope; print(f"COMPROBAR {'bien' if ok else 'MAL '} {n}: {v:.2f} {u} ({'tope' if menor else 'mínimo'} {tope} {u})", flush=True); ok or mal.append(n)
def malla(o, dg): e = o.evaluated_get(dg); me = e.to_mesh(); V, N = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); me.vertices.foreach_get("normal", N); M = np.array(o.matrix_world); F = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], N.reshape(-1, 3) @ M[:3, :3].T, F


def solo(tipos):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport = m.type in tipos
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()


def silueta(r):
    """Cuánto coincide el contorno con el de la hoja, por vistas (intersección entre unión)."""
    FA.poner(r, "Lámina"); sc = bpy.context.scene; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; sc.eevee.taa_render_samples = 4; import tempfile; d = tempfile.mkdtemp()
    for v, tope in (("F", 92), ("D", 92), ("P", 86)):   # de perfil, la hoja dibuja la otra pierna adelantada
        L.camara(v, None, 2); f = os.path.join(d, v + ".png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, 3] > .5; m = np.load(os.path.join(AQUI, "construido", f"hoja_{v}.npz"))["material"] > 0; y0, x1 = int((232 - L.CAJA[v][1]) * 2), None; a, m = a[y0:m.shape[0], :m.shape[1]], m[y0:a.shape[0], :a.shape[1]]; q = slice(None), slice(0, (930 - 722) * 2 if v == "D" else None); os.remove(f); bpy.data.images.remove(im); mide(f"contorno del cuello a los pies, vista {v}", 100 * (a[q] & m[q]).sum() / (a[q] | m[q]).sum(), tope, "%", False)
    os.rmdir(d)


def uno(ruta):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ruta)); nom = os.path.basename(ruta)[:-6]; print("COMPROBAR ==", nom); r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); ob = bpy.data.objects
    faltan = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file]; mide("texturas fuera del archivo", len(faltan), 0, "")
    import gama; mide("materiales con colores fuera de la gama", len([m.name for m in bpy.data.materials if m.get("gama") and any(c.strip().removeprefix("Uña de ") not in gama.GAMA for c in m["gama"].split(","))]), 0, ""); mide("acciones en la biblioteca", len([a for a in bpy.data.actions if a.asset_data]), len(FA.POSES) + 4, "", False)
    if nom == "Pescador": z, r.delta_location.z = r.delta_location.z, 0; silueta(r); r.delta_location.z = z
    # la ropa vuelve al sitio donde se midió (la hoja se mide sin levantar al personaje por la suela)
    fi = json.load(open(os.path.join(AQUI, "fichas", nom.lower() + ".json"))) if os.path.exists(os.path.join(AQUI, "fichas", nom.lower() + ".json")) else {}; suela, r.delta_location.z = r.delta_location.z, 0; FA.poner(r, "Lámina"); dg = solo({"ARMATURE"}); q = [PR.orientar(PR.tunica(roto=fi.get("escote_roto", False))), PR.manga(-1), PR.manga(1), PR.faja(), *PR.cabos(), PR.pernera(-1), PR.pernera(1)]; mide(f"la ropa vuelve a la hoja ({len(q)} piezas)", max(np.abs(malla(ob[p.nombre], dg)[0] - p.V).max() * 1000 for p in q if p.nombre in ob), .5)
    # pies y suelo
    r.delta_location.z = suela
    pies = [o for o in ob if o.name.startswith("Suela")] or [ob["Cuerpo"]]; de_pie = [n for n in FA.POSES if not any(k in n for k in ("odillas", "Remendar"))]; peor = {}
    for n in FA.POSES:
        FA.poner(r, n); dg = bpy.context.evaluated_depsgraph_get(); z = [min(malla(o, dg)[0][:, 2]) * 1000 for o in pies]
        if n in de_pie: peor[n] = max(abs(v) for v in z)
        else: peor[n] = max(0.0, -min(z) - 2)
    n = max(peor, key=peor.get); mide(f"pies en el suelo en las {len(peor)} poses (la peor, {n})", peor[n], 6)
    # la piel no asoma por la tela: los puntos del tronco, los brazos y los muslos que la ropa tapa en la hoja siguen tapados en cada pose
    dg = solo({"ARMATURE"}); cu = ob["Cuerpo"]; gi = cu.vertex_groups["a la vista"].index; ve = np.array([any(g.group == gi for g in v.groups) for v in cu.data.vertices]); ts = [ob[n] for n in ("Túnica", "Manga.L", "Manga.R", "Calzón.L", "Calzón.R") if n in ob]
    def fuera():
        dg = bpy.context.evaluated_depsgraph_get(); V, N, _ = malla(cu, dg); Q, F, k = [], [], 0
        for o in ts: v, _, f = malla(o, dg); Q.append(v); F += [tuple(i + k for i in g) for g in f]; k += len(v)
        t = BVHTree.FromPolygons([Vector(v) for v in np.concatenate(Q)], F); ta = np.zeros(len(V), bool); aso = ta.copy()
        for i in np.nonzero(ve)[0]:
            p, n = Vector(V[i]), Vector(N[i]); ta[i] = t.ray_cast(p + n * .0005, n, .07)[0] is not None
            if not ta[i]: h = t.ray_cast(p, -n, .012); aso[i] = h[0] is not None and h[1].dot(n) > .3   # la tela está justo por debajo de la piel
        return ta, aso
    FA.poner(r, "Lámina"); ta0, a0 = fuera(); peor = {n: 0.0 for n in FA.POSES}; peor["Lámina"] = 100 * a0.sum() / max(ta0.sum(), 1)
    for n in FA.POSES:
        if n != "Lámina": FA.poner(r, n); _, a = fuera(); peor[n] = 100 * (a & ta0).sum() / max(ta0.sum(), 1)
    for n in sorted(peor, key=peor.get)[-3:]: mide(f"piel que asoma por la tela, {n}", peor[n], 4, "%")
    # caminata: el ciclo cierra y el pie apoyado no patina
    e = lambda f: (FA.posar(r, FA.paso_caminando(f)), B.articulaciones(r))[1]; a, b = e(0), e(1.0); mide("el ciclo de caminar cierra", max(np.abs(np.array(a[k]) - np.array(b[k])).max() for k in a) * 1000, .1); ap = [e(f)["pie.R"][0][1] - (-FA.ZANCADA / 2) - f * FA.ZANCADA * 2 for f in np.linspace(.12, .30, 7)]; mide("el pie apoyado no patina", (max(ap) - min(ap)) * 1000, 5)
    for n, p in (("remar", FA.paso_remando), ("recoger", FA.paso_recogiendo)): x, y = (p(f)["ctrl"] for f in (0.0, 1.0)); mide(f"el ciclo de {n} cierra", max(abs(i - j) for k in x for i, j in zip(x[k][0], y[k][0])) * 1000, .1)


if __name__ == "__main__":
    for f in sys.argv[sys.argv.index("--") + 1:]: uno(f)
    print(f"COMPROBAR resultado: {'todo bien' if not mal else str(len(mal)) + ' fuera de su límite'}"); sys.exit(1 if mal else 0)
