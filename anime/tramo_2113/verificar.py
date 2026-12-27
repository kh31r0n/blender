import bpy,csv
from pathlib import Path
s=bpy.context.scene
datos=list(csv.DictReader(open(Path(__file__).with_name('planos.csv'))))
n=1
for row in datos:
    assert int(row['inicio'])==n
    for f in (n,int(row['fin_inclusivo'])):
        s.frame_set(f)
        assert s.camera.name.endswith('· '+row['camara']), (f,s.camera.name,row)
        assert abs(s.camera.location.x-float(row['origen_X_m']))<10
    n=f+1
assert n==s.frame_end+1
assert all(i.packed_file for i in bpy.data.images if i.users and i.source=='FILE')
print(len(datos),'planos verificados',len(bpy.data.cameras),'cámaras',flush=True)
