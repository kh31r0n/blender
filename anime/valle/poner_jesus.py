"""Pone a Jesús en el camino del valle, junto al olivo (planos 01 y 02), añade un plano de medio cuerpo (05) y guarda un .blend nuevo.

    blender -b --factory-startup --python-exit-code 1 -P poner_jesus.py -- --blend Valle_con_Jesus_v5_cerca.blend --ver 01,02,05 --prefijo planos/jesus_v5_

Lee Valle_del_olivo.blend y el personaje (--personaje, por defecto ../Jesus_anime_v5.blend); no cambia ninguno de los dos."""
import argparse, math, sys, time
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import jesus as J
import relieve as R

PLANOS = ("01", "02")
SITIO = (-.30, 6.25)       # x, y en el camino: llano, al sol y con unos 20 cm libres de piedras alrededor de los pies
GIRO = -14                 # grados; negativo = se vuelve hacia el sol, a la izquierda de la imagen
POSE = "Con el manto"
CARA = dict(sonrisa=.3, mirada_x=0.0)
LINEA = 1.9                # a esta distancia el contorno de la hoja mide menos de un píxel; así se lee como el de las rocas
# Plano 05, de medio cuerpo: giro de la cámara alrededor de Jesús (grados), distancia (m), focal (mm), desplazamiento del cuadro, punto al que mira y altura de la cámara (m) desde la base de la cabeza, contorno y diafragma del desenfoque (0 = todo nítido)
CERCA = dict(nombre="05  Jesús de cerca", az=-22, dist=2.0, lente=50, lado=.15, mira=-.10, alto=-.06, linea=1.15, f=8)
CENTRO = (-.051, -.144, 1.20)   # centro de ese hueco en la túnica en reposo
PECHO = (.04, .085)        # m: el hueco del pecho de la túnica se alisa del todo hasta el primer radio y nada desde el segundo; con el sol de lado dejaba una mancha


def linea_por_plano(col, planos, valores):
    """El grosor del contorno sale de la propiedad «linea» de cada escena, porque los planos comparten el personaje."""
    for s, v in zip(planos, valores): s["linea"] = float(v)
    for o in col.objects:
        for m in o.modifiers:
            if m.type != "SOLIDIFY" or not m.name.startswith("Línea"): continue
            base = m.thickness; d = m.driver_add("thickness").driver; v = d.variables.new(); v.name = "linea"; v.type = "CONTEXT_PROP"; v.targets[0].context_property = "ACTIVE_SCENE"; v.targets[0].data_path = '["linea"]'; d.expression = f"{base:.6f} * linea"


def alisar_pecho(col, centro):
    t = col.objects["Túnica"]; g = t.vertex_groups.new(name="Pecho liso")
    for v in t.data.vertices:
        k = 1 - min(1, max(0, ((v.co - centro).length - PECHO[0]) / (PECHO[1] - PECHO[0])))
        if k > 0: g.add([v.index], k * k * (3 - 2 * k), "REPLACE")
    m = t.modifiers.new("Pecho liso", "SMOOTH"); m.vertex_group = g.name; m.factor = .5; m.iterations = 120
    t.modifiers.move(len(t.modifiers) - 1, next(i for i, x in enumerate(t.modifiers) if x.type == "ARMATURE") + 1)


def plano_cerca(s01, r):
    """Copia del plano 01 (mismos objetos) con otra cámara."""
    c = CERCA; s = s01.copy(); s.name = c["nombre"]; s.use_fake_user = True      # sin usuario, Blender no guarda la escena copiada
    s.collection.objects.unlink(s01.camera); k = s01.camera.data.copy(); o = bpy.data.objects.new("Cámara " + c["nombre"], k); k.name = o.name; s.collection.objects.link(o)
    h = r.matrix_world @ r.pose.bones["cabeza"].head; m = h + Vector((0, 0, c["mira"])); a = math.radians(c["az"]); o.location = m + Vector((math.sin(a) * c["dist"], -math.cos(a) * c["dist"], c["alto"])); o.rotation_euler = (m - o.location).to_track_quat("-Z", "Y").to_euler()
    k.lens = c["lente"]; k.shift_x = c["lado"]; k.shift_y = 0; k.clip_start = .05
    if c["f"]: k.dof.use_dof = True; k.dof.aperture_fstop = c["f"]; k.dof.focus_distance = c["dist"] - .08
    s.camera = o; return s


def montar(a):
    bpy.ops.wm.open_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_inicial.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    with bpy.data.libraries.load(str(Path(a.personaje).resolve()), link=False) as (de, a_):
        a_.collections = ["Jesús"]; a_.actions = list(de.actions)
    col = a_.collections[0]; col.asset_clear()
    planos = [s for s in sorted(bpy.data.scenes, key=lambda s: s.name) if s.name[:2] in PLANOS]
    for s in planos: s.collection.children.link(col)
    bpy.context.window.scene = planos[0]
    r = next(o for o in col.objects if o.type == "ARMATURE")
    J.poner(r, a.pose, **CARA)
    r.location = (*SITIO, R.rasante(SITIO[1])); r.rotation_euler = (0, 0, math.radians(a.giro))
    bpy.context.view_layer.update(); alisar_pecho(col, Vector(CENTRO)); cerca = plano_cerca(planos[0], r)
    linea_por_plano(col, [*planos, cerca], [a.linea] * len(planos) + [CERCA["linea"]]); bpy.context.view_layer.update()
    return planos, col, r, cerca


def malla(o, dg):
    e = o.evaluated_get(dg); m = e.to_mesh(); M = o.matrix_world; V = [M @ v.co for v in m.vertices]; F = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return V, F


