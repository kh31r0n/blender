"""Pone los retratos como miniaturas del Asset Browser. blender -b --factory-startup BIBLIOTECA.blend -P miniaturas.py -- DIR_RETRATOS"""
import os, sys
import bpy
D = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); faltan = []
bpy.context.preferences.filepaths.save_version = 0
for ob in [*bpy.data.materials, *bpy.data.worlds]:
    f = os.path.join(D, ob.name + ".pdef.png")
    if not os.path.exists(f): faltan.append(ob.name); continue
    with bpy.context.temp_override(id=ob): bpy.ops.ed.lib_id_load_custom_preview(filepath=f)
bpy.ops.wm.save_mainfile(compress=True)
n = sum(1 for ob in [*bpy.data.materials, *bpy.data.worlds] if ob.preview and ob.preview.image_size[0] > 0)
print(f"MINIATURAS {n}; faltan: {faltan}")
if faltan: sys.exit(1)
