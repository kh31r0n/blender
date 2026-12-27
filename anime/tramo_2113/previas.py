"""Render de prueba de los encuadres desde el archivo guardado."""
import bpy,sys
from pathlib import Path
base=Path(__file__).resolve().parent
s=bpy.context.scene
frames=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s.render.resolution_percentage=30
s.render.image_settings.file_format='PNG'
s.eevee.taa_render_samples=5
for n in frames or sorted({m.camera.name:m.frame for m in sorted(s.timeline_markers,key=lambda m:-m.frame) if m.camera}.values()):
    s.frame_set(int(n))
    print(n,s.camera.name,flush=True)
    s.render.filepath=str(base/'previas'/('%04d.png'%int(n)))
    bpy.ops.render.render(write_still=True)
