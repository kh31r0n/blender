from pathlib import Path
import bpy
D=Path(__file__).resolve().parent
def inventario():
    return {s.name:(s.camera.name,tuple(s.camera.location),tuple(s.camera.rotation_euler),s.camera.data.lens,{o.name:(o.type,tuple(o.location),len(o.data.vertices) if o.type=='MESH' else 0) for o in s.objects}) for s in bpy.data.scenes}
viejo=inventario()
bpy.ops.wm.open_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_casa.blend'))
nuevo=inventario()
assert len(nuevo)==21 and len(viejo)==16
for n,info in viejo.items():
    assert nuevo[n][:-1]==info[:-1],n
    assert info[-1].items()<=nuevo[n][-1].items(),n
assert all(i.packed_file for i in bpy.data.images if i.users and i.source=='FILE')
print('Verificadas las 16 escenas anteriores y sus objetos y cámaras',flush=True)
for k in [17,18,19,20,21]:
    s=bpy.data.scenes[k-1]
    s.render.filepath=str(D/'planos'/f'casa_HD_{k}.png')
    bpy.ops.render.render(scene=s.name,write_still=True)
