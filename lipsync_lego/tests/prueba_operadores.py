# Prueba de los operadores lipsync.* con la extension INSTALADA (sin --factory-startup): pista nueva, analizar (Vosk),
# aplicar, retoque, oir (tira de sonido), quitar y la tabla del panel. No guarda nada.
#   blender -b -P tests/prueba_operadores.py -- AUDIO "TEXTO"
import bpy, sys, os, json
argv = sys.argv[sys.argv.index("--") + 1:]
audio, texto = argv[0], argv[1]
sys.path.insert(0, os.path.expanduser("~/blender/comic/blender"))
import minifig as MF
import importlib
LS = importlib.import_module("bl_ext.user_default.lipsync_lego")
SV = importlib.import_module("bl_ext.user_default.lipsync_lego.servicio")
CL = importlib.import_module("bl_ext.user_default.lipsync_lego.claves")
N = importlib.import_module("bl_ext.user_default.lipsync_lego.nucleo")

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_current = 21
rig = MF.crear_minifig("pastor", MF.PASTOR)
bpy.context.view_layer.objects.active = rig
res = {}
res["pista_nueva"] = bpy.ops.lipsync.pista_nueva(audio=audio)
p = sc.lipsync.pistas[0]; p.objeto = rig; p.texto = texto; p.emocion = "alegre"
res["analizar"] = bpy.ops.lipsync.analizar()
d = SV.leer_de_blend(p.datos); res["fuente"] = d["fuente"]; res["palabras"] = len(d["palabras"])
res["aplicar"] = bpy.ops.lipsync.aplicar()
nt = MF.cara_de(rig).node_tree; ruta = 'nodes["idx_visema"].outputs[0].default_value'
pista = N.pista(d, 24, 21)
res["valores_ok"] = CL.valores(nt, ruta, 0, [f for f, _ in pista]) == [float(N.VISEMAS.index(v)) for _, v in pista]
# retoque en un fotograma par (cae en la muestra impar anterior)
sc.frame_current = 30
res["retoque"] = bpy.ops.lipsync.retoque(visema='O')
res["retoque_ok"] = CL.valores(nt, ruta, 0, [29])[0] == float(N.VISEMAS.index("O"))
res["retoques_guardados"] = SV.leer_de_blend(p.datos)["retoques"]
# volver a analizar el mismo audio conserva el retoque
bpy.ops.lipsync.analizar(); bpy.ops.lipsync.aplicar()
res["retoque_sobrevive"] = CL.valores(nt, ruta, 0, [29])[0] == float(N.VISEMAS.index("O"))
res["oir"] = bpy.ops.lipsync.oir(); res["tira"] = [s.name for s in sc.sequence_editor.strips_all]
res["emocion"] = bpy.ops.lipsync.emocion(); res["emociones"] = [(e.fotograma, e.emocion) for e in p.emociones]
res["quitar"] = bpy.ops.lipsync.quitar()
res["tras_quitar_activo"] = CL.valores(nt, 'nodes["lipsync_activo"].outputs[0].default_value', 0, [25])
res["preparar_ldraw"] = bpy.ops.lipsync.preparar_cara()
print("OPERADORES " + json.dumps({k: (list(v) if isinstance(v, set) else v) for k, v in res.items()}, ensure_ascii=False))
