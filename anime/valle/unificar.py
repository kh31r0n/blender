"""Valle_del_olivo.blend, la única versión vigente: la más avanzada más Jesús, el murete y la higuera del camino.

    blender -b --factory-startup legacy/Valle_del_olivo_carpinteria_ref_v2.blend --python-exit-code 1 -P unificar.py
"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector as V
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / "templo")]
import valle_referencia as VR
import carpinteria_taller as C
import relieve as R
import pintura as P

bpy.context.preferences.filepaths.save_version = 0
destino = AQUI / "Valle_del_olivo.blend"
if destino.exists():
    raise FileExistsError(f"{destino} ya existe")
escenas = {s.name[:2]: s for s in bpy.data.scenes}
P.BRUMA = bpy.data.node_groups["Valle · Perspectiva aérea"]
C.claves()
suelo = VR.terreno()

# Murete e higuera junto al camino (plano 03); se ven en todos menos el decorado aparte del 30.
col = bpy.data.collections.new("10   Camino: murete e higuera")
for n, s in escenas.items():
    if n != "30":
        s.collection.children.link(col)
s3 = escenas["03"]
p, _ = VR.apunta(s3, suelo, 640, 362)
inst = R.objeto("Higuera del camino", None, col)
inst.instance_type, inst.instance_collection = "COLLECTION", bpy.data.collections["Higuera"]
inst.location, inst.scale = (p.x, p.y, p.z - .08), (.68,) * 3
a, _ = VR.apunta(s3, suelo, 268, 442)
b, _ = VR.apunta(s3, suelo, 392, 398)
VR.murete(col, suelo, a, b, .5, "Murete del camino")

# Jesús (v5), en los planos 01 y 02 y en su plano de medio cuerpo.
origen = AQUI / "legacy" / "Valle_con_Jesus_v5_cerca.blend"
with bpy.data.libraries.load(str(origen)) as (de, a_):
    nombre = next(n for n in de.scenes if n.startswith("05"))
    a_.collections = ["Jesús"]
    a_.objects = ["Cámara " + nombre]
    a_.actions = list(de.actions)
jesus, camara = a_.collections[0], a_.objects[0]
jesus.asset_clear()
for n in ("01", "02"):
    escenas[n].collection.children.link(jesus)
cerca = escenas["01"].copy()
cerca.name, cerca.use_fake_user = "31" + nombre[2:], True
cerca.collection.objects.unlink(escenas["01"].camera)
cerca.collection.objects.link(camara)
cerca.camera = camara
with bpy.data.libraries.load(str(origen)) as (de, a_):
    a_.scenes = [nombre, next(n for n in de.scenes if n.startswith("01"))]
medio, uno = a_.scenes
for s, v in ((escenas["01"], uno["linea"]), (escenas["02"], uno["linea"]), (cerca, medio["linea"])):
    s["linea"] = v
for s in (medio, uno):
    bpy.data.scenes.remove(s)
bpy.data.orphans_purge(do_recursive=True)

bpy.context.window.scene = escenas["01"]
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(destino), compress=True)
