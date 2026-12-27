"""Sandalias de las hojas: suela fina, banda sobre los dedos, tira central hasta el tobillo, dos tiras en V por cada lado y la pulsera del tobillo.

Las correas se recortan de la propia piel del pie, algo separadas de ella, así que se doblan con él. Todo se hace en reposo, con los pesos del cuerpo.
"""
import hojas as H
import bpy, bmesh
import numpy as np
from mathutils import Vector
import ropa, cuerpo_mujer as CM, pintura_mujer as PM, tema_anime as T
from cabeza import paso

MEDIO = .0056   # medio ancho de las tiras


def marco(o, r, la):
    """Pie en sus ejes: origen en el tobillo, hacia los dedos, hacia fuera, altura del suelo del pie, dónde empieza el talón y largo."""
    s = 1 if la == "L" else -1; P = CM.leer(o); b = r.data.bones; to, pu = b[f"pie.{la}"].head_local, b[f"dedos.{la}"].tail_local; e = Vector((pu.x - to.x, pu.y - to.y, 0)).normalized(); l = Vector((-e.y, e.x, 0)); l = l if l.x * s > 0 else -l; m = P[:, 0] * s > 0; z0 = P[m][:, 2].min(); q = P - np.array(to); ax, ay = q @ np.array(e), q @ np.array(l); ta = ax[m & (P[:, 2] < z0 + .05)].min(); return s, P, to, e, l, z0, ta, ax[m & (P[:, 2] < z0 + .034)].max() - ta, ax, ay, m


def suela(o, r, la, mat, canto, tinta):
    s, P, to, e, l, z0, ta, largo, ax, ay, m = marco(o, r, la); m = m & (P[:, 2] < z0 + .030); n = 26; iz, de = [], []
    for i in range(n + 1): x = largo * i / n; k = m & (np.abs(ax - ta - x) < largo / n * 1.2); iz.append(ay[k].max()); de.append(ay[k].min())
    iz, de = (np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid") for v in (np.array(iz), np.array(de))); a, d = .0036, .0034
    con = [(largo * i / n, iz[i] + a) for i in range(1, n)] + [(largo + .004, iz[-1] * .65 + de[-1] * .35), (largo + .007, (iz[-1] + de[-1]) / 2), (largo + .004, iz[-1] * .35 + de[-1] * .65)] + [(largo * i / n, de[i] - d) for i in range(n - 1, 0, -1)] + [(-.005, de[0] * .7 + iz[0] * .3), (-.008, (iz[0] + de[0]) / 2), (-.005, iz[0] * .7 + de[0] * .3)]
    for _ in range(3): con = [(p[0] * f + q[0] * (1 - f), p[1] * f + q[1] * (1 - f)) for p, q in zip(con, con[1:] + con[:1]) for f in (.75, .25)]
    bm = bmesh.new(); pon = lambda c, z, k: Vector((to.x, to.y, 0)) + e * ((c[0] - largo / 2) * k + largo / 2 + ta) + l * c[1] * k + Vector((0, 0, z + .0055 * float(paso(c[0] / largo, .74, 1.06)) ** 1.6)); capas = [[bm.verts.new(pon(c, z, k)) for c in con] for z, k in ((z0 - CM.ALZA, .95), (z0 - CM.ALZA + .0022, .985), (z0 - CM.ALZA + .0050, 1.0), (z0 - .0040, 1.0), (z0 - .0032, 1.0), (z0 + .0030, .995), (z0 + .0044, .975))]; k = len(con)
    for p, q in zip(capas, capas[1:]):
        for i in range(k): bm.faces.new((p[i], p[(i + 1) % k], q[(i + 1) % k], q[i]))
    bm.faces.new(capas[0][::-1]); bm.faces.new(capas[-1]); bm.faces.index_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.material_index = 1 if len(f.verts) == 4 and f.index // k == 3 else 0
    me = bpy.data.meshes.new(f"Suela.{la}"); bm.to_mesh(me); bm.free(); x = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(x); me.materials.append(mat); me.materials.append(canto); lim = (r.data.bones[f"dedos.{la}"].head_local - to).dot(e); V = CM.leer(x); t = paso((V - np.array(to)) @ np.array(e), lim - .020, lim + .020); CM.dar_pesos(x, np.stack([1 - t, t], 1), [f"pie.{la}", f"dedos.{la}"]); CM.armar(x, r); T.linea(x, tinta, .0024, 1); return x


def correas(o, r, la, mat, tinta):
    s, P, to, e, l, z0, ta, largo, *_ = marco(o, r, la); co = CM.trozo(o, f"Correas.{la}", lambda Q: (Q[:, 0] * s > .01) & (Q[:, 2] < z0 + .20), 2)
    def campo(p):
        """Negativo dentro de una tira. x: 0 talón, 1 punta; z: altura sobre la planta."""
        z = p.z - z0; q = p - to; x, y = (q.dot(e) - ta) / largo, q.dot(l); m = lambda d: d * largo
        dedos = m(abs(x - (.600 + 1.5 * z - .9 * y)) - .046) if z < .062 else 1
        medio = max(abs(y + .10 * (x - .3) * largo) - MEDIO, .025 - z, z - .098, m(.30 - x), m(x - .70))                       # sobre el lomo del pie, de la banda al tobillo
        delante = m(abs(x - (.255 + 2.55 * (z - .012))) * .93) - MEDIO if z < .080 else 1                               # del suelo al empeine
        talon = m(abs(x - (.285 - 2.75 * (z - .012))) * .93) - MEDIO if z < .092 else 1                                 # del suelo al talón, por detrás
        pulsera = abs(z - .0985) - .0068
        return max(min(dedos, medio, delante, talon, pulsera), .0018 - z)
    ropa.cortar(co, campo); bm = bmesh.new(); bm.from_mesh(co.data); bm.normal_update()
    for v in bm.verts: v.co += v.normal * .0010
    bm.to_mesh(co.data); bm.free(); co.data.materials.append(mat); g = co.modifiers.new("Grosor", "SOLIDIFY"); g.thickness = .0022; g.offset = 1; CM.armar(co, r); T.linea(co, tinta, .0021, 1); return co


def sandalias(o, r, color, tinta="Tinta oscura"):
    """Dos objetos por pie. o: el cuerpo en reposo."""
    cu, su = PM.liso("Correas", color, .60, .05), PM.liso("Suela", color, .52, .05); ca = T.plano("Canto de la suela", color, "Sombra", .9); return [x for la in "LR" for x in (suela(o, r, la, su, ca, tinta), correas(o, r, la, cu, tinta))]
