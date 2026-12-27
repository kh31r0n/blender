"""Retrata los materiales de la biblioteca con EEVEE, cada uno en una forma que le va.

    blender -b --factory-startup -P retratos.py -- --lib Materiales_pintados.blend --dir DIR [--pincelada 0,1] [--parte 1/3] [--solo Teja,Mar] [--res 400] [--sol x,y,z]

Escribe DIR/<material>.p<pincelada>.png con fondo transparente. «def» usa la pincelada propia del material.
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d


def malla(nombre, bm, suave=True):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    if suave: me.shade_smooth()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob); return ob


def caja(n, x, y, z, bisel=.06, rot=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((x, y, z, 1)))
    if bisel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, segments=4, profile=.5, affect="EDGES")
    ob = malla(n, bm); ob.rotation_euler.z = rot; return ob


def torno(n, perfil, seg=64):
    bm = bmesh.new(); an = [[bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] for r, z in perfil]
    for a, b in zip(an, an[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return malla(n, bm)


def tira(n, f, nu, nv):
    """Malla paramétrica con UV: f(u, v) -> punto."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UV"); V = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            c = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l, (a, b) in zip(c.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, b / nv)
    return malla(n, bm)


def esferas(n, lista, voxel=.03):
    bm = bmesh.new()
    for x, y, z, r in lista: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=Matrix.Translation((x, y, z)))
    ob = malla(n, bm); m = ob.modifiers.new("Unir", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True; return ob


def formas():
    """nombre -> (objetos, tamaño del encuadre, altura del centro, elevación de la cámara)"""
    F = {}; r = random.Random(4)
    F["cubo"] = ([caja("cubo", 1.25, 1.25, 1.25, rot=math.radians(32))], 2.15, 0, 24)
    F["copa"] = ([esferas("copa", [(0, 0, 0, .72), (.42, .1, -.18, .45), (-.45, .05, -.12, .48), (.1, -.2, .35, .45)])], 2.35, 0, 8)
    F["nube"] = ([esferas("nube", [(0, 0, .1, .62), (.62, 0, -.15, .42), (-.6, 0, -.12, .45), (.25, -.1, .42, .42), (1.0, 0, -.28, .26), (-.98, 0, -.27, .27)])], 2.95, 0, 2)
    F["suelo"] = ([caja("suelo", 2.5, 2.5, .16, .03, math.radians(38))], 3.3, 0, 34)
    F["agua"] = ([caja("agua", 4.6, 4.6, .16, .03, math.radians(38))], 5.6, 0, 28)
    F["tronco"] = ([torno("tronco", [(.62 + .16 * (1 - t) ** 3 + .03 * math.sin(9 * t), -.95 + 1.9 * t) for t in [i / 40 for i in range(41)]])], 2.2, 0, 10)
    F["maceta"] = ([torno("maceta", [(0.001, -.6), (.42, -.6), (.46, -.55), (.62, .3), (.63, .34), (.74, .34), (.76, .38), (.76, .58), (.73, .62), (.64, .62), (.61, .57), (.58, .3), (.001, .28)])], 1.9, 0, 18)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=.72); p = malla("pelota", bm); p.rotation_euler = (math.radians(38), math.radians(-18), .5); F["pelota"] = ([p], 1.75, 0, 12)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=48, radius=1)
    for v in bm.verts: k = v.co.z; v.co = Vector((v.co.x * .34 * (1 - .12 * k), v.co.y * .05, k))
    F["surf"] = ([malla("surf", bm)], 2.3, 0, 6); F["surf"][0][0].rotation_euler.z = math.radians(-16)
    def lona(u, v):
        x = (u - .5) * 2; s = v * 1.35
        return (x, -min(s, 1.05) * .92 - .02, .45 - min(s, 1.05) * .62 - max(0, s - 1.05) * (1 - .22 * abs(math.sin(math.pi * u * 2 / .32))) * 1.05)
    F["toldo"] = ([tira("toldo", lona, 160, 40)], 2.5, 0, 12); F["toldo"][0][0].location.y = .45; F["toldo"][0][0].rotation_euler.z = math.radians(-22)
    F["telon"] = ([tira("telon", lambda u, v: ((u - .5) * 2.2, 0, (v - .5) * 2.2), 1, 1)], 2.3, 0, 0)
    F["cinta"] = ([tira("cinta", lambda u, v: ((u - .5) * 2.3, .25 * math.sin(5 * u), .42 * math.sin(6.2 * u - .6) + (v - .5) * (.5 - .22 * math.cos(6.2 * u))), 120, 6)], 2.5, 0, 0)
    me = tira("tarjeta", lambda u, v: (u - .5, v - .5, 0), 1, 1); ts = []
    for i in range(150):
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); o = bpy.data.objects.new(f"tarjeta{i}", me.data); bpy.context.scene.collection.objects.link(o)
        o.location = d * r.uniform(.55, .85); o.rotation_euler = (d + Vector((r.gauss(0, .35), r.gauss(0, .35), r.gauss(0, .35)))).to_track_quat("Z", "Y").to_euler(); o.scale = (r.uniform(.35, .5),) * 3; ts.append(o)
    bpy.data.objects.remove(me); F["tarjetas"] = (ts, 2.35, 0, 8)
    for obs, *_ in F.values():
        for o in obs: o.hide_render = True
    return F


