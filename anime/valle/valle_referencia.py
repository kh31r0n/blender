"""Lleva al valle del olivo lo aprovechable de la carpintería: luz y cielo de la referencia, higuera, muretes, casas y cipreses.

    blender -b --factory-startup legacy/Valle_del_olivo_inicial.blend --python-exit-code 1 -P valle_referencia.py

Sale Valle_del_olivo_ref.blend y planos/valle_ref_01..04.png. Cada cosa se coloca señalando un píxel (960x540) de un plano.
"""
import sys
from math import pi
from random import Random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V, Matrix
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / "templo")]
import carpinteria_ref as REF
import carpinteria_taller as C
import higuera as H
import relieve as R
import pintura as P
import tema_anime as T
from canteria import Obra, M

r = Random(11)


def terreno():
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    o = next(o for o in bpy.data.objects if o.name.startswith("Sendero y cuenca"))
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    arbol = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    return arbol


def apunta(escena, suelo, px, py):
    """Punto del terreno que se ve en el píxel (px, py) de ese plano."""
    cam = escena.camera
    bpy.context.window.scene = escena
    bpy.context.view_layer.update()
    escena.render.resolution_x, escena.render.resolution_y = 960, 540
    esquinas = [cam.matrix_world @ v for v in cam.data.view_frame(scene=escena)]
    tr, br, bl, tl = esquinas
    u, v = px / 960, py / 540
    q = tl.lerp(tr, u).lerp(bl.lerp(br, u), v)
    o = cam.matrix_world.translation
    d = (q - o).normalized()
    hit = suelo.ray_cast(o, d)[0]
    print("APUNTA", escena.name[:2], px, py, "->", None if hit is None else (tuple(round(a, 1) for a in hit), round((hit - o).length)))
    return hit, V((cam.matrix_world.col[0].xyz)).normalized()


def bajar(suelo, p):
    hit = suelo.ray_cast(V((p.x, p.y, 500)), V((0, 0, -1)))[0]
    return p.z if hit is None else hit.z


def murete(col, suelo, a, b, alto, nombre):
    """Piedra seca que sigue el terreno entre dos puntos, algo caída en las puntas."""
    bm = bmesh.new()
    largo = (b - a).to_2d().length
    for hilada in range(int(alto / .2) + 1):
        t = r.uniform(0, .2)
        while t < largo:
            w = r.uniform(.26, .55)
            k = t / largo
            tope = alto * min(1, .35 + 3 * min(k, 1 - k)) + r.uniform(-.12, .1)
            if hilada * .2 < tope:
                p = a.lerp(b, k)
                p.z = bajar(suelo, p)
                C.piedra_suelta(bm, p + V((r.uniform(-.04, .04), r.uniform(-.04, .04), .07 + hilada * .2)), w, r.uniform(.2, .3), .38)
            t += w * .9
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["cal"])
    T.linea(R.objeto(nombre, me, col), "Castaño", .008)


def casa(col, suelo, p, an, fo, alto, giro, nombre):
    a = Obra()
    a.bloque(0, 0, -1.0, an, fo, alto + 1.0, "cal")
    a.bloque(0, 0, alto, an + .25, fo + .25, .22, "cal")
    a.bloque(-an * .18, -fo / 2 - .03, 0, .8, .08, 1.7, "viga")
    a.bloque(an * .25, -fo / 2 - .03, 1.1, .55, .08, .55, "viga")
    for i in range(int(an / .55)):
        a.bloque(-an / 2 + .35 + i * .55, -fo / 2 - .15, alto - .35, .16, .3, .14, "viga")
    o = a.montar(nombre, col, (p.x, p.y, bajar(suelo, p)))
    o.rotation_euler.z = giro
    T.linea(o, "Castaño", .025)


def cipres(col, suelo, p, alto, mat):
    bm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in res["verts"]:
        k = (1 + r.uniform(-.28, .28)) * (1.15 - .45 * max(0, v.co.z))
        v.co = V((v.co.x * alto * .09 * k, v.co.y * alto * .09 * k, (v.co.z + 1) * alto / 2))
    me = bpy.data.meshes.new("Ciprés")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = R.objeto("Ciprés", me, col)
    o.location = (p.x, p.y, bajar(suelo, p) - .2)


def main():
    bpy.context.preferences.filepaths.save_version = 0
    escenas = sorted(bpy.data.scenes, key=lambda s: s.name)
    P.BRUMA = bpy.data.node_groups["Valle · Perspectiva aérea"]
    suelo = terreno()
    REF.valle_calido()
    C.claves()
    cielo = REF.cielo("Referencia")
    col = bpy.data.collections.new("10   De la carpintería")
    for s in escenas:
        s.world = cielo
        s.collection.children.link(col)
        for o in s.objects:
            if o.type == "LIGHT" and o.data.type == "SUN":
                o.data.color = (1.0, .84, .62)
    s1, s2, s3, s4 = escenas[:4]
    # higuera al borde del camino, a media distancia en los planos 01 a 03
    p, _ = apunta(s3, suelo, 640, 362)
    hig = H.higuera(REF.materiales_higuera())
    bpy.context.scene.collection.children.unlink(hig) if hig.name in bpy.context.scene.collection.children else None
    inst = R.objeto("Higuera del camino", None, col)
    inst.instance_type, inst.instance_collection = "COLLECTION", hig
    if p:
        inst.location, inst.scale = (p.x, p.y, p.z - .08), (.68,) * 3
    # muretes junto al camino (plano 03) y bancales a media ladera (plano 04)
    for n, (esc, a, b, alto) in enumerate([(s3, (268, 442), (392, 398), .5), (s4, (330, 395), (455, 418), 1.4), (s4, (600, 372), (700, 352), 1.6)]):
        pa, _ = apunta(esc, suelo, *a)
        pb, _ = apunta(esc, suelo, *b)
        if pa and pb and (pb - pa).length < 60:
            murete(col, suelo, pa, pb, alto, f"Murete {n}")
    # aldea en el fondo del valle
    cip = C.plano_mate("Referencia · ciprés del valle", "#465231")
    centro, derecha = apunta(s4, suelo, 455, 372)
    if centro:
        fondo = derecha.cross(V((0, 0, 1))) * -1
        for i, (dx, dy, an, fo, alto) in enumerate([(0, 0, 6.5, 5, 3.6), (-8, 3, 4.5, 4, 2.8), (7.5, 4, 5, 4.5, 3.0), (2, 11, 4, 4, 5.0), (-13, -4, 3.5, 3.5, 2.4)]):
            casa(col, suelo, centro + derecha * dx - fondo * dy, an, fo, alto, r.uniform(-.25, .25), f"Casa {i}")
        for dx, dy, alto in [(-4, 6, 7.5), (-2.6, 7.2, 5.5), (11, 1, 8), (12.5, 3, 6), (-17, 2, 6.5), (5, -5, 4.5)]:
            cipres(col, suelo, centro + derecha * dx - fondo * dy, alto, cip)
    bpy.context.window.scene = s1
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_ref.blend"), compress=True)
    for s in escenas[:4]:
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, 100
        s.eevee.taa_render_samples = 32
        s.render.filepath = str(AQUI / "planos" / f"valle_ref_{s.name[:2]}.png")
        bpy.ops.render.render(scene=s.name, write_still=True)


if __name__ == "__main__":
    main()
