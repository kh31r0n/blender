from pathlib import Path
import bpy
D=Path(__file__).resolve().parent
assert len(bpy.data.scenes)==10
for s in bpy.data.scenes:
    assert s.camera and s.world
    assert s.objects.get('Río, brazos y lago')
    assert s.render.resolution_percentage==100
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users)
print('Inicio',bpy.context.scene.name,'casas',len(bpy.data.collections['11   Aldeas de adobe'].objects))
assert bpy.context.scene.name.startswith('05')
s=bpy.context.scene
s.render.filepath=str(D/'Valle_del_olivo_rio.png')
bpy.ops.render.render(write_still=True)
