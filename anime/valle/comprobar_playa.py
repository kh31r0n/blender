import bpy
from pathlib import Path
D=Path(__file__).resolve().parent
assert len(bpy.data.scenes)==16 and bpy.context.scene.name.startswith('14')
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users)
for o in bpy.data.collections['14   Playa de cantos · Sureste'].objects:
    print(o.name,len(o.data.polygons),min(p[1] for p in o.bound_box),max(p[1] for p in o.bound_box))
    assert max(p[1] for p in o.bound_box)<160
for k in [14,15,16]:
    s=bpy.data.scenes[k-1]
    s.render.resolution_percentage=100
    s.eevee.taa_render_samples=32
    s.render.filepath=str(D/'planos'/f'playa_HD_{k}.png')
    bpy.ops.render.render(scene=s.name,write_still=True)