def comprobar(planos, col, r, cerca):
    """Pies en el suelo, ninguna planta ni piedra atraviesa la figura y se ve entera en cada plano."""
    from bpy_extras.object_utils import world_to_camera_view as ver
    mal = 0
    def di(bien, *t):
        nonlocal mal; mal += not bien; print("BIEN" if bien else "MAL ", *t, flush=True)
    suelo = bpy.data.objects["Sendero y cuenca"]
    for s in planos:
        bpy.context.window.scene = s; dg = bpy.context.evaluated_depsgraph_get(); piezas = {o.name: malla(o, dg) for o in col.objects if o.type == "MESH" and not o.hide_render and o.visible_camera}
        todo = [v for V, _ in piezas.values() for v in V]; x0, x1 = min(v.x for v in todo) - .02, max(v.x for v in todo) + .02; y0, y1 = min(v.y for v in todo) - .02, max(v.y for v in todo) + .02; alto = max(v.z for v in todo)
        T_ = BVHTree.FromPolygons(*malla(suelo, dg)); alturas = {n: min(v.z - T_.ray_cast(v + Vector((0, 0, 3)), Vector((0, 0, -1)))[0].z for v in V) for n, (V, _) in piezas.items() if min(v.z for v in V) < .15}
        n, h = min(alturas.items(), key=lambda k: k[1]); di(abs(h) < .012, s.name, f"suela a {h * 1000:+.1f} mm del suelo ({n})")
        fig = [BVHTree.FromPolygons(V, F) for V, F in piezas.values()]; propios = {o.name for o in col.objects}; choca = {}
        for i in dg.object_instances:
            o = i.object
            if o.type != "MESH" or o.original.name in propios or o.original.name == suelo.name: continue
            M = i.matrix_world; e = [M @ Vector(c) for c in o.bound_box]
            if max(c.x for c in e) < x0 or min(c.x for c in e) > x1 or max(c.y for c in e) < y0 or min(c.y for c in e) > y1 or min(c.z for c in e) > alto: continue
            m = o.data; b = BVHTree.FromPolygons([M @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); k = sum(len(b.overlap(f)) for f in fig)
            if k: choca[o.original.name] = choca.get(o.original.name, 0) + k
        di(not choca, s.name, "nada del decorado atraviesa la figura", choca or "")
        q = [ver(s, s.camera, v) for v in todo]; c = [min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q)]; di(c[0] > .02 and c[1] < .98 and c[2] > .02 and c[3] < .98, s.name, "en cuadro: x %.2f–%.2f, y %.2f–%.2f" % tuple(c), f"({(c[3] - c[2]) * s.render.resolution_y:.0f} px de alto)")
    bpy.context.window.scene = cerca; dg = bpy.context.evaluated_depsgraph_get(); C = cerca.camera.matrix_world.translation; propios = {o.name for o in col.objects}; tapa = {}; q = []
    for n in ("Busto", "Melena", "Manto", "Túnica"):
        for v in malla(col.objects[n], dg)[0][::120]:
            u = ver(cerca, cerca.camera, v)
            if n in ("Busto", "Melena"): q.append(u)
            if 0 < u.x < 1 and 0 < u.y < 1:
                si, *_, o, _ = cerca.ray_cast(dg, C, (v - C).normalized(), distance=(v - C).length - .01)
                if si and o.original.name not in propios: tapa[o.original.name] = tapa.get(o.original.name, 0) + 1
    di(not tapa, cerca.name, "nada del decorado tapa la figura", tapa or ""); c = [min(p.x for p in q), max(p.x for p in q), max(p.y for p in q)]; di(c[0] > .02 and c[1] < .98 and c[2] < .97, cerca.name, "cabeza en cuadro: x %.2f–%.2f, hasta y %.2f" % tuple(c))
    di(abs(sum(m.thickness for m in col.objects["Manto"].evaluated_get(dg).modifiers if m.name.startswith("Línea")) / .0026 - CERCA["linea"]) < .01, cerca.name, "contorno propio del plano")
    bpy.context.window.scene = planos[0]; print("RESULTADO", "todo bien" if not mal else f"{mal} fallos", flush=True); return mal


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--blend"); p.add_argument("--personaje", default=str(AQUI.parent / "Jesus_anime_v5.blend")); p.add_argument("--ver", default=""); p.add_argument("--prefijo", default="/tmp/valle_jesus_"); p.add_argument("--ancho", type=int, default=1920); p.add_argument("--muestras", type=int, default=32); p.add_argument("--pose", default=POSE); p.add_argument("--giro", type=float, default=GIRO); p.add_argument("--linea", type=float, default=LINEA)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if a.blend and Path(a.blend).exists(): raise FileExistsError(f"{a.blend} ya existe: elige otro nombre")
    t = time.time()
    def tardo(que):
        global t; print(f"TARDA {que}: {time.time() - t:.1f} s", flush=True); t = time.time()
    planos, col, r, cerca = montar(a); tardo("montar"); mal = comprobar(planos, col, r, cerca); tardo("comprobar")
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.blend).resolve()), compress=True, copy=True)
        with bpy.data.libraries.load(str(Path(a.blend).resolve())) as (de, _): faltan = {s.name for s in [*planos, cerca]} - set(de.scenes)
        print("MAL " if faltan else "BIEN", "los planos están en el archivo guardado", faltan or ""); mal += bool(faltan); tardo("guardar")
    for s in [*planos, cerca]:
        if s.name[:2] in a.ver.split(","):
            s.render.resolution_x, s.render.resolution_y = a.ancho, round(a.ancho * 9 / 16); s.eevee.taa_render_samples = a.muestras; s.render.filepath = str(Path(a.prefijo + s.name[:2] + ".png").resolve()); bpy.ops.render.render(scene=s.name, write_still=True); tardo("render " + s.name[:2])
    if mal: sys.exit(1)