def escena(res):
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32; sc.eevee.use_raytracing = True
    sc.render.resolution_x = sc.render.resolution_y = res; sc.render.film_transparent = True; sc.view_settings.view_transform = arg("vista", "Standard"); sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    s = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = 4; s.data.angle = math.radians(.6); s.data.color = (1, .96, .88)
    s.rotation_euler = Vector([float(v) for v in arg("sol", "-.55,.62,-.72").split(",")]).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s)
    c = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara")); c.data.lens = 70; sc.collection.objects.link(c); sc.camera = c
    # listón fuera de cuadro que deja una sombra en diagonal: así se ve el color de sombra en caras planas
    b = caja("liston", .16, .16, 4, 0); b.location = (.95, -1.55, 1.3); b.rotation_euler = (0, .5, .3); b.visible_camera = False; b.visible_glossy = False
    return sc, c, b


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); lib = os.path.abspath(arg("lib")); sal = os.path.abspath(arg("dir")); os.makedirs(sal, exist_ok=True)
    with bpy.data.libraries.load(lib, link=False) as (a, b): b.materials = sorted(a.materials); b.worlds = a.worlds
    ms = list(b.materials); solo = arg("solo")
    if solo: ms = [m for m in ms if any(s.lower() in m.name.lower() for s in solo.split(","))]
    i, n = (int(x) for x in arg("parte", "1/1").split("/")); 
    # reparto por grupo de nodos: los materiales que comparten shader van al mismo proceso y solo se compila una vez
    gr = {}
    for m in ms: gr.setdefault(m.node_tree.nodes["Controles"].node_tree.name, []).append(m)
    cub = [[] for _ in range(n)]
    for v in sorted(gr.values(), key=len, reverse=True): min(cub, key=lambda c: sum(4 if k == 0 else 1 for k, _ in c)).extend(enumerate(v))
    ms = [m for _, m in cub[i - 1]]
    sc, cam, liston = escena(int(arg("res", "400"))); sc.world = bpy.data.worlds["Cielo de verano"]; F = formas()
    for m in ms:
        forma = m["forma"]; obs, enc, alt, el = F[forma]; e = math.radians(el); d = enc * 70 / 36 * 1.02
        cam.location = (0, -d * math.cos(e), alt + d * math.sin(e)); cam.rotation_euler = (math.pi / 2 - e, 0, 0); liston.hide_render = forma not in ("cubo", "suelo")
        for o in obs:
            o.hide_render = False
            if not o.data.materials: o.data.materials.append(m)
            o.data.materials[0] = m
        s = m.node_tree.nodes["Controles"].inputs["Pincelada"]; prop = s.default_value
        for p in arg("pincelada", "0,1").split(","):
            s.default_value = prop if p == "def" else float(p); sc.render.filepath = os.path.join(sal, f"{m.name}.p{p}.png"); bpy.ops.render.render(write_still=True)
        s.default_value = prop
        for o in obs: o.hide_render = True
    # los cielos los retrata un solo proceso, con la cámara mirando un poco hacia arriba
    if i == n and not solo:
        sc.render.film_transparent = False; liston.hide_render = True; cam.location = (0, 0, 0); cam.data.lens = 21; cam.rotation_euler = (math.radians(108), 0, math.radians(-70))
        for w in b.worlds:
            sc.world = w; s = w.node_tree.nodes["Controles"].inputs["Pincelada"]; prop = s.default_value
            for p in arg("pincelada", "0,1").split(","):
                s.default_value = prop if p == "def" else float(p); sc.render.filepath = os.path.join(sal, f"{w.name}.p{p}.png"); bpy.ops.render.render(write_still=True)
    print("RETRATOS", len(ms))


if __name__ == "__main__": main()
