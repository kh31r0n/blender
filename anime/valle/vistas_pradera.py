import bpy,sys
from pathlib import Path
D=Path(__file__).resolve().parent
for i in sys.argv[sys.argv.index('--')+1:]:
    s=bpy.data.scenes[int(i)-1]
    s.render.resolution_percentage=45
    s.eevee.taa_render_samples=8
    s.render.filepath=str(D/'planos'/('pradera_%02d.png'%int(i)))
    bpy.ops.render.render(scene=s.name,write_still=True)
