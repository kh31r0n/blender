"""Sandalias de tiras de la hoja: suela, banda de los dedos, tiras cruzadas del empeine, la del talón y las vueltas de cuero del tobillo.

Las correas se recortan de la propia piel del pie, así que se doblan con él. Todo se hace en reposo, con los pesos del cuerpo.
"""
import math
import papel as L, cuerpo_robusto as CU, pintura as PT
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ropa, acabado as A, base as B, tema_anime as T
from traje import Pieza, caras
from cabeza import paso
MM = L.MM


def _huesos(o, r): o.parent = r; m = o.modifiers.new("Esqueleto", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = True


def venda(la, P, W, n, tapa_pierna, nu=22, nv=60):
    """Vueltas de cuero en el tobillo, sobre la pierna, en la postura de la hoja."""
    s = 1 if la == "L" else -1; q = 2 * np.pi * np.arange(nv) / nv; t = np.linspace(0, 1, nu); y0, y1 = 720.5, 742.0; V = np.zeros((nu, nv, 3))
    for i in range(nu):
        y = y0 + (y1 - y0) * t[i]; m = (np.abs(L.alto(P[:, 2]) - y) < 5) & (np.sign(P[:, 0]) == s); c = (P[m].min(0) + P[m].max(0)) / 2
        for j in range(nv):
            d = Vector((math.sin(q[j]), -math.cos(q[j]), 0)); yy = y + 1.1 * math.sin(q[j] + (.6 if s > 0 else 2.4)); o = Vector((c[0], c[1], float(L.z(yy)))); h = tapa_pierna.ray_cast(o + d * .16, -d, .16)[0] or o + d * .035; r = (h - o).length + .0016 + .0007 * math.cos(2 * math.pi * (t[i] * 4 + .10 * math.sin(q[j] * 2 + s)) + math.pi) + .0008 * math.sin(math.pi * t[i]); V[i, j] = o + d * r
    p = Pieza(f"Venda del tobillo.{la}", V.reshape(-1, 3), caras(nu, nv, True), np.stack(np.meshgrid(np.arange(nv) / nv, t), -1).reshape(-1, 2), None, "venda", grosor=.0010, contorno=.0030, reves=True, nuv=(nu, nv), tubo=True); import prendas as PR; PR.orientar(p); b = [i for i, g in enumerate(n) if g in (f"pierna.{la}", f"pie.{la}")]; m = W[:, b].sum(1) > .9; p.W = PR.pesos_cuerpo(p.V, P[m], W[m][:, b], [n[i] for i in b], 10)
    p.op["pintado"] = PT.vueltas(620, 130, ((.20, .06, .4, 1), (.45, .08, 2.2, 1), (.72, .07, 4.0, 1), (.33, .14, 1.4, .45), (.60, .15, 5.2, .45)), .62, 2.4); return p


ALTO_SUELA = .0104   # lo que la suela baja de la planta: el personaje calzado se levanta eso para pisar en el suelo


def suela_y_correas(o, r, color):
    """Dos objetos por pie. o: cuerpo sin modificadores de forma, en reposo."""
    sal = []; me0 = o.data; P = CU.leer(o); cuero = PT.liso("Correas", color, .60, .06); sue = PT.liso("Suela", color, .46, .05); canto = T.plano("Canto de la suela", color, "Medio", .72)
    for la, s in (("L", 1), ("R", -1)):
        b = r.data.bones; to, bo, pu = b[f"pie.{la}"].head_local, b[f"dedos.{la}"].head_local, b[f"dedos.{la}"].tail_local; e = Vector((pu.x - to.x, pu.y - to.y, 0)).normalized(); lat = Vector((-e.y, e.x, 0)); lat = lat if lat.x * s > 0 else -lat; z0 = P[(P[:, 0] * s > 0)][:, 2].min(); q = P - np.array(to); ax, ay = q @ np.array(e), q @ np.array(lat); m = (P[:, 0] * s > 0) & (P[:, 2] < z0 + .034); ta = ax[(P[:, 0] * s > 0) & (P[:, 2] < z0 + .05)].min(); largo = ax[m].max() - ta; lim = (bo - to).dot(e)
        # contorno de la suela
        n = 26; iz, de = [], []
        for i in range(n + 1): x = largo * i / n; k = m & (np.abs(ax - ta - x) < largo / n * 1.1); iz.append(ay[k].max()); de.append(ay[k].min())
        iz, de = (np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid") for v in (np.array(iz), np.array(de))); con = [(largo * i / n, iz[i] + .0075) for i in range(1, n)] + [(largo + .010, iz[-1] * .6 + de[-1] * .4), (largo + .013, (iz[-1] + de[-1]) / 2), (largo + .010, iz[-1] * .4 + de[-1] * .6)] + [(largo * i / n, de[i] - .0065) for i in range(n - 1, 0, -1)] + [(-.009, de[0] * .7 + iz[0] * .3), (-.012, (iz[0] + de[0]) / 2), (-.009, iz[0] * .7 + de[0] * .3)]
        for _ in range(3): con = [(a[0] * f + c[0] * (1 - f), a[1] * f + c[1] * (1 - f)) for a, c in zip(con, con[1:] + con[:1]) for f in (.75, .25)]
        bm = bmesh.new(); W_ = lambda c, z, k=1.0: Vector((to.x, to.y, 0)) + e * (c[0] + ta) + lat * c[1] + Vector((0, 0, z)); capas = [[bm.verts.new(W_(c, z)) for c in con] for z in (z0 - CU.ALZA, z0 - .0055, z0 - .0045, z0 + .0030)]; k = len(con)
        for a, c in zip(capas, capas[1:]):
            for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], c[(i + 1) % k], c[i]))
        bm.faces.new(capas[0][::-1]); bm.faces.new(capas[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.material_index = 1 if len(f.verts) == 4 and abs(f.calc_center_median().z - (z0 - .005)) < .0004 else 0
        me = bpy.data.meshes.new(f"Suela.{la}"); bm.to_mesh(me); bm.free(); x = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(x); me.materials.append(sue); me.materials.append(canto)
        for h, w in ((f"pie.{la}", lambda t: 1 - t), (f"dedos.{la}", lambda t: t)):
            g = x.vertex_groups.new(name=h)
            for v in me.vertices: g.add([v.index], w(float(paso((v.co - to).dot(e), lim - .022, lim + .022))), "REPLACE")
        _huesos(x, r); T.linea(x, PT.TINTA, .0030, 1); sal.append(x)
        # correas: zonas de la piel del pie, algo separadas de ella
        co = o.copy(); co.data = me0.copy(); co.name = co.data.name = f"Correas.{la}"; bpy.context.scene.collection.objects.link(co); co.modifiers.clear(); co.data.materials.clear(); bm = bmesh.new(); bm.from_mesh(co.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x * s < .02 or v.co.z > z0 + .24], context="VERTS"); bm.to_mesh(co.data); bm.free(); sub = co.modifiers.new("d", "SUBSURF"); sub.levels = 2; bpy.context.view_layer.update(); ropa.aplica(co)
        def campo(p):
            z = p.z - z0; a = (p - to); x, y = (a.dot(e) - ta) / largo, a.dot(lat); m_ = lambda d, f=1.0: d * largo * f
            dedos = m_(abs(x - (.535 + 2.1 * z + .5 * y)) - .066); empeine = m_(abs(x - (.330 + 1.45 * z)) - (.060 - .30 * z)) if z < .080 else 1; talon = m_(abs(x - (.215 - 2.2 * z)) - .026) if z < .105 else 1
            yy = abs(y) + (.034 - abs(y)) * float(paso(-x, -.32, -.22)); alto_ = abs(z - (.101 + .56 * yy)) * .87 - .0036; bajo = abs(z - (.101 - .85 * abs(y))) * .8 - .0036 if z > .035 and x > .30 + 1.45 * z else 1   # las dos tiras que se cruzan delante; la de arriba da la vuelta al tobillo
            return max(min(dedos, empeine, talon, alto_, bajo), .0035 - z, z - .132)
        ropa.cortar(co, campo); bm = bmesh.new(); bm.from_mesh(co.data); bm.normal_update()
        for v in bm.verts: v.co += v.normal * .0012
        bm.to_mesh(co.data); bm.free(); co.data.materials.append(cuero); _huesos(co, r); g = co.modifiers.new("Grosor", "SOLIDIFY"); g.thickness = .0026; g.offset = 1; T.linea(co, PT.TINTA, .0026, 1); sal.append(co)
    return sal
