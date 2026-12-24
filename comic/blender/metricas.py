# METRICAS de composicion de un fotograma (previa del estilo tecnico): lo que un revisor no puede juzgar a ojo con fiabilidad.
# Proyecta en pantalla las piezas que se ven y lanza rayos desde la camara para saber cuanto se tapa. Las usa arte.fallos.
#   piezas: {id: caja en pantalla (0-1, y hacia arriba), dentro (parte de la caja en cuadro), vista (parte que se ve desde la camara)}
import json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wcv

def _visible(ob): return ob is not None and not ob.hide_render

def _caja(sc, cam, ob):
    M = ob.matrix_world; pts = [wcv(sc, cam, M @ Vector(c)) for c in ob.bound_box]; return [min(p.x for p in pts), min(p.y for p in pts), max(p.x for p in pts), max(p.y for p in pts)]

def _parte_dentro(c):
    w, h = c[2] - c[0], c[3] - c[1]
    return max(0.0, min(c[2], 1) - max(c[0], 0)) * max(0.0, min(c[3], 1) - max(c[1], 0)) / max(1e-9, w * h)

def _vista(sc, dg, cam, ob, familia, n=60):
    """Parte de los vertices (de los que miran a camara) sin nada opaco delante. familia: objetos que son la propia pieza."""
    me = ob.data; M = ob.matrix_world; N = M.to_3x3().inverted_safe().transposed(); o = cam.matrix_world.translation; vs = me.vertices; paso = max(1, len(vs) // (n * 3)); ok = t = 0
    for i in range(0, len(vs), paso):
        p = M @ vs[i].co; d = p - o
        if (N @ vs[i].normal).dot(d) >= 0: continue
        t += 1; dist = d.length; d.normalize(); q = o.copy(); resta = dist - 0.004; libre = True
        for _ in range(6):                                                # atraviesa cristales y lo propio
            hay, loc, _, idx, hob, _ = sc.ray_cast(dg, q, d, distance=max(1e-4, resta))
            if not hay: break
            mats = hob.data.materials if hasattr(hob.data, "materials") else []; nom = mats[0].name if len(mats) else ""
            if hob.name in familia or not hob.visible_camera or "cristal" in nom or "acrilico" in nom or "vidrio" in nom:
                av = (loc - q).length + 0.002; q = q + d * av; resta -= av
                if resta <= 0: break
                continue
            libre = False; break
        ok += libre
        if t >= n: break
    return ok / t if t else 1.0

def medir(sc, escena, f):
    """Metricas del fotograma f de una escena del guion. escena: dict del guion."""
    indice = json.loads(sc["comic_indice"]); sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera; out = {}
    for pid, v in indice["piezas"].items():
        ob = bpy.data.objects.get(v["objeto"])
        if not _visible(ob) or ob.type not in ("MESH", "CURVE"): continue
        c = _caja(sc, cam, ob.evaluated_get(dg)); dentro = _parte_dentro(c)
        if dentro <= 0: continue
        fam = {ob.name} | {ch.name for ch in ob.children_recursive}
        out[pid] = dict(caja=[round(x, 3) for x in c], dentro=round(dentro, 3), forma=v["forma"],
                        vista=round(_vista(sc, dg, cam, ob, fam), 2) if ob.type == 'MESH' and v["forma"] != "peana" and dentro > 0.5 else None)
        le = bpy.data.objects.get(pid + "_cartel")
        if _visible(le):
            lc = _caja(sc, cam, le.evaluated_get(dg)); out[pid]["cartel"] = dict(caja=[round(x, 3) for x in lc], dentro=round(_parte_dentro(lc), 3))
    c = escena["camara"]; foco = [q for q in dict.fromkeys((c.get("objetivos") or []) + [c.get("objetivo")] + (escena.get("resaltar") or [])) if q in out and out[q]["forma"] != "manguera"]
    cuerpo = [q for q in out if out[q]["forma"] != "manguera"]
    def union(ids): return [round(f_([out[i]["caja"][k] for i in ids]), 3) for k, f_ in enumerate((min, min, max, max))] if ids else None
    return dict(piezas=out, foco=foco, caja_foco=union(foco), caja_total=union(cuerpo), lente=cam.data.type)
