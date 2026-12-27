from pathlib import Path
import bpy,numpy as np
D=Path(__file__).resolve().parent
assert len(bpy.data.scenes)==13 and bpy.context.scene.name.startswith('11')
for s in bpy.data.scenes:
    assert s.camera and s.world and s.objects.get('Ladera florida') and s.objects.get('Río, brazos y lago')
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users)
me=bpy.data.objects['Río, brazos y lago'].data
p=np.empty(len(me.vertices)*3,dtype='f')
me.vertices.foreach_get('co',p)
x,y,z=p.reshape(-1,3).T
h=np.empty(len(x),dtype='f')
me.attributes['calado'].data.foreach_get('value',h)
mask=(h>0)&(y<361)&(y>96)
print('Ancho aproximado',np.ptp(x[mask]),flush=True)
for i in [11,12,4,13]:
    s=bpy.data.scenes[i-1]
    s.render.filepath=str(D/'planos'/f'pradera_HD_{i:02}.png')
    bpy.ops.render.render(scene=s.name,write_still=True)
