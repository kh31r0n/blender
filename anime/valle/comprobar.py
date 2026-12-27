"""Prueba de reapertura del escenario. Con -- --planos guarda los cuatro renders junto al .blend."""
from pathlib import Path
import bpy
import sys
from mathutils import Vector

archivo=Path(bpy.data.filepath)
escenas=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(escenas)==4 and escenas[0]==bpy.context.scene
assert len({s.camera.name for s in escenas})==4
assert not bpy.data.libraries
imagenes=[i for i in bpy.data.images if i.source=="FILE" and i.type=="IMAGE"]
assert len(imagenes)==2 and all(i.packed_file for i in imagenes)
print("Empaquetadas",[(i.name,i.packed_file.size) for i in imagenes])
recursos=[o for o in (*bpy.data.objects,*bpy.data.collections) if o.asset_data]
print("Recursos",[(o.name,tuple(o.preview_ensure().image_size)) for o in recursos])
assert len(recursos)==4 and all(o.preview_ensure().image_size[0]>0 for o in recursos)
print("Mallas",len(bpy.data.meshes),"Vértices únicos",sum(len(m.vertices) for m in bpy.data.meshes))
guia=next(o for o in bpy.data.objects if o.name.startswith("Guía de pasos"))
terreno=bpy.data.objects["Sendero y cuenca"]
error=0.
for p in guia.data.splines[0].points:
    a=p.co.xyz
    hit,co,_,_=terreno.ray_cast(a+Vector((0,0,1)),(0,0,-1))
    assert hit
    error=max(error,abs(a.z-co.z))
print("Error máximo de la guía en metros",error)
assert error<.01
for i,s in enumerate(escenas,1):
    assert s.render.engine=="BLENDER_EEVEE"
    assert s.camera in s.objects.values() and s.camera.type=="CAMERA"
    assert s.world==escenas[0].world
    assert s.render.resolution_x==1920 and s.render.resolution_y==1080
    cursor=s.cursor.location
    hit,p,_,_=terreno.ray_cast(cursor+Vector((0,0,1)),(0,0,-1))
    assert hit and abs(p.z-cursor.z)<.005
    print(s.name,len(s.objects),"objetos. Cursor",list(cursor),flush=True)
    if "--planos" in sys.argv:
        s.render.filepath=str(archivo.parent/"planos"/f"valle_{i:02d}.png")
        bpy.ops.render.render(scene=s.name,write_still=True)
print("Todas las pruebas del valle pasaron")
