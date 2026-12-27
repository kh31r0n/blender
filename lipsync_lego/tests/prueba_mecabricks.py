# Prueba del adaptador mecabricks: prepara las cabezas de un .blend de Mecabricks, comprueba que el decal original no
# cambia y que el PNG sin boca solo cambia dentro de la elipse, renderiza (EEVEE) cada cara con la boca original y con
# tres visemas, y guarda el resultado en un .blend NUEVO.
#   blender -b --factory-startup ORIGEN.blend -P tests/prueba_mecabricks.py -- SALIDA.blend CARPETA_RENDERS Fig1 Fig2 ...
import bpy, sys, os, json, hashlib
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.expanduser("~/blender/lipsync_lego"))
from lipsync_lego.adaptadores import mecabricks as MB
from lipsync_lego import adaptadores as AD

salida_blend, carpeta, figuras = os.path.abspath(argv[0]), argv[1], argv[2:]
if os.path.exists(salida_blend) or salida_blend == os.path.abspath(bpy.data.filepath): raise SystemExit("salida existente")
os.makedirs(carpeta, exist_ok=True)
sc = bpy.context.scene

def huella(img):
    return hashlib.sha1(bytes(img.packed_file.data)).hexdigest() if img.packed_file else None

def pixeles(img):
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(h, w, 4)

informe = {}
for fig in figuras:
    ob = bpy.data.objects[f"{fig}_cabeza"]
    assert AD.detectar(ob) == "mecabricks", f"{fig}: no se detecta como mecabricks"
    cb, slot = MB.material_original(ob); gn, tex, uvn = MB.buscar_decal(slot.material); img = tex.image
    h0 = huella(img); px0 = pixeles(img)
    ad = AD.crear("mecabricks", ob, {"carpeta": os.path.join(os.path.dirname(salida_blend), "lipsync")})
    info = ad.preparar()
    m = ad.preparado()
    sb = next(n for n in m.node_tree.nodes if n.type == 'GROUP' and n.node_tree and "LS sin boca" in n.node_tree.nodes).node_tree.nodes["LS sin boca"].image
    px1 = pixeles(sb)
    cambio = np.abs(px1 - px0).max(axis=2) > 1e-3
    ys, xs = np.nonzero(cambio)
    informe[fig] = dict(metodo=info["metodo"], ancho_mm=info["ancho_mm"], escala=info["escala"], uv=[round(x, 4) for x in info["uv"]],
                        borrado_mm=info.get("borrado_mm"), decal_original_igual=huella(img) == h0,
                        pixeles_cambiados=int(cambio.sum()),
                        caja_cambio_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                        solo_alfa=bool(np.abs(px1[..., :3] - px0[..., :3]).max() < 2e-3))
    print("CABEZA " + fig + " " + json.dumps(informe[fig]))

# --- renders EEVEE: boca original, A, O, MBP
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 360; sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new("Mundo"); sc.world = w
if w.node_tree is None: w.use_nodes = True
bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
if bg: bg.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1); bg.inputs["Strength"].default_value = 1.0
cd = bpy.data.cameras.new("LS_cam"); cd.lens = 120; cam = bpy.data.objects.new("LS_cam", cd); sc.collection.objects.link(cam); sc.camera = cam
ld = bpy.data.lights.new("LS_luz", 'AREA'); ld.energy = 40; ld.size = 3; luz = bpy.data.objects.new("LS_luz", ld); sc.collection.objects.link(luz)
VIS = [("original", None), ("A", 3), ("O", 6), ("MBP", 1)]
for fig in figuras:
    ob = bpy.data.objects[f"{fig}_cabeza"]; m = MB.Mecabricks(ob).preparado(); nt = m.node_tree
    info = json.loads(m["lipsync_info"]); p = Vector(info["punto"]); n = Vector((p.x, 0, p.z)).normalized()
    pw = ob.matrix_world @ (p + Vector((0, 1.2, 0))); nw = (ob.matrix_world.to_3x3() @ n).normalized()
    cam.location = pw + nw * 9.0; cam.rotation_euler = (pw - cam.location).to_track_quat('-Z', 'Y').to_euler()
    luz.location = pw + (nw * 6.0) + Vector((0, 0, 4)); luz.rotation_euler = (pw - luz.location).to_track_quat('-Z', 'Y').to_euler()
    for nombre, idx in VIS:
        nt.nodes["lipsync_activo"].outputs[0].default_value = 0.0 if idx is None else 1.0
        nt.nodes["idx_visema"].outputs[0].default_value = float(idx or 0)
        sc.render.filepath = os.path.join(carpeta, f"{fig}_{nombre}.png"); bpy.ops.render.render(write_still=True)
    nt.nodes["lipsync_activo"].outputs[0].default_value = 1.0; nt.nodes["idx_visema"].outputs[0].default_value = 0.0
for o in (cam, luz): bpy.data.objects.remove(o)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=salida_blend)
json.dump(informe, open(os.path.join(carpeta, "informe.json"), "w"), indent=1)
print("GUARDADO " + salida_blend)
