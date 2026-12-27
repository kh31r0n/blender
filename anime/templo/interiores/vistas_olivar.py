from pathlib import Path
import sys,bpy
D=Path(__file__).resolve().parent
for i in range(22,30):
    s=bpy.data.scenes[i-1]
    s.render.resolution_percentage=45
    s.eevee.taa_render_samples=6
    s.render.filepath=str(D/'planos'/f'olivar_{i}.png')
    bpy.ops.render.render(scene=s.name,write_still=True)
