# Previa de la sincronia en una animacion de parabola: primer plano EEVEE de la cara de un personaje durante una de sus
# lineas (camara temporal delante de la cabeza), en los impares, + pista.json para tests/hoja_render.py. No guarda el
# .blend.
#   blender -b --factory-startup ANIMACION.blend -P tests/previa_caras.py -- TIEMPOS.json QUIEN SALIDA [--lado 360]
import bpy, sys, os, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
tiempos, quien, salida = argv[0], argv[1], argv[2]
lado = int(argv[argv.index("--lado") + 1]) if "--lado" in argv else 360
os.makedirs(salida, exist_ok=True)
t = json.load(open(tiempos, encoding="utf-8"))
ln = next(l for e in t["escenas"] for l in e["lineas"] if l["quien"] == quien and l.get("visemas"))
d = json.load(open(os.path.join(os.path.dirname(tiempos), ln["lipsync"]["json"]), encoding="utf-8"))
sc = bpy.context.scene
rig = bpy.data.objects[f"RIG_{quien}"]
cabeza = next(o for o in rig.children if o.get("minifig_pieza") == "cabeza")
cd = bpy.data.cameras.new("LS_previa"); cd.lens = 100; cd.clip_start = 4.8   # recorta lo que tape la cara (paredes)
cam = bpy.data.objects.new("LS_previa", cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = lado; sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 16
sc.render.image_settings.file_format = 'PNG'
f0 = ln["visemas"][0][0]; f1 = ln["fin"] + (1 - ln["fin"] % 2)
pista = []
for f in range(f0, f1 + 1, 2):
    sc.frame_set(f)
    M = cabeza.matrix_world.normalized()
    centro = M @ Vector((0, 0, -0.55)); cam.location = M @ Vector((0, -6.0, -0.35))
    cam.rotation_euler = (centro - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(salida, f"f{f:04d}.png"); bpy.ops.render.render(write_still=True)
    v = next((x for fr, x in reversed(ln["visemas"]) if fr <= f), "reposo")
    pista.append([f, v if f <= ln["visemas"][-1][0] else "—"])
json.dump(dict(pista=pista, palabras=d["palabras"], inicio=ln["inicio"], wav=ln["wav"], texto=ln["texto"]),
          open(os.path.join(salida, "pista.json"), "w"), ensure_ascii=False)
print("PREVIA " + json.dumps(dict(quien=quien, f0=f0, f1=f1, fotogramas=len(pista), texto=ln["texto"]), ensure_ascii=False))
