from pathlib import Path
import bpy
D=Path(__file__).resolve().parent
def originales():
    return [(s.name,s.camera.name,tuple(s.camera.location),tuple(s.camera.rotation_euler),tuple(s.camera.scale),s.camera.data.shift_y,s.camera.data.shift_x,s.camera.data.lens,sorted(o.name for o in s.objects)) for s in list(bpy.data.scenes)[:21]]
info=originales()
bpy.ops.wm.open_mainfile(filepath=str(D/'Jerusalen_olivar.blend'))
assert info==originales()
assert len(bpy.data.scenes)==29 and bpy.context.scene.name.startswith('22')
assert not bpy.data.libraries
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users)
print('21 escenas y cámaras originales verificadas. Texturas integradas.',flush=True)
for i in range(22,30):
    s=bpy.data.scenes[i-1]
    assert s.camera and s.world and s.render.fps==24
    s.render.filepath=str(D/'planos'/f'olivar_HD_{i}.png')
    bpy.ops.render.render(scene=s.name,write_still=True)
