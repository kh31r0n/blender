# Prueba del adaptador minifig_ldraw: el pastor de minifig.py con una pista analizada (lipsync.json de la CLI).
# Comprueba las claves (CONSTANT, solo en impares, valores = pista) y renderiza con EEVEE primeros planos de la cara
# en cada muestra (sin guardar nada fuera de SALIDA).
#   blender -b --factory-startup -P tests/prueba_minifig.py -- PISTA.json SALIDA [--emocion alegre] [--sin-render]
import bpy, sys, os, json, time
argv = sys.argv[sys.argv.index("--") + 1:]
def opt(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
RAIZ = os.path.expanduser("~/blender")
sys.path.insert(0, os.path.join(RAIZ, "comic", "blender")); sys.path.insert(0, os.path.join(RAIZ, "lipsync_lego"))
import minifig as MF
from lipsync_lego import servicio as SV, nucleo as N
from lipsync_lego import claves as CL

ruta_json, salida = argv[0], argv[1]; os.makedirs(salida, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24
rig = MF.crear_minifig("pastor", MF.PASTOR)
bv, mv = MF.agarre_vertical("R"); MF.posar(rig, brazo_R=bv, mano_R=mv, brazo_L=-8)
datos = N.cargar(ruta_json)
emocion = opt("--emocion", "alegre")
inf = SV.aplicar(rig, datos, 1, 24, "AUTO", emocion, [[1, emocion]])
mat = MF.cara_de(rig); nt = mat.node_tree
pista = N.pista(datos, 24, 1)
# --- comprobaciones de las claves
cb = CL._cb_existente(nt); errores = []
for fc in cb.fcurves:
    if "idx_visema" not in fc.data_path and "idx_emocion_boca" not in fc.data_path and "lipsync_activo" not in fc.data_path: continue
    for k in fc.keyframe_points:
        if k.interpolation != 'CONSTANT': errores.append(f"{fc.data_path} f{k.co[0]} no es CONSTANT")
        f = int(round(k.co[0]))
        if f % 2 == 0 and not ("lipsync_activo" in fc.data_path or f == pista[-1][0] + 2): errores.append(f"{fc.data_path} clave en par {f}")
vals = CL.valores(nt, 'nodes["idx_visema"].outputs[0].default_value', 0, [f for f, _ in pista])
esperado = [float(N.VISEMAS.index(v)) for _, v in pista]
inf_c = dict(adaptador=inf["adaptador"], f0=inf["f0"], f1=inf["f1"], cambios=inf["cambios"], errores=errores[:5],
             valores_ok=vals == esperado,
             activo=CL.valores(nt, 'nodes["lipsync_activo"].outputs[0].default_value', 0, [0, 1, inf["f1"], inf["f1"] + 1, inf["f1"] + 10]))
print("CLAVES " + json.dumps(inf_c))
# --- render EEVEE de la cara en cada muestra
if "--sin-render" not in argv:
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 480, 360
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("Mundo"); sc.world = w
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.42, 0.40, 0.37, 1); bg.inputs["Strength"].default_value = 0.8
    from mathutils import Vector
    def area(nombre, pos, energia, tam):
        ld = bpy.data.lights.new(nombre, 'AREA'); ld.energy = energia; ld.size = tam
        ob = bpy.data.objects.new(nombre, ld); sc.collection.objects.link(ob); ob.location = pos
        ob.rotation_euler = (Vector((0, 0, 3.0)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    area("Principal", (-7, -9, 9), 2000, 9); area("Relleno", (6, -8, 5), 700, 6)
    sc.camera = MF.camara(sc, "Cam_cara", -8, 3.4, objetivo=(0, 0, 3.25), lente=100, distancia=6.5)
    t = time.time()
    for f, v in pista:
        sc.frame_set(f); sc.render.filepath = os.path.join(salida, f"f{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print("RENDER " + json.dumps(dict(fotogramas=len(pista), s=round(time.time() - t, 1))))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(salida, "pastor_lipsync.blend"))
json.dump(dict(pista=pista, palabras=datos["palabras"]), open(os.path.join(salida, "pista.json"), "w"), ensure_ascii=False)
